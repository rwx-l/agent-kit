#!/usr/bin/env python3
"""tickets: file-based, git-tracked tickets for coding agents. Python 3.9+ stdlib only.

Layout (repo root):
  .kitted/tickets/<id>.md          open and in_progress tickets
  .kitted/tickets/closed/<id>.md   closed tickets (done, wontfix, duplicate, superseded)
  .kitted/tickets/archive/<id>.md  closed tickets moved out of everyday history
  docs/adr/NNNN-*.md               decision records, searched with --history

Links are stored on one side only (blocked_by, parent, relates_to, supersedes,
decisions). Reverse links (blocks, children, referenced by) are computed on read.
Every list prints one line per ticket and is capped by --limit.
"""

import argparse
import datetime as dt
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path

STATUSES = ("open", "in_progress", "closed")
RESOLUTIONS = ("done", "wontfix", "duplicate", "superseded")
TYPES = ("task", "bug", "feature", "chore")
LINK_FIELDS = ("blocked_by", "parent", "relates_to", "supersedes", "decisions")
LIST_FIELDS = ("tags", "blocked_by", "relates_to", "supersedes", "decisions")
FIELD_ORDER = ("id", "status", "priority", "type", "tags", "parent", "blocked_by",
               "relates_to", "supersedes", "decisions", "claimed_by", "claimed_at",
               "created", "closed", "resolution", "reason", "superseded_by", "duplicate_of")
LEASE_MINUTES = 120
STOPWORDS = set("a an and are as at be by for from in into is it of on or the this to with "
                "add fix make use new update support allow".split())
ID_RE = re.compile(r"\b(t-[0-9a-f]{4,8})\b")
ADR_RE = re.compile(r"^(\d{4})-")


class TicketError(Exception):
    pass


# ---------- files ----------

TICKETS_SUBDIR = Path(".kitted") / "tickets"


def tickets_root():
    env = os.environ.get("KITTED_TICKETS_DIR")
    if env:
        return Path(env).resolve()
    here = Path.cwd().resolve()
    for d in (here, *here.parents):
        if (d / TICKETS_SUBDIR).is_dir():
            return d / TICKETS_SUBDIR
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                             text=True, check=True).stdout.strip()
        return Path(top) / TICKETS_SUBDIR
    except (OSError, subprocess.CalledProcessError):
        return here / TICKETS_SUBDIR


def repo_root(root):
    """The repository that holds the tickets folder: two levels up from .kitted/tickets."""
    return root.parent.parent if root.parent.name == ".kitted" else root.parent


def parse_value(raw):
    raw = raw.strip()
    if raw == "":
        return ""
    if raw.startswith("["):
        inner = raw.strip("[]").strip()
        return [x.strip().strip('"') for x in inner.split(",") if x.strip()] if inner else []
    if raw.startswith('"'):
        try:
            return json.loads(raw)
        except ValueError:
            return raw.strip('"')
    return raw


def format_value(v):
    if isinstance(v, list):
        return "[" + ", ".join(v) + "]"
    s = str(v)
    if s and (s[0] in '["\'' or ": " in s or " #" in s or s != s.strip()):
        return json.dumps(s, ensure_ascii=False)
    return s


class Ticket:
    def __init__(self, path, meta, title, body, bucket="active"):
        self.path, self.meta, self.title, self.body, self.bucket = path, meta, title, body, bucket

    @property
    def id(self):
        return self.meta.get("id", self.path.stem)

    @property
    def status(self):
        return self.meta.get("status", "open")

    @property
    def priority(self):
        try:
            return int(self.meta.get("priority", 2))
        except ValueError:
            return 2

    def links(self, field):
        v = self.meta.get(field, [] if field in LIST_FIELDS else "")
        if isinstance(v, list):
            return v
        return [v] if v else []

    def label(self):
        if self.status == "closed":
            return f"closed:{self.meta.get('resolution', 'done')}"
        return self.status

    def text(self):
        return f"{self.title}\n{self.body}\n{self.meta.get('reason', '')}\n{' '.join(self.links('tags'))}"

    def render(self):
        lines = ["---"]
        keys = [k for k in FIELD_ORDER if k in self.meta] + sorted(k for k in self.meta if k not in FIELD_ORDER)
        for k in keys:
            v = self.meta[k]
            if v in ("", None) or v == []:
                continue
            lines.append(f"{k}: {format_value(v)}")
        lines += ["---", f"# {self.title}", ""]
        body = self.body.strip("\n")
        return "\n".join(lines) + ("\n" + body + "\n" if body else "")

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(self.render(), encoding="utf-8")


