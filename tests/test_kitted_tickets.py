"""Tests for skills/kitted-tickets/scripts/tickets.py.

Git tests build a bare remote and two clones (two agents, alice and bob)
in a temp dir. Run: python3 -m unittest discover tests
"""

import importlib.util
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
            cwd=repo,
            capture_output=True,
            text=True,
            env=env,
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


class SyncTest(Agents):
    def test_init_leaves_code_checkout_alone(self):
        self.run_t(self.a, "init")
        self.assertEqual(sh("git", "status", "--porcelain", cwd=self.a), "")
        self.assertEqual(sh("git", "branch", "--show-current", cwd=self.a).strip(), "main")
        self.assertTrue((self.a / ".tickets/README.md").exists())
        # A second clone picks up the existing branch instead of creating one.
        self.assertIn("checkout at .tickets/", self.run_t(self.b, "init"))

    def test_saved_edits_reach_other_agents(self):
        self.start()
        self.write(self.a, "t-0001.md", "hello\n")
        self.run_t(self.a, "save", "-m", "add")
        self.run_t(self.b, "sync")
        self.assertEqual((self.b / ".tickets/t-0001.md").read_text(), "hello\n")
        self.assertEqual(sh("git", "status", "--porcelain", cwd=self.a), "")

    def test_edits_to_different_files_merge(self):
        self.start()
        self.write(self.a, "t-0001.md", "from alice\n")
        self.write(self.b, "t-0002.md", "from bob\n")
        self.run_t(self.a, "save", "-m", "alice")
        self.run_t(self.b, "save", "-m", "bob")  # behind: rebased, then pushed
        self.run_t(self.a, "sync")
        self.assertTrue((self.a / ".tickets/t-0002.md").exists())
        self.assertTrue((self.b / ".tickets/t-0001.md").exists())

    def test_same_file_edit_is_refused(self):
        self.start()
        self.write(self.a, "t-0001.md", "first\n")
        self.run_t(self.a, "save", "-m", "add")
        self.run_t(self.b, "sync")
        self.write(self.a, "t-0001.md", "alice\n")
        self.run_t(self.a, "save", "-m", "alice")
        self.write(self.b, "t-0001.md", "bob\n")
        out = self.run_t(self.b, "save", "-m", "bob", code=3)
        self.assertIn("Not saved", out)
        self.assertIn("+bob", out)  # the lost change is shown
        self.assertEqual((self.b / ".tickets/t-0001.md").read_text(), "alice\n")

    def test_push_race_is_retried_or_refused(self):
        self.start()
        self.write(self.a, "shared.md", "first\n")
        self.run_t(self.a, "save", "-m", "add")
        self.run_t(self.b, "sync")
        # Alice pushes another file in the gap between Bob's fetch and push.
        self.pre_push_race(
            self.b, "echo alice > .tickets/a.md && " + self.tickets_cmd("save", "-m", "a")
        )
        self.write(self.b, "b.md", "bob\n")
        self.run_t(self.b, "save", "-m", "b")
        self.assertTrue((self.b / ".tickets/a.md").exists())
        # Same file: Bob loses and nothing of his is pushed.
        self.pre_push_race(
            self.b, "echo alice > .tickets/shared.md && " + self.tickets_cmd("save", "-m", "s")
        )
        self.write(self.b, "shared.md", "bob\n")
        self.run_t(self.b, "save", "-m", "s", code=3)
        self.run_t(self.a, "sync")
        self.assertEqual((self.a / ".tickets/shared.md").read_text(), "alice\n")

    def test_sync_works_offline_but_save_does_not(self):
        self.start()
        self.remote.rename(self.remote.with_suffix(".gone"))
        self.assertIn("cannot reach the remote", self.run_t(self.a, "sync"))
        self.write(self.a, "t-0001.md", "x\n")
        self.assertIn("cannot fetch", self.run_t(self.a, "save", "-m", "x", code=1))


