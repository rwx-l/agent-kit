#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///
"""Tickets as Markdown files on a git branch. See ../SKILL.md.

Tickets live on the `tickets` branch of `origin` (override with
TICKETS_BRANCH / TICKETS_REMOTE). The script keeps a detached checkout of
that branch at `<repo>/.tickets/` and pushes every change, so the code
checkout is never touched and parallel agents see each other's changes.

Exit codes: 0 ok, 1 error, 2 `new` found related tickets or decisions,
3 someone else changed the same ticket first (nothing saved).
"""

import argparse
import datetime as dt
import functools
import math
import os
import re
import secrets
import shutil
import subprocess
import sys
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path

BRANCH = os.environ.get("TICKETS_BRANCH", "tickets")
REMOTE = os.environ.get("TICKETS_REMOTE", "origin")
UPSTREAM = f"{REMOTE}/{BRANCH}"
DIRNAME = ".tickets"
CAP = 20
STATUSES = ("open", "in_progress", "in_review")
RESOLUTIONS = ("done", "wontfix", "duplicate", "superseded")
DECISION_DIRS = ("docs/adr", "docs/decisions", "adr")
# Words too common to tell tickets apart when searching.
STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "in",
        "into",
        "is",
        "it",
        "of",
        "on",
        "or",
        "the",
        "this",
        "that",
        "to",
        "with",
        "when",
        "add",
        "make",
        "use",
        "fix",
        "update",
        "new",
        "should",
    }
)

README = f"""# Tickets

Managed with the kitted-tickets skill. Do not edit this branch directly:
use `tickets.py`, which keeps a checkout at `{DIRNAME}/` in each clone.

- `<id>.md` open, in_progress and in_review tickets
- `closed/<id>.md` closed tickets, with a resolution and reason
- `archive/<id>.md` closed tickets moved out of the way by `archive`
"""


# Front-matter values: scalars are strings, lists are lists of strings.
# None in an update removes the key.
type MetaValue = str | list[str]
type Meta = dict[str, MetaValue]
type FieldValue = MetaValue | None


class Fail(Exception):
    code = 1


class Conflict(Fail):
    code = 3


def warn(msg: str) -> None:
    print(f"warning: {msg}", file=sys.stderr)


# --- git -------------------------------------------------------------------


@functools.cache
def git_path() -> str:
    path = shutil.which("git")
    if path is None:
        raise Fail("git is not installed or not on PATH")
    return path


def git(
    *args: str, cwd: Path | None = None, check: bool = True, stdin: str | None = None
) -> subprocess.CompletedProcess[str]:
    # check=False here: the return code is inspected below so the error can
    # name the git subcommand that failed.
    p = subprocess.run(
        [git_path(), *args], cwd=cwd, input=stdin, capture_output=True, text=True, check=False
    )
    if check and p.returncode:
        detail = (p.stderr or p.stdout).strip().splitlines()
        raise Fail(f"git {args[0]} failed: {detail[-1] if detail else p.returncode}")
    return p


def repo_root() -> Path:
    p = git("rev-parse", "--show-toplevel", check=False)
    if p.returncode:
        raise Fail("not inside a git repository")
    root = Path(p.stdout.strip())
    # Running from inside .tickets/ should still find the code checkout.
    if root.name == DIRNAME and (root.parent / ".git").exists():
        root = root.parent
    return root


def remote_has_branch(root: Path) -> bool:
    p = git("ls-remote", "--exit-code", "--heads", REMOTE, BRANCH, cwd=root, check=False)
    if p.returncode == 2:
        return False
    if p.returncode:
        raise Fail(f"cannot reach remote '{REMOTE}'")
    return True


def fetch(root: Path) -> None:
    # Explicit refspec: single-branch clones don't fetch other branches.
    p = git(
        "fetch",
        "--quiet",
        REMOTE,
        f"+refs/heads/{BRANCH}:refs/remotes/{UPSTREAM}",
        cwd=root,
        check=False,
    )
    if p.returncode:
        raise Fail(f"cannot fetch '{BRANCH}' from '{REMOTE}'; nothing was saved")


