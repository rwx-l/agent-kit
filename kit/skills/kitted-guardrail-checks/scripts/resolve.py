#!/usr/bin/env python3
"""Resolve the standards that apply to one workflow step.

Usage:
  python3 resolve.py --phase review [--files a.ts b.ts | --files-from -] [--root .] [--out PREFIX]
  python3 resolve.py --suggest [--root .]     print a `sources:` block for this repo

Sources, lowest to highest precedence: each `sources:` entry in .kitted/guardrails.yaml,
in order, then each entry in .kitted/guardrails.local.yaml. An entry is either
  - pack: <name>           a pack shipped with this skill (assets/<name>.yaml), e.g.
                           baseline-security, or a stack pack, e.g. stack-go
  - path: <file or dir>    your own rule files
  - git: <url>             a pack repo, pinned with `ref:` (tag, SHA, or branch). Optional
                           `path:` (subfolder) and `pack:` (pack ids or globs, such as
                           `baseline/*` or `stacks/stack-go`; default the root files). A pasted
                           .../-/tree/<ref>/<path> URL fills `ref` and `path`. Cached per URL and
                           ref in $SWEE_GUARDRAILS_CACHE or the temp dir; a branch stays at the
                           commit first cached. If it cannot be fetched: a warning, or an error
                           with --strict or when CI is set.
With no `sources:` key, the sources are every baseline-* pack plus the stack packs
whose marker file is in the repo root. A config file's inline `rules:` load after its sources.
A rule with the same id in a later source replaces the earlier one.

Then applies `overrides:` (severity changes and suppressions) from both config files.
Filters: phase and changed file paths.

Output: JSON on stdout. With --out, writes the rules file and a triage view, and
prints a summary only. Exit 1 on invalid config.
"""

import argparse
import datetime
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

try:
    import yaml
except ImportError:
    print("Error: pyyaml is required. Install it with: pip install pyyaml", file=sys.stderr)
    sys.exit(1)

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(SKILL_DIR, "assets")
# Every .yaml in assets/ except the example config is a pack, named by its file stem.
PACKS = sorted(f[:-len(".yaml")] for f in os.listdir(ASSETS)
               if f.endswith(".yaml") and f != "guardrails.example.yaml")
SEVERITIES = ("MUST", "SHOULD", "MAY")
REQUIRED = ("id", "title", "severity", "rule")
# The triage pass sees only these fields: enough to decide relevance, not to grade.
TRIAGE_FIELDS = ("id", "title", "severity", "applies_when", "skip_when")

# Marker file -> stack pack. Used only for the default sources (no `sources:` key) and --suggest.
STACK_MARKERS = {
    "go.mod": "stack-go",
    "pom.xml": "stack-java",
    "build.gradle": "stack-java",
    "build.gradle.kts": "stack-java",
    "tsconfig.json": "stack-typescript",
    "pyproject.toml": "stack-python",
    "requirements.txt": "stack-python",
    "setup.py": "stack-python",
}
STACK_PACKS = sorted(set(STACK_MARKERS.values()))
GENERAL_PACKS = [p for p in PACKS if p.startswith("baseline-")]

CACHE_ENV = "SWEE_GUARDRAILS_CACHE"
GIT_TIMEOUT = 60  # seconds per git call
# A browser URL for a folder: GitLab .../-/tree/<ref>/<path>, GitHub .../tree/<ref>/<path>.
# A ref with a `/` in it cannot be told apart from the path, so set `ref:` and `path:` instead.
TREE_URL = re.compile(r"^(?P<base>https?://.+?)(?:\.git)?/(?:-/)?tree/(?P<ref>[^/?#]+)(?:/(?P<path>[^?#]*?))?/?(?:[?#].*)?$")


def pack_file(name):
    return os.path.join(ASSETS, f"{name}.yaml")


def default_sources(root):
    return [{"pack": p} for p in GENERAL_PACKS] + [{"pack": p} for p in detect_stacks(root)]


class ConfigError(Exception):
    pass


class FetchError(Exception):
    pass


def load_yaml(path):
    with open(path) as f:
        return yaml.safe_load(f)


def load_config(root, name):
    path = os.path.join(root, ".kitted", name)
    if not os.path.exists(path):
        return {}
    data = load_yaml(path) or {}
    if not isinstance(data, dict):
        raise ConfigError(f"{path}: top level must be a mapping")
    return data


