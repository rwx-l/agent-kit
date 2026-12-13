#!/usr/bin/env python3
"""Tickets as Markdown files on a git branch. See ../SKILL.md.

Tickets live on the `tickets` branch of `origin` (override with
TICKETS_BRANCH / TICKETS_REMOTE). The script keeps a detached checkout of
that branch at `<repo>/.tickets/` and pushes every change, so the code
checkout is never touched and parallel agents see each other's changes.

Exit codes: 0 ok, 1 error, 3 someone else changed the same ticket first
(nothing saved).
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

BRANCH = os.environ.get("TICKETS_BRANCH", "tickets")
REMOTE = os.environ.get("TICKETS_REMOTE", "origin")
UPSTREAM = f"{REMOTE}/{BRANCH}"
DIRNAME = ".tickets"

README = f"""# Tickets

Managed with the kitted-tickets skill. Do not edit this branch directly:
use `tickets.py`, which keeps a checkout at `{DIRNAME}/` in each clone.

- `<id>.md` open, in_progress and in_review tickets
- `closed/<id>.md` closed tickets, with a resolution and reason
- `archive/<id>.md` closed tickets moved out of the way by `archive`
"""


class Fail(Exception):
    code = 1


class Conflict(Fail):
    code = 3


def warn(msg):
    print(f"warning: {msg}", file=sys.stderr)


# --- git -------------------------------------------------------------------


def git(*args, cwd=None, check=True, stdin=None):
    p = subprocess.run(
        ["git", *args], cwd=cwd, input=stdin, capture_output=True, text=True
    )
    if check and p.returncode:
        detail = (p.stderr or p.stdout).strip().splitlines()
        raise Fail(f"git {args[0]} failed: {detail[-1] if detail else p.returncode}")
    return p


def repo_root():
    p = git("rev-parse", "--show-toplevel", check=False)
    if p.returncode:
        raise Fail("not inside a git repository")
    root = Path(p.stdout.strip())
    # Running from inside .tickets/ should still find the code checkout.
    if root.name == DIRNAME and (root.parent / ".git").exists():
        root = root.parent
    return root


def remote_has_branch(root):
    p = git("ls-remote", "--exit-code", "--heads", REMOTE, BRANCH, cwd=root, check=False)
    if p.returncode == 2:
        return False
    if p.returncode:
        raise Fail(f"cannot reach remote '{REMOTE}'")
    return True


def fetch(root):
    # Explicit refspec: single-branch clones don't fetch other branches.
    p = git(
        "fetch", "--quiet", REMOTE,
        f"+refs/heads/{BRANCH}:refs/remotes/{UPSTREAM}",
        cwd=root, check=False,
    )
    if p.returncode:
        raise Fail(f"cannot fetch '{BRANCH}' from '{REMOTE}'; nothing was saved")


def exclude_checkout(root):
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


def checkout(root):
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


def dirty(d):
    return bool(git("status", "--porcelain", cwd=d).stdout.strip())


def ahead(d):
    return int(git("rev-list", "--count", f"{UPSTREAM}..HEAD", cwd=d).stdout)


def commit_all(d, message):
    git("add", "-A", cwd=d)
    if git("diff", "--cached", "--quiet", cwd=d, check=False).returncode:
        git("commit", "--quiet", "-m", message, cwd=d)


def rebase_onto_upstream(d):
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


def refresh(root, write):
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


def save(root, d, message, attempts=4):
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


# --- commands --------------------------------------------------------------


def cmd_init(root, args):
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


def cmd_sync(root, args):
    d = refresh(root, write=False)
    print(f"{DIRNAME}/ in sync with {UPSTREAM}" if not dirty(d) else f"{DIRNAME}/ has unsaved edits")


def cmd_save(root, args):
    d = checkout(root)
    commit_all(d, args.message)
    fetch(root)
    rebase_onto_upstream(d)
    save(root, d, args.message)
    print("saved")


def parser():
    p = argparse.ArgumentParser(prog="tickets", description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, help_):
        s = sub.add_parser(name, help=help_)
        s.set_defaults(fn=fn)
        return s

    add("init", cmd_init, "create the tickets branch (once) and the local checkout")
    add("sync", cmd_sync, "pull the latest tickets into .tickets/")
    s = add("save", cmd_save, "commit and push hand edits in .tickets/")
    s.add_argument("-m", "--message", required=True)
    return p


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        args.fn(repo_root(), args)
    except Fail as e:
        print(str(e), file=sys.stderr)
        return e.code
    return 0


if __name__ == "__main__":
    sys.exit(main())
