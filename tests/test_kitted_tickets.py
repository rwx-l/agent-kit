"""Tests for skills/kitted-tickets/scripts/tickets.py.

Git tests build a bare remote and two clones (two agents, alice and bob)
in a temp dir. Run: python3 -m unittest discover tests
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/kitted-tickets/scripts/tickets.py"


def sh(*args, cwd):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout


class Agents(unittest.TestCase):
    """A bare remote with code on main, and two clones: alice and bob."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.remote = base / "remote.git"
        sh("git", "init", "--quiet", "--bare", "-b", "main", str(self.remote), cwd=base)
        seed = base / "seed"
        sh("git", "clone", "--quiet", str(self.remote), str(seed), cwd=base)
        self.ident(seed, "seed")
        (seed / "docs/adr").mkdir(parents=True)
        (seed / "docs/adr/0001-no-rate-limits-in-runner.md").write_text(
            "# Rate limiting belongs at the gateway\n\nNot in the agent runner.\n"
        )
        (seed / "app.py").write_text("print('hi')\n")
        sh("git", "add", "-A", cwd=seed)
        sh("git", "commit", "--quiet", "-m", "seed", cwd=seed)
        sh("git", "push", "--quiet", "origin", "main", cwd=seed)
        self.a = self.clone("alice")
        self.b = self.clone("bob")

    def tearDown(self):
        self.tmp.cleanup()

    def ident(self, repo, name):
        sh("git", "config", "user.name", name, cwd=repo)
        sh("git", "config", "user.email", f"{name}@example.com", cwd=repo)

    def clone(self, name):
        path = Path(self.tmp.name) / name
        sh("git", "clone", "--quiet", str(self.remote), str(path), cwd=self.tmp.name)
        self.ident(path, name)
        return path

    def run_t(self, repo, *args, code=0):
        """Run the tickets script in repo and check its exit code."""
        env = {k: v for k, v in os.environ.items() if k != "TICKETS_AGENT"}
        p = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=repo, capture_output=True, text=True, env=env,
        )
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def start(self):
        self.run_t(self.a, "init")
        self.run_t(self.b, "init")

    def write(self, repo, name, text):
        """Write a file in repo's tickets checkout without saving it."""
        path = repo / ".tickets" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def make(self, repo, tid, title, place="", **fields):
        """Write a ticket file by hand and save it, without `tickets new`."""
        meta = {"id": tid, "status": "open", "priority": "3", "created": "2026-12-01"}
        meta.update(fields)
        front = "".join(f"{k}: {v}\n" for k, v in meta.items())
        self.write(repo, f"{place}{tid}.md", f"---\n{front}---\n# {title}\n")
        self.run_t(repo, "save", "-m", f"add {tid}")
        return tid

    def pre_push_race(self, repo, other_command):
        """On repo's next push, first run other_command in alice's clone."""
        flag = Path(self.tmp.name) / "raced"
        if flag.exists():
            flag.unlink()
        hook = repo / ".git/hooks/pre-push"
        hook.write_text(
            "#!/bin/sh\n"
            f'[ -e "{flag}" ] && exit 0\n'
            f'touch "{flag}"\n'
            f'cd "{self.a}" && env -u GIT_DIR -u GIT_WORK_TREE -u GIT_INDEX_FILE '
            f"sh -c '{other_command}' >/dev/null\n"
        )
        hook.chmod(0o755)

    def tickets_cmd(self, *args):
        """A shell command line that runs the tickets script."""
        return f'"{sys.executable}" "{SCRIPT}" ' + " ".join(args)


class AgentsTest(Agents):
    def test_agents_start_from_the_same_main(self):
        for repo in (self.a, self.b):
            self.assertTrue((repo / "app.py").exists())
            self.assertEqual(sh("git", "branch", "--show-current", cwd=repo).strip(), "main")


if __name__ == "__main__":
    unittest.main()
