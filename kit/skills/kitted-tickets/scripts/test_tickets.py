#!/usr/bin/env python3
"""Self-check for tickets.py. Run: python3 kit/skills/kitted-tickets/scripts/test_tickets.py"""

import contextlib
import importlib.util
import io
import os
import subprocess
import tempfile
from pathlib import Path

spec = importlib.util.spec_from_file_location("tickets", os.path.join(os.path.dirname(__file__), "tickets.py"))
assert spec and spec.loader
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)

repo = Path(tempfile.mkdtemp())
root = repo / ".kitted" / "tickets"
git_env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
subprocess.run(["git", "init", "-q", str(repo)], check=True)


def run(*argv, agent="agent-a"):
    os.environ["KITTED_AGENT"] = agent
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(list(argv), root=root)
    return code, out.getvalue() + err.getvalue()


def ok(*argv, **kw):
    code, out = run(*argv, **kw)
    assert code == 0, (argv, code, out)
    return out.strip()


ok("init")
assert (root / "closed").is_dir() and (root / "archive").is_dir()
(repo / "docs/adr").mkdir(parents=True)
(repo / "docs/adr/0001-gateway-rate-limits.md").write_text(
    "# ADR 0001: Enforce rate limits at the gateway\n\nWe rejected per-agent limits in the runner.\n")

# Create, with acceptance criteria and a forward link only.
schema = ok("create", "Write runner config schema", "-d", "Define runner.yaml", "--ac", "Validated in CI", "-p", "1")
retry = ok("create", "Add retry budget to agent runner", "--blocked-by", schema, "--tags", "runner")
assert cli.ID_RE.fullmatch(schema) and cli.ID_RE.fullmatch(retry)
text = (root / f"{schema}.md").read_text()
assert "- [ ] Validated in CI" in text and "blocked_by" not in text  # reverse link is never stored
assert f"blocked_by: [{schema}]" in (root / f"{retry}.md").read_text()

# Create refuses when related tickets or ADRs exist, and shows them in one line each.
code, out = run("create", "Add rate limiting to agent runner")
assert code == 2, out
assert retry in out and "adr-0001" in out and len(out.splitlines()) <= 5, out
limit = ok("create", "Add rate limiting to agent runner", "--force", "--decision", "0001",
           "-d", f"Interacts with {retry}.")

# next: only unblocked open tickets, priority first, capped.
nxt = ok("next")
assert nxt.splitlines()[0].startswith(schema) and retry not in nxt, nxt
code, out = run("next", "--limit", "1")
assert "+1 more" in out, out

# Claims are leases: another agent cannot take a live claim, but can take an expired one.
ok("claim", schema)
code, out = run("claim", schema, agent="agent-b")
assert code == 1 and "claimed by agent-a" in out, out
t = cli.load(root / f"{schema}.md")
t.meta["claimed_at"] = "2020-01-01T00:00:00Z"
t.save()
ok("claim", schema, agent="agent-b")
assert "claimed_by: agent-b" in (root / f"{schema}.md").read_text()
code, out = run("claim", retry)
assert code == 1 and "blocked" in out, out

# show computes backlinks: blocks, referenced by (body mention), decisions, commits.
(repo / "x.txt").write_text("x")
subprocess.run(["git", "-C", str(repo), "add", "x.txt"], check=True)
subprocess.run(["git", "-C", str(repo), "commit", "-qm", f"feat: schema\n\nRefs: {schema}"], check=True, env=git_env)
show = ok("show", schema)
assert "Blocks:" in show and retry in show.split("Blocks:")[1], show
assert "feat: schema" in show, show
show = ok("show", retry)
assert "Referenced by:" in show and limit in show, show
assert "Blocked by:" in show
assert "adr-0001" in ok("show", limit)

# Cycles are refused.
code, out = run("link", schema, "blocked_by", retry)
assert code == 1 and "cycle" in out, out