class FileFormatTest(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("tickets", SCRIPT)
        self.t = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.t)
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_parse_inline_and_block_lists(self):
        meta, body = self.t.parse(
            "---\nid: t-1\ntags: [a, 'b']\nblocked_by:\n  - t-2\n  - t-3\n"
            'reason: "x: y"\n---\n# Title\n'
        )
        self.assertEqual(meta["tags"], ["a", "b"])
        self.assertEqual(meta["blocked_by"], ["t-2", "t-3"])
        self.assertEqual(meta["reason"], "x: y")
        self.assertEqual(body, "# Title\n")

    def test_set_fields_changes_adds_and_removes(self):
        text = "---\nid: t-1\nstatus: open\nblocked_by:\n  - t-2\n---\n# T\n"
        out = self.t.set_fields(text, {"status": "closed", "blocked_by": None, "reason": "a: b"})
        meta, body = self.t.parse(out)
        self.assertEqual(meta, {"id": "t-1", "status": "closed", "reason": "a: b"})
        self.assertEqual(body, "# T\n")
        self.assertNotIn("t-2", out)

    def test_folder_decides_place_and_status(self):
        (self.d / "closed").mkdir()
        (self.d / "t-0001.md").write_text("---\nid: t-0001\nstatus: in_progress\n---\n# Open\n")
        (self.d / "closed/t-0002.md").write_text("---\nid: t-0002\nstatus: open\n---\n# Done\n")
        (self.d / "README.md").write_text("# not a ticket\n")
        tickets = {t.id: t for t in self.t.load(self.d)}
        self.assertEqual(sorted(tickets), ["t-0001", "t-0002"])
        self.assertEqual(tickets["t-0001"].status, "in_progress")
        self.assertEqual(tickets["t-0002"].status, "closed")
        self.assertEqual(self.t.find(self.d, "t-0002").title, "Done")


class ReadTest(Agents):
    def test_next_offers_ready_tickets_by_priority(self):
        self.start()
        self.make(self.a, "t-0001", "Create schema", priority="2")
        self.make(self.a, "t-0002", "Backfill data", priority="1", blocked_by="[t-0001]")
        self.make(self.a, "t-0003", "Write docs", priority="1")
        self.make(self.a, "t-0004", "Taken", status="in_progress", assignee="bob")
        out = self.run_t(self.b, "next").splitlines()
        self.assertEqual(out[0], "yours  t-0004  in_progress  p3  Taken @bob")
        self.assertTrue(out[1].startswith("t-0003"))
        self.assertTrue(out[2].startswith("t-0001"))
        self.assertNotIn("t-0002", "\n".join(out))
        self.assertIn("(blocked by t-0001)", self.run_t(self.b, "ls"))

    def test_ls_filters_and_history(self):
        self.start()
        self.make(self.a, "t-0001", "Open one", tags="[ui]")
        self.make(
            self.a,
            "t-0002",
            "Old one",
            place="closed/",
            resolution="wontfix",
            reason="not our problem",
        )
        self.assertIn("t-0001", self.run_t(self.a, "ls", "--tag", "ui"))
        self.assertNotIn("t-0002", self.run_t(self.a, "ls"))
        self.assertIn(
            "t-0002  closed:wontfix  Old one — not our problem",
            self.run_t(self.a, "ls", "--history"),
        )

    def test_show_lists_what_links_here(self):
        self.start()
        self.make(self.a, "t-0001", "Epic")
        self.make(self.a, "t-0002", "Child", parent="t-0001", blocked_by="[t-0003]")
        self.make(self.a, "t-0003", "Blocker")
        out = self.run_t(self.a, "show", "t-0001")
        self.assertIn("# file: .tickets/t-0001.md", out)
        self.assertIn("Children:\n  t-0002", out)
        self.assertIn("Blocks:\n  t-0002", self.run_t(self.a, "show", "t-0003"))

    def test_output_is_capped(self):
        self.start()
        for i in range(25):
            self.write(self.a, f"t-{i:04}.md", f"---\nid: t-{i:04}\n---\n# Ticket {i}\n")
        self.run_t(self.a, "save", "-m", "bulk")
        out = self.run_t(self.a, "ls").splitlines()
        self.assertEqual(len(out), 21)
        self.assertEqual(out[-1], "+5 more")


class ClaimTest(Agents):
    def test_claim_race_has_one_winner(self):
        self.start()
        self.make(self.a, "t-0001", "Fix login redirect")
        self.run_t(self.b, "sync")
        self.run_t(self.a, "claim", "t-0001")
        # Bob claims by hand from the stale state, as a racing agent would.
        path = self.b / ".tickets/t-0001.md"
        path.write_text(
            path.read_text().replace("status: open", "status: in_progress\nassignee: bob")
        )
        out = self.run_t(self.b, "save", "-m", "claim", code=3)
        self.assertIn("assignee: bob", out)
        self.assertIn("@alice", self.run_t(self.b, "ls"))
        self.assertIn("in_progress by alice", self.run_t(self.b, "claim", "t-0001", code=1))

    def test_claim_refuses_blocked_tickets(self):
        self.start()
        self.make(self.a, "t-0001", "First")
        self.make(self.a, "t-0002", "Second", blocked_by="[t-0001]")
        self.assertIn("blocked by t-0001", self.run_t(self.a, "claim", "t-0002", code=1))
        self.run_t(self.a, "claim", "t-0002", "--force")

    def test_set_review_and_release(self):
        self.start()
        self.make(self.a, "t-0001", "Ship billing page")
        self.run_t(self.a, "claim", "t-0001")
        self.run_t(self.a, "set", "t-0001", "status=in_review", "pr=https://example.com/pr/1")
        self.assertNotIn("t-0001", self.run_t(self.b, "next"))
        self.assertIn("yours", self.run_t(self.a, "next"))
        self.run_t(self.a, "set", "t-0001", "status=bogus", code=1)
        self.run_t(self.a, "set", "t-0001", "status=open")
        self.assertNotIn("assignee", (self.a / ".tickets/t-0001.md").read_text())