def rule_files(path):
    if os.path.isfile(path):
        return [path]
    if os.path.isdir(path):
        return sorted(
            os.path.join(path, f) for f in os.listdir(path)
            if f.endswith((".yaml", ".yml")) and not f.startswith(".")  # skips .gitlab-ci.yml in a pack repo
        )
    raise ConfigError(f"source not found: {path}. Fix the `path:` in .kitted/guardrails.yaml, "
                      "or create the rule file or folder it names.")


def pack_ids(base):
    """{pack id: file} for a pack repo: each rule file at the root (`team-api`) or one folder down
    (`baseline/baseline-auth`). Deeper folders, and folders that start with `.`, are data."""
    ids = {os.path.splitext(os.path.basename(f))[0]: f for f in rule_files(base)}
    for d in sorted(os.listdir(base)):
        if not d.startswith(".") and os.path.isdir(os.path.join(base, d)):
            ids.update({f"{d}/{os.path.splitext(os.path.basename(f))[0]}": f for f in rule_files(os.path.join(base, d))})
    return ids


def parse_tree_url(url):
    """Return (repo url, ref, path) for a pasted folder URL, else (url, None, None)."""
    m = TREE_URL.match(url)
    return (m["base"], m["ref"], m["path"] or None) if m else (url, None, None)


def cache_dir(url, ref):
    # The user id keeps users apart in a shared /tmp. Windows has no getuid, and its temp dir is per user.
    user = f"-{os.getuid()}" if hasattr(os, "getuid") else ""
    base = os.environ.get(CACHE_ENV) or os.path.join(tempfile.gettempdir(), f"kitted-guardrail{user}")
    return os.path.join(base, hashlib.sha256(f"{url}\n{ref}".encode()).hexdigest()[:16])


def git_env():
    """Git that never waits for a password: a fetch with no credentials fails fast."""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": os.environ.get("GIT_ASKPASS", "true")}
    ssh = env.get("GIT_SSH_COMMAND", "ssh")
    if "BatchMode" not in ssh:
        env["GIT_SSH_COMMAND"] = f"{ssh} -o BatchMode=yes"
    return env


def run_git(*args, cwd=None):
    try:
        p = subprocess.run(["git", *args], cwd=cwd, env=git_env(), capture_output=True, text=True, timeout=GIT_TIMEOUT)
    except FileNotFoundError:
        raise FetchError("git is not installed")
    except subprocess.TimeoutExpired:
        raise FetchError(f"git {args[0]} took more than {GIT_TIMEOUT}s")
    if p.returncode:
        raise FetchError(" ".join(p.stderr.split()) or f"git {args[0]} failed")  # git's messages span lines
    return p.stdout.strip()


def fetch_git(url, ref):
    """Return (checkout dir, commit). Fetch once per URL and ref; later runs use the cache, so a
    tag or SHA reproduces and a branch stays at the commit first fetched on this machine."""
    dest = cache_dir(url, ref)
    if os.path.lexists(dest):
        # lstat: a dangling symlink must reach the error below, not raise FileNotFoundError.
        foreign = hasattr(os, "getuid") and os.lstat(dest).st_uid != os.getuid()
        if os.path.islink(dest) or not os.path.isdir(dest) or foreign:
            raise ConfigError(f"git source cache {dest} is not a folder you own. Delete it and run again.")
        return dest, run_git("rev-parse", "HEAD", cwd=dest)
    os.makedirs(os.path.dirname(dest), mode=0o700, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".fetch-", dir=os.path.dirname(dest))
    try:
        try:  # a tag or branch
            run_git("clone", "--quiet", "--depth", "1", "--no-recurse-submodules", "--branch", ref, url, tmp)
        except FetchError:  # a commit SHA: clone --branch cannot take one
            shutil.rmtree(tmp)
            os.mkdir(tmp)
            run_git("init", "--quiet", tmp)
            run_git("fetch", "--quiet", "--depth", "1", url, ref, cwd=tmp)
            run_git("checkout", "--quiet", "FETCH_HEAD", cwd=tmp)
        try:
            os.replace(tmp, dest)
        except OSError:  # another run cached it first
            pass
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return dest, run_git("rev-parse", "HEAD", cwd=dest)


def upstream_commit(url, ref):
    """The commit `ref` points at upstream now, or None for a SHA ref or a ref not found."""
    if re.fullmatch(r"[0-9a-f]{7,40}", ref):
        return None
    lines = [l.split("\t") for l in run_git("ls-remote", url, ref, f"{ref}^{{}}").splitlines()]
    peeled = [sha for sha, name in lines if name.endswith("^{}")]  # an annotated tag's commit
    return (peeled or [sha for sha, _ in lines] or [None])[0]