def load(path):
    text = path.read_text(encoding="utf-8")
    meta, rest = {}, text
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end != -1:
            for line in text[4:end].splitlines():
                if ":" in line and not line.lstrip().startswith("#"):
                    k, v = line.split(":", 1)
                    meta[k.strip()] = parse_value(v)
            rest = text[end + 4:].lstrip("\n")
    title, body = path.stem, rest
    m = re.match(r"#\s+(.*)\n?", rest)
    if m:
        title, body = m.group(1).strip(), rest[m.end():].lstrip("\n")
    for k in LIST_FIELDS:
        if k in meta and not isinstance(meta[k], list):
            meta[k] = [meta[k]] if meta[k] else []
    return Ticket(path, meta, title, body)


class Store:
    def __init__(self, root=None):
        self.root = Path(root) if root else tickets_root()
        self.tickets, self.dupes = {}, []
        for sub, bucket in (("", "active"), ("closed", "closed"), ("archive", "archive")):
            d = self.root / sub if sub else self.root
            if not d.is_dir():
                continue
            for p in sorted(d.glob("*.md")):
                t = load(p)
                t.bucket = bucket
                if t.id in self.tickets:
                    t.duplicate_of_file = self.tickets[t.id].path
                    self.dupes.append(t)
                    continue
                self.tickets[t.id] = t

    def adr_dir(self):
        return repo_root(self.root) / "docs" / "adr"

    def adrs(self):
        d = self.adr_dir()
        out = {}
        if d.is_dir():
            for p in sorted(d.glob("*.md")):
                m = ADR_RE.match(p.name)
                if m:
                    text = p.read_text(encoding="utf-8")
                    h = re.search(r"^#\s+(.*)$", text, re.M)
                    out[f"adr-{m.group(1)}"] = (p, h.group(1).strip() if h else p.stem, text)
        return out

    def get(self, ref):
        if ref in self.tickets:
            return self.tickets[ref]
        hits = [t for i, t in self.tickets.items() if i.startswith(ref) or i == f"t-{ref}"]
        if len(hits) == 1:
            return hits[0]
        if not hits:
            raise TicketError(f"no ticket {ref}")
        raise TicketError(f"ambiguous id {ref}: " + ", ".join(t.id for t in hits[:5]))

    def place(self, t):
        """Move the ticket file to the folder matching its status."""
        if t.status != "closed":
            want, t.bucket = self.root / t.path.name, "active"
        elif t.bucket == "archive":
            want = t.path
        else:
            want, t.bucket = self.root / "closed" / t.path.name, "closed"
        if want != t.path:
            want.parent.mkdir(parents=True, exist_ok=True)
            t.path.rename(want)
            t.path = want
        t.save()

    def blocked(self, t):
        return [d for d in t.links("blocked_by") if d in self.tickets and self.tickets[d].status != "closed"]

    def lease_active(self, t, now=None):
        who, at = t.meta.get("claimed_by"), t.meta.get("claimed_at")
        if not who or not at:
            return False
        try:
            when = dt.datetime.fromisoformat(str(at).replace("Z", "+00:00"))
        except ValueError:
            return False
        now = now or dt.datetime.now(dt.timezone.utc)
        return now - when < dt.timedelta(minutes=lease_minutes())


def lease_minutes():
    try:
        return int(os.environ.get("KITTED_LEASE_MINUTES", LEASE_MINUTES))
    except ValueError:
        return LEASE_MINUTES


def today():
    return dt.date.today().isoformat()


def now_iso():
    return dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0).isoformat().replace("+00:00", "Z")