def exclude_checkout(root: Path) -> None:
    """Hide .tickets/ from the code checkout's git status and searches."""
    common = Path(git("rev-parse", "--git-common-dir", cwd=root).stdout.strip())
    if not common.is_absolute():
        common = root / common
    path = common / "info" / "exclude"
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = path.read_text().splitlines() if path.exists() else []
    if f"/{DIRNAME}/" not in lines:
        with path.open("a") as f:
            f.write(f"/{DIRNAME}/\n")


def checkout(root: Path) -> Path:
    """Return the tickets checkout, creating it if needed.

    It is a detached worktree, so every clone and every linked worktree of
    the code can have its own without git refusing a second checkout of the
    same branch.
    """
    d = root / DIRNAME
    if (d / ".git").exists():
        return d
    if d.exists() and any(d.iterdir()):
        raise Fail(f"{d} exists but is not a tickets checkout")
    if not remote_has_branch(root):
        raise Fail(f"no '{BRANCH}' branch on '{REMOTE}'; run: tickets init")
    fetch(root)
    git("worktree", "prune", cwd=root)
    git("worktree", "add", "--quiet", "--detach", str(d), UPSTREAM, cwd=root)
    exclude_checkout(root)
    return d


def dirty(d: Path) -> bool:
    return bool(git("status", "--porcelain", cwd=d).stdout.strip())


def ahead(d: Path) -> int:
    return int(git("rev-list", "--count", f"{UPSTREAM}..HEAD", cwd=d).stdout)


def commit_all(d: Path, message: str) -> None:
    git("add", "-A", cwd=d)
    if git("diff", "--cached", "--quiet", cwd=d, check=False).returncode:
        git("commit", "--quiet", "-m", message, cwd=d)


def rebase_onto_upstream(d: Path) -> None:
    """Replay local ticket commits on the remote. On conflict, drop them.

    Dropping is deliberate: a conflict means another agent changed the same
    ticket first (usually a claim), and their change must win. The lost
    change is printed so nothing disappears silently.
    """
    if git("rebase", "--quiet", UPSTREAM, cwd=d, check=False).returncode == 0:
        return
    files = git("diff", "--name-only", "--diff-filter=U", cwd=d).stdout.split()
    git("rebase", "--abort", cwd=d, check=False)
    patch = git("diff", f"{UPSTREAM}...HEAD", cwd=d).stdout
    git("reset", "--quiet", "--hard", UPSTREAM, cwd=d)
    raise Conflict(
        "Not saved: someone else changed "
        + ", ".join(files or ["the same tickets"])
        + " first. Tickets now match the remote; re-read before retrying."
        + ("\nYour change was:\n" + patch.rstrip() if patch.strip() else "")
    )


def refresh(root: Path, *, write: bool) -> Path:
    """Bring the checkout up to date before reading or changing tickets.

    Reads never fail on a missing network or unsaved hand edits; they warn
    and use what is there. Writes first commit any hand edits, then rebase.
    """
    d = checkout(root)
    if not write:
        if dirty(d):
            warn(f"unsaved edits in {DIRNAME}/; showing local state (run: tickets save)")
            return d
        try:
            fetch(root)
        except Fail:
            warn("cannot reach the remote; showing the last synced tickets")
            return d
        rebase_onto_upstream(d)
        return d
    commit_all(d, "Edit tickets")
    fetch(root)
    rebase_onto_upstream(d)
    return d


def save(root: Path, d: Path, message: str, attempts: int = 4) -> None:
    """Commit and push; if another agent pushed first, rebase and retry."""
    commit_all(d, message)
    for _ in range(attempts):
        if ahead(d) == 0:
            return
        push = git("push", "--quiet", REMOTE, f"HEAD:refs/heads/{BRANCH}", cwd=d, check=False)
        if push.returncode == 0:
            git("update-ref", f"refs/remotes/{UPSTREAM}", "HEAD", cwd=d)
            return
        fetch(root)
        base = git("merge-base", "--is-ancestor", UPSTREAM, "HEAD", cwd=d, check=False)
        if base.returncode == 0:
            # Not a race: the remote refused for another reason.
            raise Fail("push rejected: " + (push.stderr.strip().splitlines() or ["?"])[-1])
        rebase_onto_upstream(d)
    raise Fail("gave up after repeated push races; run the command again")