# Close moves the file, reports what it unblocked, and requires a reason for non-done closes.
out = ok("close", schema)
assert "now unblocked: " + retry in out and (root / "closed" / f"{schema}.md").exists()
code, out = run("close", limit, "--resolution", "wontfix")
assert code == 1 and "--reason" in out
ok("close", limit, "--resolution", "wontfix", "--reason", "Gateway enforces limits")
code, out = run("close", retry, "--resolution", "superseded", "--reason", "x")
assert code == 1 and "--by" in out

# Search: active only by default; --history adds closed tickets and ADRs, one line each.
assert "no matches" in ok("search", "rate")
hist = ok("search", "rate", "--history")
assert limit in hist and "wontfix" in hist and "Gateway enforces limits" in hist and "adr-0001" in hist, hist
assert retry in ok("search", "budget")

# ls hides closed tickets unless --all.
assert schema not in ok("ls") and schema in ok("ls", "--all")

# Reopen moves the ticket back; archive moves old closed tickets out of closed/.
ok("reopen", limit, "--reason", "Gateway limits proved too coarse")
assert (root / f"{limit}.md").exists() and "resolution" not in (root / f"{limit}.md").read_text()
t = cli.load(root / "closed" / f"{schema}.md")
t.meta["closed"] = "2020-01-01"
t.save()
assert "archived 1" in ok("archive", "--older-than", "30")
assert (root / "archive" / f"{schema}.md").exists()
assert schema in ok("search", "schema", "--history")  # archive stays searchable

# set edits plain fields only.
ok("set", retry, "priority=3", "tags=runner,infra")
assert "priority: 3" in (root / f"{retry}.md").read_text()
code, out = run("set", retry, "priority=12")
assert code == 1
code, out = run("set", retry, "status=closed")
assert code == 1 and "use claim/close/reopen/link" in out

# check reports broken references and misplaced files.
assert ok("check").endswith("ok")
(root / "t-dead.md").write_text("---\nid: t-dead\nstatus: open\nblocked_by: [t-0000]\n---\n# Broken\n")
code, out = run("check")
assert code == 1 and "missing t-0000" in out, out

# Frontmatter round-trips values that need quoting.
t = cli.load(root / f"{retry}.md")
t.meta["reason"] = 'Needs "quotes": and colons'
t.save()
assert cli.load(root / f"{retry}.md").meta["reason"] == 'Needs "quotes": and colons'


# ---------- tickets branch sync: two clones sharing one remote ----------
import shutil
import sys

cli.FETCH_EVERY = 0  # reads always fetch in tests
base = Path(tempfile.mkdtemp())
remote = base / "remote.git"
subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)


def clone(name):
    d = base / name
    subprocess.run(["git", "clone", "-q", str(remote), str(d)], check=True, env=git_env, stderr=subprocess.DEVNULL)
    for k, v in (("user.name", name), ("user.email", f"{name}@t")):
        subprocess.run(["git", "-C", str(d), "config", k, v], check=True)
    return d


def git_in(d, *args):
    return subprocess.run(["git", "-C", str(d), *args], capture_output=True, text=True, check=True).stdout


def sh(d, *argv, agent):
    cwd = os.getcwd()
    os.chdir(d)
    os.environ["KITTED_AGENT"] = agent
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.main(list(argv))
    finally:
        os.chdir(cwd)
    return code, out.getvalue() + err.getvalue()


a_dir = clone("agent-a")
(a_dir / "README.md").write_text("code\n")
git_in(a_dir, "add", "README.md")
git_in(a_dir, "commit", "-qm", "init")
git_in(a_dir, "push", "-q", "origin", "main")

code, out = sh(a_dir, "init", "--branch", "tickets", agent="agent-a")
assert code == 0 and "created origin/tickets" in out, out
assert (a_dir / ".kitted/tickets.yml").read_text().count("branch: tickets") == 1
git_in(a_dir, "add", ".kitted/tickets.yml")
git_in(a_dir, "commit", "-qm", "chore: tickets on the tickets branch")
git_in(a_dir, "push", "-q", "origin", "main")
b_dir = clone("agent-b")