def git_layers(s, name, strict, warnings):
    """Resolve one `- git:` source into (layers, record). When it could not be fetched and the
    run continues without it, layers is [] and record has `error`."""
    url, tree_ref, tree_path = parse_tree_url(str(s["git"]))
    ref, sub = s.get("ref") or tree_ref, s.get("path") or tree_path or ""
    if not ref:
        raise ConfigError(f".kitted/{name}: git source {url}: `ref:` is required. Pin a tag or commit SHA, "
                          "so every run grades the same rules.")
    label = s.get("name") or re.sub(r"\.git$", "", url.rstrip("/")).rsplit("/", 1)[-1].rsplit(":", 1)[-1]
    try:
        checkout, commit = fetch_git(url, ref)
    except FetchError as e:
        msg = f"git source {url} at {ref} could not be fetched: {e}."
        if strict or os.environ.get("CI"):
            raise ConfigError(f"{msg} A required standard would be skipped, so the run stops. Check the URL, "
                              "the ref, and that this machine can read the repo.")
        warnings.append(f"{msg} Its rules are not loaded on this run.")
        return [], {"label": label, "url": url, "ref": ref, "error": str(e)}
    top = os.path.realpath(checkout)
    base = os.path.realpath(os.path.join(checkout, sub))
    if base != top and not base.startswith(top + os.sep):
        raise ConfigError(f".kitted/{name}: git source {url}: `path: {sub}` is outside the repo")
    if not os.path.exists(base):
        raise ConfigError(f".kitted/{name}: git source {url}: no `{sub}` at {ref}")
    available = pack_ids(base)
    for f in available.values():
        if not os.path.realpath(f).startswith(top + os.sep):
            raise ConfigError(f"git source {url}: {os.path.relpath(f, base)} links outside the repo")
    picks = s.get("pack")
    if picks is None:
        if not rule_files(base):
            raise ConfigError(f".kitted/{name}: git source {url}: no packs at the root of {sub or 'the repo'} at {ref}. "
                              f"Pick some with `pack:`, for example `{next(iter(available), 'baseline/x').split('/')[0]}/*`.")
        layers, files = [(base, label, None)], rule_files(base)
    else:
        chosen = []  # a pack two entries match loads once, at the first match
        for p in [picks] if isinstance(picks, str) else picks:
            hits = sorted(i for i in available if fnmatch.fnmatchcase(i, str(p)))
            if not hits:  # an error, not a warning: a typo would drop rules from review without notice
                raise ConfigError(f".kitted/{name}: git source {url}: `pack: {p}` matches no pack. "
                                  f"Packs at {ref}: {', '.join(sorted(available)) or 'none'}")
            chosen += [i for i in hits if i not in chosen]
        layers, files = [(available[i], f"{label}/{i}", None) for i in chosen], [available[i] for i in chosen]
    record = {"label": label, "url": url, "ref": ref, "commit": commit, "dir": base, "cache": checkout,
              "files": [os.path.relpath(f, top) for f in files]}
    return layers, record


def load_rules(path, label, warnings, inline=None):
    """Return (rules, patterns). A file is a list of rules, or a mapping with `rules` and
    `patterns`. `patterns` map rule ids (from any source) to detection signals.
    `inline` is a config file's `rules:` list; `path` is then that config file."""
    loaded, patterns = [], []
    for file, data in ([(path, inline)] if inline is not None else ((f, load_yaml(f)) for f in rule_files(path))):
        data = data or []
        if isinstance(data, dict):
            for rid, pats in (data.get("patterns") or {}).items():
                patterns.append((rid, label, pats, file))
            data = data.get("rules") or []
        for i, r in enumerate(data):
            if isinstance(r, dict) and "stacks" in r:
                warnings.append(f"{file}: {r.get('id')} has `stacks:`, which is no longer used. "
                                "Move stack-specific rules to their own file and list it as a source.")
            missing = [k for k in REQUIRED if not isinstance(r, dict) or not r.get(k)]
            if missing:
                warnings.append(f"{file}: rule #{i + 1} skipped, missing {', '.join(missing)}")
                continue
            if r["severity"] not in SEVERITIES:
                warnings.append(f"{file}: {r['id']} skipped, severity must be one of {SEVERITIES}")
                continue
            if not r.get("why"):  # kept: dropping it would turn the rule off silently
                warnings.append(f"{file}: {r['id']} has no `why`. Add one sentence on the risk it prevents.")
            loaded.append({**r, "source": label, "file": os.path.relpath(file)})
    return loaded, patterns