# --- ticket files ----------------------------------------------------------
#
# A ticket is Markdown with front matter. The front matter is deliberately a
# flat subset of YAML (key: value, inline [a, b] lists, block "- item"
# lists) so it needs no library and agents can edit it by hand.

FRONT = re.compile(r"\A---\n(.*?)\n---\n?", re.DOTALL)


def parse_value(v: str) -> str | list[str]:
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        return [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
    return v.strip("'\"")


def parse(text: str) -> tuple[Meta, str]:
    """Split a ticket into (front matter dict, body)."""
    m = FRONT.match(text)
    if not m:
        return {}, text
    meta: Meta = {}
    key: str | None = None
    for line in m.group(1).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") and key is not None:
            items = meta.get(key)
            if not isinstance(items, list):
                items = meta[key] = []
            items.append(stripped[2:].strip().strip("'\""))
            continue
        k, _, v = line.partition(":")
        key = k.strip()
        meta[key] = parse_value(v)
    return meta, text[m.end() :]


def render_value(v: str | list[str]) -> str:
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(v) + "]"
    v = " ".join(str(v).split())
    if v and (v[0] in "[{'\"#&*!|>%@`" or ": " in v or v.endswith(":")):
        return '"' + v.replace('"', "'") + '"'
    return v


def set_fields(text: str, fields: Mapping[str, FieldValue]) -> str:
    """Change front-matter keys in place; None removes a key.

    Other lines, their order and the body are kept as they are, so hand
    edits survive.
    """
    m = FRONT.match(text)
    lines = m.group(1).splitlines() if m else []
    body = text[m.end() :] if m else text
    out: list[str] = []
    done: set[str] = set()
    skip_list = False
    for line in lines:
        key = line.partition(":")[0].strip()
        if skip_list and line.strip().startswith("- "):
            continue
        skip_list = False
        if not line.startswith((" ", "-")) and key in fields:
            done.add(key)
            skip_list = True  # drop any block-list items under the old key
            value = fields[key]
            if value is not None and value not in ("", []):
                out.append(f"{key}: {render_value(value)}")
            continue
        out.append(line)
    for key, value in fields.items():
        if key not in done and value is not None and value not in ("", []):
            out.append(f"{key}: {render_value(value)}")
    return "---\n" + "\n".join(out) + "\n---\n" + body


class Ticket:
    """One ticket file. place is "open", "closed" or "archive"."""

    def __init__(self, path: Path, place: str) -> None:
        self.path, self.place = path, place
        self.text = path.read_text()
        self.meta, self.body = parse(self.text)
        self.id = self.get("id") or path.stem
        heading = re.search(r"^# +(.+)$", self.body, re.MULTILINE)
        self.title = heading.group(1).strip() if heading else self.id

    def get(self, key: str, default: str = "") -> str:
        """A scalar field. A list written where a scalar belongs is joined."""
        value = self.meta.get(key, default)
        return value if isinstance(value, str) else ", ".join(value)

    def ids(self, key: str) -> list[str]:
        v = self.meta.get(key) or []
        return [v] if isinstance(v, str) else list(v)

    @property
    def status(self) -> str:
        # The folder wins: a file in closed/ is closed whatever it says.
        return "closed" if self.place != "open" else self.get("status", "open")

    @property
    def priority(self) -> int:
        try:
            return int(self.get("priority", "3"))
        except ValueError:
            return 3

    def update(self, **fields: FieldValue) -> None:
        self.text = set_fields(self.text, fields)
        self.path.write_text(self.text)
        self.meta, self.body = parse(self.text)


def load(d: Path, places: tuple[str, ...] = ("open", "closed", "archive")) -> list[Ticket]:
    tickets = []
    for place in places:
        folder = d if place == "open" else d / place
        for p in sorted(folder.glob("*.md")) if folder.is_dir() else []:
            if p.name != "README.md":
                tickets.append(Ticket(p, place))
    return tickets


def find(d: Path, tid: str) -> Ticket:
    for t in load(d):
        if t.id == tid or t.path.stem == tid:
            return t
    raise Fail(f"no ticket {tid}")


def move(d: Path, t: Ticket, place: str) -> None:
    folder = d if place == "open" else d / place
    folder.mkdir(exist_ok=True)
    target = folder / t.path.name
    t.path.rename(target)
    t.path, t.place = target, place


def blockers(t: Ticket, by_id: dict[str, Ticket]) -> list[str]:
    """Ids in t's blocked_by that are still open."""
    return [b for b in t.ids("blocked_by") if b in by_id and by_id[b].place == "open"]


def line(t: Ticket, by_id: dict[str, Ticket] | None = None) -> str:
    """One line per ticket, so listings stay cheap for agents to read."""
    if t.place != "open":
        status = f"{t.place}:{t.get('resolution', '?')}"
        why = t.get("reason")
        extra = f" — {why}" if why else ""
        if t.get("by"):
            extra += f" (by {t.get('by')})"
        return f"{t.id}  {status}  {t.title}{extra}"
    extra = ""
    if t.get("assignee") and t.status != "open":
        extra += f" @{t.get('assignee')}"
    if by_id is not None:
        b = blockers(t, by_id)
        if b:
            extra += f" (blocked by {', '.join(b)})"
    return f"{t.id}  {t.status}  p{t.priority}  {t.title}{extra}"


def capped(lines: list[str], cap: int = CAP) -> None:
    for text in lines[:cap]:
        print(text)
    if len(lines) > cap:
        print(f"+{len(lines) - cap} more")


def me(args: argparse.Namespace) -> str:
    name: str = getattr(args, "as_", "") or os.environ.get("TICKETS_AGENT", "")
    if not name:
        name = git("config", "user.name", check=False).stdout.strip()
    if not name:
        raise Fail("no agent name: pass --as NAME or set TICKETS_AGENT")
    return name


def utc_today() -> dt.date:
    # UTC, not local time: agents on different machines (a laptop, a cloud
    # runner) must agree on what day a ticket was claimed or closed.
    return dt.datetime.now(dt.UTC).date()


def today() -> str:
    return utc_today().isoformat()


# --- search ----------------------------------------------------------------


def words(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if len(w) > 2 and w not in STOPWORDS]


def decisions(root: Path) -> Iterator[tuple[Path, str, str]]:
    """Decision records (ADRs) in the code checkout: (path, title, text)."""
    for rel in DECISION_DIRS:
        folder = root / rel
        for p in sorted(folder.glob("*.md")) if folder.is_dir() else []:
            text = p.read_text(errors="replace")
            heading = re.search(r"^# +(.+)$", text, re.MULTILINE)
            yield p.relative_to(root), (heading.group(1) if heading else p.stem), text


def matches(root: Path, d: Path, terms: list[str], *, strict: bool = False) -> list[str]:
    """Rank tickets and decision records against the search terms.

    strict (used by `new`): a hit needs a term in its title and at least
    half of the terms overall, so unrelated tickets don't block creation.
    """
    terms = list(dict.fromkeys(terms))
    if not terms:
        return []
    need = math.ceil(len(terms) / 2) if strict else 1
    hits = []

    def score(title: str, text: str) -> int:
        title_w, all_w = set(words(title)), set(words(text))
        in_title = [w for w in terms if w in title_w]
        found = [w for w in terms if w in all_w or w in title_w]
        if len(found) < need or (strict and not in_title):
            return 0
        return 2 * len(in_title) + len(found)

    for t in load(d):
        s = score(t.title, t.text)
        if s:
            hits.append((s, t.place == "open", line(t)))
    for rel, title, text in decisions(root):
        s = score(title, text)
        if s:
            hits.append((s, False, f"decision  {rel}  {title}"))
    hits.sort(key=lambda h: (-h[0], not h[1]))
    return [h[2] for h in hits]


# --- commands --------------------------------------------------------------


def cmd_init(root: Path, _args: argparse.Namespace) -> None:
    if not remote_has_branch(root):
        # Build the first commit with plumbing so the code checkout's
        # branch, index and files are never touched.
        blob = git("hash-object", "-w", "--stdin", cwd=root, stdin=README).stdout.strip()
        tree = git("mktree", cwd=root, stdin=f"100644 blob {blob}\tREADME.md\n").stdout.strip()
        commit = git("commit-tree", tree, "-m", "Start tickets", cwd=root).stdout.strip()
        git("push", "--quiet", REMOTE, f"{commit}:refs/heads/{BRANCH}", cwd=root)
        print(f"created '{BRANCH}' on '{REMOTE}'")
    d = checkout(root)
    print(f"tickets checkout at {d.relative_to(root)}/")


def cmd_sync(root: Path, _args: argparse.Namespace) -> None:
    d = refresh(root, write=False)
    print(
        f"{DIRNAME}/ in sync with {UPSTREAM}" if not dirty(d) else f"{DIRNAME}/ has unsaved edits"
    )


def cmd_save(root: Path, args: argparse.Namespace) -> None:
    d = checkout(root)
    commit_all(d, args.message)
    fetch(root)
    rebase_onto_upstream(d)
    save(root, d, args.message)
    print("saved")


def cmd_ls(root: Path, args: argparse.Namespace) -> None:
    d = refresh(root, write=False)
    places = ("open", "closed", "archive") if args.history else ("open",)
    tickets = load(d, places)
    by_id = {t.id: t for t in load(d)}
    if args.status:
        tickets = [t for t in tickets if t.status == args.status]
    if args.tag:
        tickets = [t for t in tickets if args.tag in t.ids("tags")]
    tickets.sort(key=lambda t: (t.place != "open", t.priority, t.get("created")))
    if not tickets:
        print("no tickets")
    capped([line(t, by_id) for t in tickets], cap=10_000 if args.all else CAP)


def cmd_next(root: Path, args: argparse.Namespace) -> None:
    d = refresh(root, write=False)
    tickets = load(d)
    by_id = {t.id: t for t in tickets}
    try:
        who = me(args)
    except Fail:
        who = None
    mine = [
        t
        for t in tickets
        if t.place == "open" and t.status != "open" and who is not None and t.get("assignee") == who
    ]
    ready = [
        t for t in tickets if t.place == "open" and t.status == "open" and not blockers(t, by_id)
    ]
    ready.sort(key=lambda t: (t.priority, t.get("created"), t.id))
    for t in mine:
        print("yours  " + line(t, by_id))
    capped([line(t, by_id) for t in ready], cap=args.n)
    if not mine and not ready:
        print("nothing ready")


def cmd_show(root: Path, args: argparse.Namespace) -> None:
    d = refresh(root, write=False)
    t = find(d, args.id)
    tickets = load(d)
    print(f"# file: {t.path.relative_to(root)}")
    print(t.text.rstrip())
    # Links are stored on one side only; work out the other side here.
    related = {
        "Blocks": [x for x in tickets if t.id in x.ids("blocked_by")],
        "Children": [x for x in tickets if t.id in x.ids("parent")],
        "Mentioned by": [x for x in tickets if x is not t and t.id in x.body],
    }
    for label, items in related.items():
        if items:
            print(f"\n{label}:")
            capped(["  " + line(x) for x in items])


def cmd_claim(root: Path, args: argparse.Namespace) -> None:
    # refresh(write=True) pulls first, and save() refuses if another agent
    # claimed in the meantime, so two agents never both hold a ticket.
    d = refresh(root, write=True)
    t = find(d, args.id)
    who = me(args)
    if t.place != "open":
        raise Fail(f"{t.id} is closed; reopen it first")
    owner = t.get("assignee")
    if t.status != "open" and owner and owner != who and not args.force:
        raise Fail(f"{t.id} is {t.status} by {owner} since {t.get('claimed', '?')}")
    b = blockers(t, {x.id: x for x in load(d)})
    if b and not args.force:
        raise Fail(f"{t.id} is blocked by {', '.join(b)}")
    t.update(status="in_progress", assignee=who, claimed=today())
    save(root, d, f"Claim {t.id}")
    print(line(t))


def cmd_set(root: Path, args: argparse.Namespace) -> None:
    d = refresh(root, write=True)
    t = find(d, args.id)
    fields = {}
    for pair in args.pairs:
        key, eq, value = pair.partition("=")
        if not eq or not key or key == "id":
            raise Fail(f"expected key=value, got '{pair}'")
        if key == "status" and value not in STATUSES:
            raise Fail(f"status must be one of {', '.join(STATUSES)}; use close to close")
        if value.startswith("[") or key in ("tags", "blocked_by", "relates_to", "decisions"):
            value = (
                parse_value(value) if value.startswith("[") else [v for v in value.split(",") if v]
            )
        fields[key] = value or None
    if fields.get("status") == "open":
        # Back to open releases the claim.
        fields.setdefault("assignee", None)
        fields.setdefault("claimed", None)
    t.update(**fields)
    save(root, d, f"Update {t.id}: {', '.join(fields)}")
    print(line(t))


def cmd_close(root: Path, args: argparse.Namespace) -> None:
    d = refresh(root, write=True)
    t = find(d, args.id)
    if t.place != "open":
        raise Fail(f"{t.id} is already closed")
    # The reason is the record future agents find when the idea comes back.
    if args.resolution != "done" and not args.reason:
        raise Fail(f"--reason is required for {args.resolution}")
    if args.resolution in ("duplicate", "superseded") and not args.by:
        raise Fail(f"--by <id> is required for {args.resolution}")
    if args.by:
        find(d, args.by)
    t.update(
        status="closed",
        resolution=args.resolution,
        reason=args.reason,
        by=args.by,
        closed=today(),
    )
    move(d, t, "closed")
    save(root, d, f"Close {t.id} as {args.resolution}")
    print(line(t))


def cmd_reopen(root: Path, args: argparse.Namespace) -> None:
    d = refresh(root, write=True)
    t = find(d, args.id)
    if t.place == "open":
        raise Fail(f"{t.id} is not closed")
    note = f"\nReopened {today()}: {' '.join(args.reason.split())}\n"
    t.update(
        status="open",
        resolution=None,
        reason=None,
        by=None,
        closed=None,
        assignee=None,
        claimed=None,
    )
    t.path.write_text(t.text.rstrip("\n") + "\n" + note)
    move(d, t, "open")
    save(root, d, f"Reopen {t.id}")
    print(line(Ticket(t.path, "open")))


def cmd_archive(root: Path, args: argparse.Namespace) -> None:
    d = refresh(root, write=True)
    cutoff = (utc_today() - dt.timedelta(days=args.days)).isoformat()
    old = [t for t in load(d, ("closed",)) if t.get("closed", today()) < cutoff]
    for t in old:
        move(d, t, "archive")
    save(root, d, f"Archive {len(old)} closed tickets")
    print(f"archived {len(old)}")


def cmd_search(root: Path, args: argparse.Namespace) -> None:
    d = refresh(root, write=False)
    found = matches(root, d, words(" ".join(args.terms)))
    if not args.history:
        found = [f for f in found if not f.split("  ")[1].startswith(("closed", "archive"))]
    capped(found) if found else print("no matches")


def cmd_new(root: Path, args: argparse.Namespace) -> None:
    d = refresh(root, write=True)
    if not args.force:
        found = matches(root, d, words(args.title + " " + (args.description or "")), strict=True)
        if found:
            print("Related tickets or decisions exist. Read them, then add to one")
            print("or rerun with --force (and --relates-to / --decision):")
            capped(found, cap=8)
            raise SystemExit(2)
    existing = {t.id for t in load(d)}
    tid = "t-" + secrets.token_hex(2)
    while tid in existing:
        tid = "t-" + secrets.token_hex(2)
    fields = {
        "id": tid,
        "status": "open",
        "priority": str(args.priority),
        "type": args.type,
        "tags": args.tags,
        "blocked_by": args.blocked_by,
        "parent": args.parent,
        "relates_to": args.relates_to,
        "decisions": args.decision,
        "created": today(),
    }
    body = f"# {args.title}\n"
    if args.description:
        body += f"\n{args.description.strip()}\n"
    if args.ac:
        body += "\n## Acceptance criteria\n\n" + "".join(f"- [ ] {c}\n" for c in args.ac)
    path = d / f"{tid}.md"
    path.write_text(set_fields(body, fields))
    save(root, d, f"New {tid}: {args.title}")
    print(f"{tid}  {path.relative_to(root)}")


type Command = Callable[[Path, argparse.Namespace], None]


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="tickets", description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name: str, fn: Command, help_: str) -> argparse.ArgumentParser:
        s = sub.add_parser(name, help=help_)
        s.set_defaults(fn=fn)
        return s

    add("init", cmd_init, "create the tickets branch (once) and the local checkout")
    add("sync", cmd_sync, "pull the latest tickets into .tickets/")
    s = add("save", cmd_save, "commit and push hand edits in .tickets/")
    s.add_argument("-m", "--message", required=True)

    s = add("ls", cmd_ls, "one line per ticket")
    s.add_argument("--status", choices=STATUSES)
    s.add_argument("--tag")
    s.add_argument("--history", action="store_true", help="include closed and archived")
    s.add_argument("--all", action="store_true", help="no output cap")

    s = add("next", cmd_next, "your claimed tickets, then ready ones by priority")
    s.add_argument("-n", type=int, default=5)
    s.add_argument("--as", dest="as_", default="")

    s = add("show", cmd_show, "print a ticket and what links to it")
    s.add_argument("id")

    s = add("claim", cmd_claim, "mark a ticket in_progress under your name")
    s.add_argument("id")
    s.add_argument("--as", dest="as_", default="")
    s.add_argument("--force", action="store_true")

    s = add("set", cmd_set, "set front-matter fields: key=value (empty value removes)")
    s.add_argument("id")
    s.add_argument("pairs", nargs="+")

    s = add("close", cmd_close, "close with a resolution and reason")
    s.add_argument("id")
    s.add_argument("resolution", nargs="?", choices=RESOLUTIONS, default="done")
    s.add_argument("--reason")
    s.add_argument("--by", help="the ticket this duplicates or is superseded by")

    s = add("reopen", cmd_reopen, "bring a closed or archived ticket back")
    s.add_argument("id")
    s.add_argument("--reason", required=True)

    s = add("archive", cmd_archive, "move old closed tickets to archive/")
    s.add_argument("--days", type=int, default=90)

    s = add("search", cmd_search, "search tickets and decision records")
    s.add_argument("terms", nargs="+")
    s.add_argument("--history", action="store_true", help="include closed and archived")

    s = add("new", cmd_new, "create a ticket after checking for related work")
    s.add_argument("title")
    s.add_argument("-d", "--description")
    s.add_argument("--ac", action="append", default=[], help="acceptance criterion (repeat)")
    s.add_argument("-p", "--priority", type=int, choices=range(1, 5), default=3)
    s.add_argument("-t", "--type", default="task", choices=("task", "bug", "feature", "chore"))
    s.add_argument("--tags", nargs="*", default=[])
    s.add_argument("--blocked-by", nargs="*", default=[])
    s.add_argument("--parent")
    s.add_argument("--relates-to", nargs="*", default=[])
    s.add_argument("--decision", nargs="*", default=[], help="decision record id, e.g. 0004")
    s.add_argument("--force", action="store_true", help="create despite related matches")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        args.fn(repo_root(), args)
    except Fail as e:
        print(str(e), file=sys.stderr)
        return e.code
    return 0


if __name__ == "__main__":
    sys.exit(main())