# A ticket created in clone A is on the remote branch and visible from clone B.
code, tid = sh(a_dir, "create", "Build the agent runner", "--ac", "Runs one agent", agent="agent-a")
tid = tid.strip()
assert code == 0 and cli.ID_RE.fullmatch(tid), tid
assert f"{tid}.md" in git_in(a_dir, "ls-tree", "--name-only", "origin/tickets")
assert not (a_dir / ".kitted/tickets").exists() and git_in(a_dir, "status", "--porcelain") == ""
assert "tickets: create" in git_in(a_dir, "log", "-1", "--format=%s", "origin/tickets")
code, out = sh(b_dir, "next", agent="agent-b")
assert code == 0 and tid in out, out

# Claim race: B's push is rejected because A claims first (a pre-push hook in B makes
# A claim at the last moment). B retries against the new state and is refused.
hook = b_dir / ".git/hooks/pre-push"
flag = base / "raced"
hook.write_text(f"""#!/bin/sh
[ -e "{flag}" ] && exit 0
touch "{flag}"
cd "{a_dir}" && env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE KITTED_AGENT=agent-a \\
  "{sys.executable}" "{os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tickets.py')}" claim {tid} >/dev/null
exit 0
""")
hook.chmod(0o755)
code, out = sh(b_dir, "claim", tid, agent="agent-b")
assert flag.exists(), "race hook did not run"
assert code == 1 and "claimed by agent-a" in out, out
hook.unlink()
show = git_in(a_dir, "show", f"origin/tickets:{tid}.md")
assert "claimed_by: agent-a" in show and "agent-b" not in show, show

# Edits and reviews sync too; a ticket in review is not offered by next.
code, out = sh(a_dir, "edit", tid, "--note", "runner skeleton pushed", "--check", "1", agent="agent-a")
assert code == 0, out
code, out = sh(a_dir, "review", tid, "--link", "https://example.invalid/pr/1", agent="agent-a")
assert code == 0 and "in review" in out, out
code, out = sh(b_dir, "show", tid, agent="agent-b")
assert "status: in_review" in out and "runner skeleton pushed" in out and "- [x] Runs one agent" in out, out
code, out = sh(b_dir, "claim", tid, agent="agent-b")
assert code == 1 and "in review by agent-a" in out, out

# CI path: a Fixes: trailer on main closes the ticket on the tickets branch.
(a_dir / "runner.py").write_text("print('run')\n")
git_in(a_dir, "add", "runner.py")
git_in(a_dir, "commit", "-qm", f"feat: runner\n\nFixes: {tid}")
code, out = sh(a_dir, "close-from-commits", "HEAD~1..HEAD", agent="ci")
assert code == 0 and f"{tid} closed:done" in out, out
code, out = sh(b_dir, "ls", "--all", agent="agent-b")
assert "closed:done" in out and "Fixed in" in out, out
code, out = sh(a_dir, "close-from-commits", "HEAD~1..HEAD", agent="ci")
assert "no open tickets" in out, out

# Offline: reads fall back to the last synced state; writes refuse.
git_in(b_dir, "remote", "set-url", "origin", str(base / "missing.git"))
code, out = sh(b_dir, "ls", "--all", agent="agent-b")
assert code == 0 and tid in out and "could not reach origin" in out, out
code, out = sh(b_dir, "create", "Offline ticket", "--force", agent="agent-b")
assert code == 1 and "cannot fetch" in out, out
git_in(b_dir, "remote", "set-url", "origin", str(remote))

# A refused create (related ticket found) pushes nothing.
before = git_in(a_dir, "rev-parse", "origin/tickets")
code, out = sh(a_dir, "create", "Build the agent runner again", agent="agent-a")
assert code == 2, out
git_in(a_dir, "fetch", "-q", "origin")
assert git_in(a_dir, "rev-parse", "origin/tickets") == before
shutil.rmtree(base, ignore_errors=True)

print("test_tickets: ok")