class CloseTest(Agents):
    def test_close_rules_and_reopen(self):
        self.start()
        self.make(self.a, "t-0001", "Cache user lookups")
        self.make(self.a, "t-0002", "Memoise user lookups")
        self.run_t(self.a, "close", "t-0002", "wontfix", code=1)
        self.run_t(self.a, "close", "t-0002", "duplicate", "--reason", "same work", code=1)
        self.run_t(
            self.a, "close", "t-0002", "duplicate", "--reason", "same work", "--by", "t-0001"
        )
        self.assertTrue((self.a / ".tickets/closed/t-0002.md").exists())
        self.assertIn(
            "closed:duplicate  Memoise user lookups — same work (by t-0001)",
            self.run_t(self.b, "ls", "--history"),
        )
        self.run_t(self.a, "reopen", "t-0002", "--reason", "different cache layer")
        text = (self.a / ".tickets/t-0002.md").read_text()
        self.assertIn("status: open", text)
        self.assertNotIn("resolution", text)
        self.assertIn("Reopened", text)

    def test_closing_a_blocker_frees_what_it_blocks(self):
        self.start()
        self.make(self.a, "t-0001", "First")
        self.make(self.a, "t-0002", "Second", blocked_by="[t-0001]")
        self.assertNotIn("t-0002", self.run_t(self.a, "next"))
        self.run_t(self.a, "close", "t-0001")
        self.assertIn("t-0002", self.run_t(self.a, "next"))

    def test_archive_moves_old_closed_tickets(self):
        self.start()
        self.make(
            self.a, "t-0001", "Old thing", place="closed/", resolution="done", closed="2020-01-01"
        )
        self.make(self.a, "t-0002", "Recent thing")
        self.run_t(self.a, "close", "t-0002")
        self.assertIn("archived 1", self.run_t(self.a, "archive"))
        self.assertTrue((self.a / ".tickets/archive/t-0001.md").exists())
        self.assertTrue((self.a / ".tickets/closed/t-0002.md").exists())


class NewTest(Agents):
    def test_new_tickets_reach_other_agents(self):
        self.start()
        out = self.run_t(self.a, "new", "Export reports as CSV", "-p", "1", "--ac", "works")
        tid = out.split()[0]
        self.assertIn(f"{tid}  open  p1  Export reports as CSV", self.run_t(self.b, "next"))
        self.assertIn("- [ ] works", (self.a / ".tickets" / f"{tid}.md").read_text())

    def test_new_checks_history_and_decisions(self):
        self.start()
        self.make(
            self.a,
            "t-0001",
            "Dark mode for settings page",
            place="closed/",
            resolution="wontfix",
            reason="brand rules forbid dark themes",
        )
        out = self.run_t(self.a, "new", "Add dark mode to settings", code=2)
        self.assertIn("t-0001", out)
        self.assertIn("brand rules forbid dark themes", out)
        out = self.run_t(self.a, "new", "Rate limiting in the runner", code=2)
        self.assertIn("docs/adr/0001-no-rate-limits-in-runner.md", out)
        self.run_t(self.a, "new", "Add dark mode to settings", "--force", "--relates-to", "t-0001")
        # Unrelated work is not blocked.
        self.run_t(self.a, "new", "Export invoices as PDF")

    def test_search_hides_closed_without_history(self):
        self.start()
        self.make(self.a, "t-0001", "Invoice export", place="closed/", resolution="done")
        self.make(self.a, "t-0002", "Invoice emails")
        out = self.run_t(self.a, "search", "invoice")
        self.assertIn("t-0002", out)
        self.assertNotIn("t-0001", out)
        self.assertIn("t-0001", self.run_t(self.a, "search", "invoice", "--history"))


if __name__ == "__main__":
    unittest.main()