def agent_name(explicit=None):
    if explicit:
        return explicit
    if os.environ.get("KITTED_AGENT"):
        return os.environ["KITTED_AGENT"]
    try:
        name = subprocess.run(["git", "config", "user.name"], capture_output=True, text=True).stdout.strip()
        if name:
            return name.replace(" ", "-")
    except OSError:
        pass
    return "agent"


# ---------- output ----------

def clip(s, n):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[: n - 1] + "…"


def line(store, t, extra=""):
    status = t.label()
    if t.status != "closed" and store.blocked(t):
        status = "blocked"
    s = f"{t.id}  [{status}] P{t.priority}  {clip(t.title, 72)}"
    if t.status == "closed" and t.meta.get("reason"):
        s += f"  ({clip(t.meta['reason'], 60)})"
    if t.meta.get("claimed_by") and t.status == "in_progress":
        s += f"  @{t.meta['claimed_by']}"
    return s + extra


def emit(lines, limit, hint):
    for l in lines[:limit]:
        print(l)
    if len(lines) > limit:
        print(f"+{len(lines) - limit} more ({hint})")


# ---------- search ----------

def stem(w):
    for suffix in ("ing", "ed", "es", "s"):
        if w.endswith(suffix) and len(w) - len(suffix) >= 4:
            return w[: -len(suffix)]
    return w


def words(s):
    """Significant, roughly stemmed words, used to spot related tickets at create time."""
    return [stem(w) for w in re.findall(r"[a-z0-9][a-z0-9_.-]*", s.lower()) if len(w) > 2 and w not in STOPWORDS]


def match(text, terms):
    low = text.lower()
    return all(term in low for term in terms)


def snippet(text, terms):
    for l in text.splitlines():
        low = l.lower()
        if any(term in low for term in terms) and not l.startswith("#"):
            return clip(l.strip("-*[] "), 70)
    return ""


def candidates(store, history):
    return [t for t in store.tickets.values() if history or t.status != "closed"]