def detect_stacks(root):
    return sorted({tag for marker, tag in STACK_MARKERS.items()
                   if os.path.exists(os.path.join(root, marker))})


def matches(path, globs):
    return any(fnmatch.fnmatch(path, g) for g in globs)


def as_date(value, where):
    if isinstance(value, datetime.date):
        return value
    try:
        return datetime.date.fromisoformat(str(value))
    except ValueError:
        raise ConfigError(f"{where}: `until` must be YYYY-MM-DD, got {value!r}")


def resolve(phase, files, root, today, default=None, strict=False):
    """`default` overrides the no-config sources (tests); otherwise packs are detected.
    `strict` (validate mode): local overrides cannot suppress or lower a MUST rule."""
    warnings, overridden = [], []
    team = load_config(root, "guardrails.yaml")
    local = load_config(root, "guardrails.local.yaml")

    for cfg, name in ((team, "guardrails.yaml"), (local, "guardrails.local.yaml")):
        for old, hint in (("include_baseline", "list `- pack: baseline-<name>` entries under `sources:`. "
                           "Run `resolve.py --suggest` for a starting list"),
                          ("stacks", "list the stack pack as a source, e.g. `- pack: stack-go` or `- path: stack-nestjs.yaml`. "
                           "Run `resolve.py --suggest` for a starting list"),
                          ("severity", "add an `overrides:` entry: `- id: TEST-002`, `severity: MUST`, `reason: ...`"),
                          ("suppress", "add an `overrides:` entry: `- id: OBS-*`, `suppress: true`, `reason: ...`")):
            if old in cfg:
                raise ConfigError(f".kitted/{name}: `{old}` is no longer supported. Instead, {hint}.")

    explicit = "sources" in team
    team_sources = team["sources"] if explicit else (default if default is not None else default_sources(root))
    layers, packs, gits = [], [], []  # layers: (path, label, inline rules or None)
    for cfg, cfg_sources, name in ((team, team_sources, "guardrails.yaml"), (local, local.get("sources"), "guardrails.local.yaml")):
        for s in cfg_sources or []:
            if isinstance(s, dict) and "git" in s:
                more, record = git_layers(s, name, strict, warnings)
                layers += more
                gits.append(record)
            elif isinstance(s, dict) and "pack" in s:
                if s["pack"] not in PACKS:
                    raise ConfigError(f".kitted/{name}: unknown pack {s['pack']!r}. Shipped packs: {', '.join(PACKS)}")
                packs.append(s["pack"])
                layers.append((pack_file(s["pack"]), s["pack"], None))
            elif isinstance(s, dict) and "path" in s:
                p = os.path.expanduser(s["path"])
                layers.append((p if os.path.isabs(p) else os.path.join(root, p), s.get("name", s["path"]), None))
            else:
                raise ConfigError(f".kitted/{name}: each source needs `pack:`, `path:`, or `git:`, got {s!r}")
        # Inline rules load after the file's own sources, so they can replace any rule listed before them.
        inline = cfg.get("rules")
        if inline is not None and not isinstance(inline, list):
            raise ConfigError(f".kitted/{name}: `rules:` must be a list of rules, in the same format as a pack")
        if inline:
            layers.append((os.path.join(root, ".kitted", name), f".kitted/{name}", inline))
    if explicit and not packs and not any("commit" in g for g in gits):  # a loaded pack repo counts too
        warnings.append("no shipped packs loaded. Add `- pack: <name>` entries under `sources:`, "
                        "or run `resolve.py --suggest` for this repo's default list.")

    by_id, all_patterns, loaded = {}, [], {}
    for path, label, inline in layers:
        rules, patterns = load_rules(path, label, warnings, inline)
        all_patterns += patterns
        loaded[label] = len(rules)
        for r in rules:
            if r["id"] in by_id:
                overridden.append({"id": r["id"], "from": by_id[r["id"]]["source"], "to": label})
            by_id[r["id"]] = r

    # Patterns attach after all layers, so they also apply to a rule a team replaced.
    for rid, label, pats, file in all_patterns:
        if rid in by_id:
            by_id[rid].setdefault("patterns", {}).setdefault(label, []).extend(pats)
        # Shipped packs and pack repos may target their own packs that are not listed.
        elif os.path.dirname(file) != ASSETS and not any(
                os.path.realpath(file).startswith(os.path.realpath(g["cache"]) + os.sep) for g in gits if "cache" in g):
            warnings.append(f"{os.path.relpath(file)}: patterns for unknown rule {rid}")

    # Overrides apply in order, team file first, so the local file wins a severity conflict.
    changed, suppressed, expired, scoped, ignored = [], [], [], {}, []
    for o, is_local in [(o, False) for o in team.get("overrides") or []] + [(o, True) for o in local.get("overrides") or []]:
        rid = o.get("id") if isinstance(o, dict) else None
        if not rid or not o.get("reason"):
            raise ConfigError(f"override {o!r}: `id` and `reason` are required")
        sev, off = o.get("severity"), o.get("suppress", False)
        if sev is not None and sev not in SEVERITIES:
            raise ConfigError(f"override {rid}: `severity` must be one of {SEVERITIES}. "
                              "To turn the rule off, use `suppress: true`.")
        if not isinstance(off, bool):
            raise ConfigError(f"override {rid}: `suppress` must be true or false, got {off!r}")
        if sev is None and not off:
            raise ConfigError(f"override {rid}: set `severity` or `suppress: true`")
        if o.get("paths") and not off:
            raise ConfigError(f"override {rid}: `paths` works only with `suppress: true`")
        # `id` is exact or an fnmatch pattern such as OBS-* or AUTH-00?
        targets = sorted(k for k in by_id if fnmatch.fnmatchcase(k, rid))
        if not targets:
            warnings.append(f"override {rid} matches no rule")
            continue
        entry = {"id": rid, "reason": o["reason"],
                 **({"matched": targets} if targets != [rid] else {}),
                 **({"until": str(o["until"])} if "until" in o else {})}
        if "until" in o and as_date(o["until"], f"override {rid}") < today:
            expired.append(entry)
            continue
        # The local file is not committed, so no reviewer sees it. A gate (validate) does not let it
        # weaken a MUST rule: the rule is graded as the team file sets it.
        if strict and is_local and (off or sev != "MUST"):
            musts = [t for t in targets if by_id[t]["severity"] == "MUST"]
            if musts:
                ignored.append({**entry, "matched": musts})
                targets = [t for t in targets if t not in musts]
                if not targets:
                    continue
                entry = {**entry, "matched": targets}
        if sev is not None:
            for t in targets:
                by_id[t]["severity"] = sev
            changed.append({**entry, "severity": sev})
        if off:
            for t in targets:
                if o.get("paths"):
                    scoped.setdefault(t, []).extend(o["paths"])
                else:
                    by_id.pop(t)
            suppressed.append({**entry, **({"paths": o["paths"]} if o.get("paths") else {})})

    # A fingerprint of every rule after overrides (text, severity, path suppressions), before the
    # phase and file filters, so it changes when the standards change, not when the diff does.
    # Patterns are hashed without their source labels, so the same packs under another name or from
    # a pack repo hash the same.
    unlabelled = lambda r: {**{k: v for k, v in r.items() if k not in ("source", "file", "patterns")},
                            **({"patterns": sorted(p for ps in r["patterns"].values() for p in ps)} if r.get("patterns") else {})}
    digest = hashlib.sha256(json.dumps([[unlabelled(r) for r in sorted(by_id.values(), key=lambda r: r["id"])], scoped],
                                        sort_keys=True, default=str).encode()).hexdigest()[:12]
    rules, filtered = [], 0
    for r in by_id.values():
        if r.get("phases") and phase not in r["phases"]:
            filtered += 1
            continue
        live = [f for f in files if not matches(f, scoped.get(r["id"], []))]
        if files and not live:  # every changed file is covered by a path suppression
            filtered += 1
            continue
        if r.get("paths") and files and not any(matches(f, r["paths"]) for f in live):
            filtered += 1
            continue
        if r["id"] in scoped:
            r["suppressed_paths"] = scoped[r["id"]]
        rules.append(r)

    order = {s: i for i, s in enumerate(SEVERITIES)}
    rules.sort(key=lambda r: (order[r["severity"]], r["id"]))
    return {
        "rules_hash": digest,
        "phase": phase,
        "files": sorted({os.path.normpath(f) for f in files}),  # check.py keeps review FAILs inside these
        "sources": [label for _, label, _ in layers],
        "loaded": loaded,  # rules per source, before overrides and filters
        "default_sources": not explicit,
        "git_sources": gits,  # url, ref, and the commit each loaded from, or `error`
        "rules": rules,
        "filtered_out": filtered,
        "severity_changed": changed,
        "suppressed": suppressed,
        "expired_overrides": expired,
        "local_ignored": ignored,
        "overridden": overridden,
        "warnings": warnings,
    }


def git_run(root, *args):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, check=True).stdout


def git_files(root, base):
    """Files the change touches: changed since the merge-base with `base`, plus untracked
    files git does not ignore. Run files under .kitted/runs are not part of the change."""
    merge_base = git_run(root, "merge-base", "HEAD", base).strip()
    names = git_run(root, "diff", "--name-only", merge_base, "--", ".", ":(exclude).kitted/runs").splitlines()
    names += git_run(root, "ls-files", "--others", "--exclude-standard", "--", ".", ":(exclude).kitted/runs").splitlines()
    return [n for n in names if n]


def git_diff(root, base):
    """The committed and uncommitted change since the merge-base with `base`. New untracked
    files are not in the diff; they are in `files` and every line of them is new."""
    merge_base = git_run(root, "merge-base", "HEAD", base).strip()
    return git_run(root, "diff", merge_base, "--", ".", ":(exclude).kitted/runs")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--phase", help="workflow step: plan, review, or a custom name")
    ap.add_argument("--suggest", action="store_true", help="print a `sources:` block for this repo and exit")
    ap.add_argument("--files", nargs="*", default=[], help="changed or planned file paths")
    ap.add_argument("--files-from", help="read file paths, one per line, from this file or - for stdin")
    ap.add_argument("--root", default=".", help="repository root")
    ap.add_argument("--out", help="path prefix, e.g. .kitted/runs/review. Writes <prefix>.rules.json and "
                    "<prefix>.triage-input.json, and prints a summary instead of the full JSON")
    ap.add_argument("--diff-base", help="add the files changed since the merge-base with this ref, plus "
                    "untracked files, to the file list; with --out, also write <prefix>.diff, "
                    "so triage and graders do not run git")
    ap.add_argument("--strict", action="store_true", help="validate mode: .kitted/guardrails.local.yaml cannot "
                    "suppress or lower a MUST rule; such entries are listed in `local_ignored`")
    ap.add_argument("--today", help=argparse.SUPPRESS)  # for tests
    a = ap.parse_args()

    if a.suggest:
        print("sources:")
        for s in default_sources(a.root):
            print(f"  - pack: {s['pack']}")
        print("  # - path: docs/standards")
        return
    if not a.phase:
        ap.error("--phase is required unless --suggest is given")

    files = list(a.files)
    if a.files_from:
        src = sys.stdin if a.files_from == "-" else open(a.files_from)
        files += [line.strip() for line in src if line.strip()]
    if a.diff_base:
        try:
            files += git_files(a.root, a.diff_base)
        except (OSError, subprocess.CalledProcessError) as e:
            print(f"Error: could not list the change against {a.diff_base}: {getattr(e, 'stderr', '') or e}", file=sys.stderr)
            sys.exit(1)
    today = datetime.date.fromisoformat(a.today) if a.today else datetime.date.today()
    try:
        out = resolve(a.phase, files, a.root, today, strict=a.strict)
    except (ConfigError, yaml.YAMLError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    if not a.out:
        json.dump(out, sys.stdout, indent=2, default=str)
        print()
        return
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(f"{a.out}.rules.json", "w") as f:
        json.dump(out, f, indent=2, default=str)
    with open(f"{a.out}.triage-input.json", "w") as f:
        json.dump({"phase": a.phase, "files": out["files"],
                   "rules": [{k: r[k] for k in TRIAGE_FIELDS if k in r} for r in out["rules"]]},
                  f, indent=2, default=str)
    wrote = [f"{a.out}.rules.json", f"{a.out}.triage-input.json"]
    diff = f"{a.out}.diff"
    if os.path.exists(diff):
        os.remove(diff)  # never leave the last run's diff behind
    if a.diff_base:
        try:
            text = git_diff(a.root, a.diff_base)
            with open(diff, "w") as f:
                f.write(text)
            wrote.append(diff)
        except (OSError, subprocess.CalledProcessError) as e:
            print(f"Error: could not diff against {a.diff_base}: {getattr(e, 'stderr', '') or e}", file=sys.stderr)
            sys.exit(1)
    json.dump({k: v for k, v in out.items() if k != "rules"} | {"rules": len(out["rules"]), "files": len(out["files"]),
              "wrote": wrote}, sys.stdout, indent=2, default=str)
    print()


if __name__ == "__main__":
    main()