def related(store, title, body="", limit=3):
    """Tickets and ADRs that look like the same work: open, closed and archived."""
    want = set(words(title))
    if not want:
        return []
    scored = []
    for t in store.tickets.values():
        tw, bw = set(words(t.title)), set(words(t.body + " " + t.meta.get("reason", "")))
        score = 2 * len(want & tw) + len(want & (bw - tw))
        if len(want & tw) >= max(1, (len(want) + 1) // 2) or score >= max(3, len(want)):
            scored.append((score, t.status == "closed", line(store, t)))
    for aid, (_, atitle, text) in store.adrs().items():
        tw, bw = set(words(atitle)), set(words(text))
        score = 2 * len(want & tw) + len(want & (bw - tw))
        if len(want & tw) >= max(1, (len(want) + 1) // 2) or score >= max(4, len(want) + 1):
            scored.append((score, True, f"{aid}  [adr]  {clip(atitle, 72)}"))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [s[2] for s in scored[:limit]]


# ---------- graph ----------

def reaches(store, start, goal, field):
    seen, stack = set(), [start]
    while stack:
        cur = stack.pop()
        if cur == goal:
            return True
        if cur in seen or cur not in store.tickets:
            continue
        seen.add(cur)
        stack.extend(store.tickets[cur].links(field))
    return False


def backlinks(store, t):
    blocks, children, refs = [], [], []
    for o in store.tickets.values():
        if o.id == t.id:
            continue
        if t.id in o.links("blocked_by"):
            blocks.append(o)
        elif t.id in o.links("parent"):
            children.append(o)
        elif (t.id in o.links("relates_to") or t.id in o.links("supersedes")
              or t.id in (o.meta.get("superseded_by"), o.meta.get("duplicate_of"))
              or t.id in o.text()):
            refs.append(line(store, o))
    for aid, (_, atitle, text) in store.adrs().items():
        if t.id in text:
            refs.append(f"{aid}  [adr]  {clip(atitle, 72)}")
    return blocks, children, refs


def commits(store, tid, limit=3):
    try:
        out = subprocess.run(["git", "-C", str(repo_root(store.root)), "log", "--oneline",
                              f"--grep={tid}", "-n", str(limit + 1)],
                             capture_output=True, text=True, timeout=10).stdout.splitlines()
    except (OSError, subprocess.SubprocessError):
        return []
    return out


# ---------- commands ----------

def cmd_init(store, a):
    for d in (store.root, store.root / "closed", store.root / "archive"):
        d.mkdir(parents=True, exist_ok=True)
    for sub in ("closed", "archive"):
        (store.root / sub / ".gitkeep").touch()
    print(f"initialized {store.root}")


def new_id(store):
    for _ in range(50):
        tid = f"t-{secrets.token_hex(2)}"
        if tid not in store.tickets:
            return tid
    return f"t-{secrets.token_hex(3)}"


def cmd_create(store, a):
    if a.type not in TYPES:
        raise TicketError(f"type must be one of {', '.join(TYPES)}")
    for ref in a.blocked_by + a.relates_to + ([a.parent] if a.parent else []):
        store.get(ref)
    adrs = store.adrs()
    for d in a.decision:
        if f"adr-{d.removeprefix('adr-')}" not in adrs:
            raise TicketError(f"no ADR {d} in {store.adr_dir()}")
    if not a.force:
        rel = related(store, a.title, a.description or "")
        if rel:
            print("Possible related tickets or decisions:")
            for r in rel:
                print("  " + r)
            print("Read them (show <id>). Link with --relates-to, or rerun with --force to create anyway.")
            return 2
    tid = new_id(store)
    body = (a.description or "").strip()
    if a.ac:
        body += ("\n\n" if body else "") + "## Acceptance criteria\n\n" + "\n".join(f"- [ ] {c}" for c in a.ac)
    meta = {"id": tid, "status": "open", "priority": str(a.priority), "type": a.type,
            "tags": [x for x in a.tags.split(",") if x] if a.tags else [],
            "parent": store.get(a.parent).id if a.parent else "",
            "blocked_by": [store.get(x).id for x in a.blocked_by],
            "relates_to": [store.get(x).id for x in a.relates_to],
            "decisions": [d.removeprefix("adr-") for d in a.decision], "created": today()}
    t = Ticket(store.root / f"{tid}.md", meta, a.title.strip(), body)
    t.save()
    print(tid)
    return 0


def cmd_ls(store, a):
    pool = [t for t in store.tickets.values()
            if (a.all or t.status != "closed") and (not a.status or t.status == a.status)
            and (not a.tag or a.tag in t.links("tags"))]
    pool.sort(key=lambda t: (t.status == "closed", t.status != "in_progress", t.priority, t.meta.get("created", ""), t.id))
    if not pool:
        print("no tickets")
    emit([line(store, t) for t in pool], a.limit, "use --limit or a filter")


def cmd_next(store, a):
    pool = [t for t in store.tickets.values()
            if t.status == "open" and not store.blocked(t) and not store.lease_active(t)
            and (not a.tag or a.tag in t.links("tags"))]
    pool.sort(key=lambda t: (t.priority, t.meta.get("created", ""), t.id))
    mine = [t for t in store.tickets.values() if t.status == "in_progress"]
    for t in sorted(mine, key=lambda t: t.id):
        print(line(store, t))
    if not pool and not mine:
        print("nothing ready")
    emit([line(store, t) for t in pool], a.limit, "use --limit")


def cmd_search(store, a):
    terms = [w.lower() for w in a.terms]
    hits = []
    for t in candidates(store, a.history):
        text = t.text()
        if match(text, terms):
            in_title = match(t.title, terms)
            sn = "" if in_title else snippet(text, terms)
            hits.append((not in_title, t.status == "closed", t.priority, line(store, t, f"\n    ↳ {sn}" if sn else "")))
    if a.history:
        for aid, (_, atitle, text) in store.adrs().items():
            if match(atitle + "\n" + text, terms):
                in_title = match(atitle, terms)
                sn = "" if in_title else snippet(text, terms)
                hits.append((not in_title, True, 9, f"{aid}  [adr]  {clip(atitle, 72)}" + (f"\n    ↳ {sn}" if sn else "")))
    hits.sort(key=lambda h: h[:3])
    if not hits:
        print("no matches" + ("" if a.history else " (add --history to include closed tickets and ADRs)"))
    emit([h[3] for h in hits], a.limit, "narrow the terms or use --limit")


def cmd_show(store, a):
    t = store.get(a.id)
    print(t.path.read_text(encoding="utf-8").rstrip())
    out = []

    def section(name, items):
        if items:
            out.append(f"{name}:")
            out.extend("  " + i for i in items[:a.limit])
            if len(items) > a.limit:
                out.append(f"  +{len(items) - a.limit} more")

    def resolve(ids):
        return [line(store, store.tickets[i]) if i in store.tickets else f"{i}  [missing]" for i in ids]

    adrs = store.adrs()
    section("Blocked by", resolve(t.links("blocked_by")))
    section("Parent", resolve(t.links("parent")))
    blocks, children, refs = backlinks(store, t)
    section("Blocks", [line(store, o) for o in blocks])
    section("Children", [line(store, o) for o in children])
    keys = [f"adr-{d.removeprefix('adr-')}" for d in t.links("decisions")]
    section("Decisions", [f"{k}  [adr]  {clip(adrs[k][1], 72)}" if k in adrs else f"{k}  [missing]" for k in keys])
    section("Referenced by", refs)
    section("Commits", commits(store, t.id, a.limit))
    if out:
        print("\n-- links (computed) --")
        print("\n".join(out))


def cmd_claim(store, a):
    t = store.get(a.id)
    me = agent_name(a.as_)
    if t.status == "closed":
        raise TicketError(f"{t.id} is closed; reopen it first")
    if store.blocked(t) and not a.force:
        raise TicketError(f"{t.id} is blocked by {', '.join(store.blocked(t))} (use --force to claim anyway)")
    holder = t.meta.get("claimed_by")
    if holder and holder != me and store.lease_active(t) and not a.force:
        raise TicketError(f"{t.id} is claimed by {holder} since {t.meta.get('claimed_at')} (lease {lease_minutes()} min)")
    t.meta.update(status="in_progress", claimed_by=me, claimed_at=now_iso())
    store.place(t)
    print(f"{t.id} claimed by {me}")


def cmd_release(store, a):
    t = store.get(a.id)
    for k in ("claimed_by", "claimed_at"):
        t.meta.pop(k, None)
    if t.status == "in_progress":
        t.meta["status"] = "open"
    store.place(t)
    print(f"{t.id} released")


def cmd_set(store, a):
    t = store.get(a.id)
    for pair in a.pairs:
        if "=" not in pair:
            raise TicketError(f"expected key=value, got {pair}")
        k, v = pair.split("=", 1)
        if k in ("id", "status", "closed", "resolution") or k in LINK_FIELDS:
            raise TicketError(f"use claim/close/reopen/link to change {k}")
        if k == "priority" and v not in ("1", "2", "3", "4"):
            raise TicketError("priority must be 1-4")
        if k == "type" and v not in TYPES:
            raise TicketError(f"type must be one of {', '.join(TYPES)}")
        if k == "title":
            t.title = v
        else:
            t.meta[k] = [x for x in v.split(",") if x] if k == "tags" else v
    t.save()
    print(line(store, t))


def cmd_link(store, a):
    t = store.get(a.id)
    field = a.field.replace("-", "_")
    if field not in LINK_FIELDS:
        raise TicketError(f"field must be one of {', '.join(LINK_FIELDS)}")
    target = a.target
    if field == "decisions":
        target = target.removeprefix("adr-")
        if not a.remove and f"adr-{target}" not in store.adrs():
            raise TicketError(f"no ADR {target} in {store.adr_dir()}")
    else:
        target = store.get(target).id
        if target == t.id:
            raise TicketError("a ticket cannot link to itself")
        if not a.remove and field in ("blocked_by", "parent") and reaches(store, target, t.id, field):
            raise TicketError(f"cycle: {target} already depends on {t.id} through {field}")
    if field == "parent":
        t.meta["parent"] = "" if a.remove else target
    else:
        cur = t.links(field)
        cur = [x for x in cur if x != target] if a.remove else (cur if target in cur else cur + [target])
        t.meta[field] = cur
    t.save()
    print(f"{t.id} {'-' if a.remove else '+'}{field} {target}")


def cmd_close(store, a):
    t = store.get(a.id)
    res = a.resolution
    if res != "done" and not a.reason:
        raise TicketError(f"--reason is required for resolution {res}")
    if res in ("duplicate", "superseded") and not a.by:
        raise TicketError(f"--by <ticket> is required for resolution {res}")
    t.meta.update(status="closed", resolution=res, closed=today())
    if a.reason:
        t.meta["reason"] = a.reason
    if a.by:
        other = store.get(a.by).id
        t.meta["duplicate_of" if res == "duplicate" else "superseded_by"] = other
    for k in ("claimed_by", "claimed_at"):
        t.meta.pop(k, None)
    store.place(t)
    unblocked = [o.id for o in store.tickets.values()
                 if t.id in o.links("blocked_by") and o.status != "closed" and not store.blocked(o)]
    print(f"{t.id} closed:{res}" + (f"; now unblocked: {', '.join(unblocked)}" if unblocked else ""))


def cmd_reopen(store, a):
    t = store.get(a.id)
    for k in ("closed", "resolution", "superseded_by", "duplicate_of"):
        t.meta.pop(k, None)
    t.meta["status"] = "open"
    if a.reason:
        t.meta["reason"] = a.reason
    else:
        t.meta.pop("reason", None)
    store.place(t)
    print(f"{t.id} reopened")


def cmd_archive(store, a):
    cutoff = (dt.date.today() - dt.timedelta(days=a.older_than)).isoformat()
    moved = []
    for t in store.tickets.values():
        if t.status == "closed" and t.bucket == "closed" and str(t.meta.get("closed", "")) <= cutoff:
            dest = store.root / "archive" / t.path.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            t.path.rename(dest)
            moved.append(t.id)
    print(f"archived {len(moved)} ticket(s)" + (": " + ", ".join(moved[:10]) if moved else ""))


def problems(store):
    errs = []
    for t in store.dupes:
        errs.append(f"{t.id}: duplicate id in {t.path} and {t.duplicate_of_file}")
    adrs = store.adrs()
    for t in store.tickets.values():
        if t.status not in STATUSES:
            errs.append(f"{t.id}: unknown status {t.status}")
        if t.path.stem != t.id:
            errs.append(f"{t.id}: file name {t.path.name} does not match id")
        if t.status == "closed" and t.bucket == "active":
            errs.append(f"{t.id}: closed ticket outside closed/ (use close, or move the file)")
        if t.status != "closed" and t.bucket != "active":
            errs.append(f"{t.id}: {t.status} ticket in {t.bucket}/")
        if t.status == "closed":
            res = t.meta.get("resolution", "done")
            if res not in RESOLUTIONS:
                errs.append(f"{t.id}: unknown resolution {res}")
            if res != "done" and not t.meta.get("reason"):
                errs.append(f"{t.id}: resolution {res} has no reason")
        for f in ("blocked_by", "parent", "relates_to", "supersedes"):
            for ref in t.links(f):
                if ref not in store.tickets:
                    errs.append(f"{t.id}: {f} points to missing {ref}")
        for d in t.links("decisions"):
            if f"adr-{d.removeprefix('adr-')}" not in adrs:
                errs.append(f"{t.id}: decision {d} not found in docs/adr/")
        for f in ("blocked_by", "parent"):
            for ref in t.links(f):
                if ref in store.tickets and reaches(store, ref, t.id, f):
                    errs.append(f"{t.id}: {f} cycle through {ref}")
    return sorted(set(errs))


def cmd_check(store, a):
    errs = problems(store)
    for e in errs[: a.limit]:
        print(e)
    if len(errs) > a.limit:
        print(f"+{len(errs) - a.limit} more")
    print("ok" if not errs else f"{len(errs)} problem(s)")
    return 1 if errs else 0


HELP = """tickets: file-based tickets in .kitted/tickets/ (closed/ and archive/ hold history; ADRs in docs/adr/).
  next [--limit 5]                    in-progress tickets, then ready ones by priority
  ls [--status S] [--tag T] [--all]
  search <terms...> [--history]       one line per ticket; --history adds closed, archive, ADRs
  show <id>                           ticket plus computed links: blocks, children, referenced by, commits
  create "title" [-d text] [--ac "criterion"]... [-p 1-4] [-t task|bug|feature|chore]
         [--tags a,b] [--parent ID] [--blocked-by ID] [--relates-to ID] [--decision NNNN] [--force]
                                      prints related tickets and ADRs instead of creating (exit 2) unless --force
  claim <id> [--as NAME] | release <id>
  link <id> blocked_by|parent|relates_to|supersedes|decisions <target> [--remove]
  set <id> key=value...               title, priority, type, tags, or a custom field
  close <id> [--resolution done|wontfix|duplicate|superseded] [--reason TEXT] [--by ID]
  reopen <id> [--reason TEXT] | archive [--older-than 90] | check | init
Commit trailers: Refs: <id> / Fixes: <id> (show lists matching commits).
"""


def build_parser():
    p = argparse.ArgumentParser(prog="tickets", add_help=False)
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("help")
    sub.add_parser("init")
    c = sub.add_parser("create")
    c.add_argument("title")
    c.add_argument("-d", "--description", default="")
    c.add_argument("--ac", action="append", default=[])
    c.add_argument("-p", "--priority", type=int, choices=[1, 2, 3, 4], default=2)
    c.add_argument("-t", "--type", default="task")
    c.add_argument("--tags", default="")
    c.add_argument("--parent", default="")
    c.add_argument("--blocked-by", action="append", default=[])
    c.add_argument("--relates-to", action="append", default=[])
    c.add_argument("--decision", action="append", default=[])
    c.add_argument("--force", action="store_true")
    for name in ("ls", "next"):
        s = sub.add_parser(name)
        s.add_argument("--limit", type=int, default=5 if name == "next" else 30)
        s.add_argument("--tag", default="")
        if name == "ls":
            s.add_argument("--status", default="")
            s.add_argument("--all", action="store_true")
    s = sub.add_parser("search")
    s.add_argument("terms", nargs="+")
    s.add_argument("--history", action="store_true")
    s.add_argument("--limit", type=int, default=10)
    s = sub.add_parser("show")
    s.add_argument("id")
    s.add_argument("--limit", type=int, default=5)
    s = sub.add_parser("claim")
    s.add_argument("id")
    s.add_argument("--as", dest="as_", default="")
    s.add_argument("--force", action="store_true")
    sub.add_parser("release").add_argument("id")
    s = sub.add_parser("set")
    s.add_argument("id")
    s.add_argument("pairs", nargs="+")
    s = sub.add_parser("link")
    s.add_argument("id")
    s.add_argument("field")
    s.add_argument("target")
    s.add_argument("--remove", action="store_true")
    s = sub.add_parser("close")
    s.add_argument("id")
    s.add_argument("--resolution", choices=RESOLUTIONS, default="done")
    s.add_argument("--reason", default="")
    s.add_argument("--by", default="")
    s = sub.add_parser("reopen")
    s.add_argument("id")
    s.add_argument("--reason", default="")
    s = sub.add_parser("archive")
    s.add_argument("--older-than", type=int, default=90)
    s = sub.add_parser("check")
    s.add_argument("--limit", type=int, default=30)
    return p


COMMANDS = {"init": cmd_init, "create": cmd_create, "ls": cmd_ls, "next": cmd_next,
            "search": cmd_search, "show": cmd_show, "claim": cmd_claim, "release": cmd_release,
            "set": cmd_set, "link": cmd_link, "close": cmd_close, "reopen": cmd_reopen,
            "archive": cmd_archive, "check": cmd_check}


def main(argv=None, root=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(HELP, end="")
        return 0
    try:
        a = build_parser().parse_args(argv)
    except SystemExit as e:
        return int(e.code or 1)
    store = Store(root)
    if a.cmd != "init" and not store.root.is_dir():
        print(f"tickets: no {store.root}; run init", file=sys.stderr)
        return 1
    try:
        return COMMANDS[a.cmd](store, a) or 0
    except TicketError as e:
        print(f"tickets: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
