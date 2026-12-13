"""Tests for skills/kitted-tickets/scripts/tickets.py.

Git tests build a bare remote and two clones (two agents, alice and bob)
in a temp dir. Run: uv run --python 3.15 --with pytest pytest tests
"""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/kitted-tickets/scripts/tickets.py"


def sh(*args: str, cwd: Path) -> str:
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout


class Agents:
    """A bare remote with code on main, and two clones: alice and bob."""

    def __init__(self, base: Path) -> None:
        self.base = base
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

    def ident(self, repo: Path, name: str) -> None:
        sh("git", "config", "user.name", name, cwd=repo)
        sh("git", "config", "user.email", f"{name}@example.com", cwd=repo)

    def clone(self, name: str) -> Path:
        path = self.base / name
        sh("git", "clone", "--quiet", str(self.remote), str(path), cwd=self.base)
        self.ident(path, name)
        return path

    def run(self, repo: Path, *args: str, code: int = 0) -> str:
        """Run the tickets script in repo and check its exit code."""
        env = {k: v for k, v in os.environ.items() if k != "TICKETS_AGENT"}
        p = subprocess.run(
            [sys.executable, str(SCRIPT), *args],
            cwd=repo,
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        assert p.returncode == code, p.stdout + p.stderr
        return p.stdout + p.stderr

    def start(self) -> None:
        self.run(self.a, "init")
        self.run(self.b, "init")

    def write(self, repo: Path, name: str, text: str) -> Path:
        """Write a file in repo's tickets checkout without saving it."""
        path = repo / ".tickets" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def make(self, repo: Path, tid: str, title: str, place: str = "", **fields: str) -> str:
        """Write a ticket file by hand and save it, without `tickets new`."""
        meta = {"id": tid, "status": "open", "priority": "3", "created": "2026-12-01"}
        meta.update(fields)
        front = "".join(f"{k}: {v}\n" for k, v in meta.items())
        self.write(repo, f"{place}{tid}.md", f"---\n{front}---\n# {title}\n")
        self.run(repo, "save", "-m", f"add {tid}")
        return tid

    def pre_push_race(self, repo: Path, other_command: str) -> None:
        """On repo's next push, first run other_command in alice's clone."""
        flag = self.base / "raced"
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

    def tickets_cmd(self, *args: str) -> str:
        """A shell command line that runs the tickets script."""
        return f'"{sys.executable}" "{SCRIPT}" ' + " ".join(args)


@pytest.fixture
def agents(tmp_path: Path) -> Agents:
    return Agents(tmp_path)


@pytest.fixture
def tickets() -> ModuleType:
    """The tickets script imported as a module, for testing its functions."""
    spec = importlib.util.spec_from_file_location("tickets", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# --- test setup --------------------------------------------------------------


def test_agents_start_from_the_same_main(agents: Agents):
    for repo in (agents.a, agents.b):
        assert (repo / "app.py").exists()
        assert sh("git", "branch", "--show-current", cwd=repo).strip() == "main"


# --- sync --------------------------------------------------------------------


def test_init_leaves_code_checkout_alone(agents: Agents):
    agents.run(agents.a, "init")
    assert sh("git", "status", "--porcelain", cwd=agents.a) == ""
    assert sh("git", "branch", "--show-current", cwd=agents.a).strip() == "main"
    assert (agents.a / ".tickets/README.md").exists()
    # A second clone picks up the existing branch instead of creating one.
    assert "checkout at .tickets/" in agents.run(agents.b, "init")


def test_saved_edits_reach_other_agents(agents: Agents):
    agents.start()
    agents.write(agents.a, "t-0001.md", "hello\n")
    agents.run(agents.a, "save", "-m", "add")
    agents.run(agents.b, "sync")
    assert (agents.b / ".tickets/t-0001.md").read_text() == "hello\n"
    assert sh("git", "status", "--porcelain", cwd=agents.a) == ""


def test_edits_to_different_files_merge(agents: Agents):
    agents.start()
    agents.write(agents.a, "t-0001.md", "from alice\n")
    agents.write(agents.b, "t-0002.md", "from bob\n")
    agents.run(agents.a, "save", "-m", "alice")
    agents.run(agents.b, "save", "-m", "bob")  # behind: rebased, then pushed
    agents.run(agents.a, "sync")
    assert (agents.a / ".tickets/t-0002.md").exists()
    assert (agents.b / ".tickets/t-0001.md").exists()


def test_same_file_edit_is_refused(agents: Agents):
    agents.start()
    agents.write(agents.a, "t-0001.md", "first\n")
    agents.run(agents.a, "save", "-m", "add")
    agents.run(agents.b, "sync")
    agents.write(agents.a, "t-0001.md", "alice\n")
    agents.run(agents.a, "save", "-m", "alice")
    agents.write(agents.b, "t-0001.md", "bob\n")
    out = agents.run(agents.b, "save", "-m", "bob", code=3)
    assert "Not saved" in out
    assert "+bob" in out  # the lost change is shown
    assert (agents.b / ".tickets/t-0001.md").read_text() == "alice\n"


def test_push_race_is_retried_or_refused(agents: Agents):
    agents.start()
    agents.write(agents.a, "shared.md", "first\n")
    agents.run(agents.a, "save", "-m", "add")
    agents.run(agents.b, "sync")
    # Alice pushes another file in the gap between Bob's fetch and push.
    agents.pre_push_race(
        agents.b, "echo alice > .tickets/a.md && " + agents.tickets_cmd("save", "-m", "a")
    )
    agents.write(agents.b, "b.md", "bob\n")
    agents.run(agents.b, "save", "-m", "b")
    assert (agents.b / ".tickets/a.md").exists()
    # Same file: Bob loses and nothing of his is pushed.
    agents.pre_push_race(
        agents.b, "echo alice > .tickets/shared.md && " + agents.tickets_cmd("save", "-m", "s")
    )
    agents.write(agents.b, "shared.md", "bob\n")
    agents.run(agents.b, "save", "-m", "s", code=3)
    agents.run(agents.a, "sync")
    assert (agents.a / ".tickets/shared.md").read_text() == "alice\n"


def test_sync_works_offline_but_save_does_not(agents: Agents):
    agents.start()
    agents.remote.rename(agents.remote.with_suffix(".gone"))
    assert "cannot reach the remote" in agents.run(agents.a, "sync")
    agents.write(agents.a, "t-0001.md", "x\n")
    assert "cannot fetch" in agents.run(agents.a, "save", "-m", "x", code=1)


# --- file format -------------------------------------------------------------


def test_parse_inline_and_block_lists(tickets: ModuleType):
    meta, body = tickets.parse(
        "---\nid: t-1\ntags: [a, 'b']\nblocked_by:\n  - t-2\n  - t-3\n"
        'reason: "x: y"\n---\n# Title\n'
    )
    assert meta["tags"] == ["a", "b"]
    assert meta["blocked_by"] == ["t-2", "t-3"]
    assert meta["reason"] == "x: y"
    assert body == "# Title\n"


def test_set_fields_changes_adds_and_removes(tickets: ModuleType):
    text = "---\nid: t-1\nstatus: open\nblocked_by:\n  - t-2\n---\n# T\n"
    out = tickets.set_fields(text, {"status": "closed", "blocked_by": None, "reason": "a: b"})
    meta, body = tickets.parse(out)
    assert meta == {"id": "t-1", "status": "closed", "reason": "a: b"}
    assert body == "# T\n"
    assert "t-2" not in out


def test_folder_decides_place_and_status(tickets: ModuleType, tmp_path: Path):
    (tmp_path / "closed").mkdir()
    (tmp_path / "t-0001.md").write_text("---\nid: t-0001\nstatus: in_progress\n---\n# Open\n")
    (tmp_path / "closed/t-0002.md").write_text("---\nid: t-0002\nstatus: open\n---\n# Done\n")
    (tmp_path / "README.md").write_text("# not a ticket\n")
    loaded = {t.id: t for t in tickets.load(tmp_path)}
    assert sorted(loaded) == ["t-0001", "t-0002"]
    assert loaded["t-0001"].status == "in_progress"
    assert loaded["t-0002"].status == "closed"
    assert tickets.find(tmp_path, "t-0002").title == "Done"


# --- reading -----------------------------------------------------------------


def test_next_offers_ready_tickets_by_priority(agents: Agents):
    agents.start()
    agents.make(agents.a, "t-0001", "Create schema", priority="2")
    agents.make(agents.a, "t-0002", "Backfill data", priority="1", blocked_by="[t-0001]")
    agents.make(agents.a, "t-0003", "Write docs", priority="1")
    agents.make(agents.a, "t-0004", "Taken", status="in_progress", assignee="bob")
    out = agents.run(agents.b, "next").splitlines()
    assert out[0] == "yours  t-0004  in_progress  p3  Taken @bob"
    assert out[1].startswith("t-0003")
    assert out[2].startswith("t-0001")
    assert "t-0002" not in "\n".join(out)
    assert "(blocked by t-0001)" in agents.run(agents.b, "ls")


def test_ls_filters_and_history(agents: Agents):
    agents.start()
    agents.make(agents.a, "t-0001", "Open one", tags="[ui]")
    agents.make(
        agents.a,
        "t-0002",
        "Old one",
        place="closed/",
        resolution="wontfix",
        reason="not our problem",
    )
    assert "t-0001" in agents.run(agents.a, "ls", "--tag", "ui")
    assert "t-0002" not in agents.run(agents.a, "ls")
    assert "t-0002  closed:wontfix  Old one — not our problem" in agents.run(
        agents.a, "ls", "--history"
    )


def test_show_lists_what_links_here(agents: Agents):
    agents.start()
    agents.make(agents.a, "t-0001", "Epic")
    agents.make(agents.a, "t-0002", "Child", parent="t-0001", blocked_by="[t-0003]")
    agents.make(agents.a, "t-0003", "Blocker")
    out = agents.run(agents.a, "show", "t-0001")
    assert "# file: .tickets/t-0001.md" in out
    assert "Children:\n  t-0002" in out
    assert "Blocks:\n  t-0002" in agents.run(agents.a, "show", "t-0003")


def test_output_is_capped(agents: Agents):
    agents.start()
    for i in range(25):
        agents.write(agents.a, f"t-{i:04}.md", f"---\nid: t-{i:04}\n---\n# Ticket {i}\n")
    agents.run(agents.a, "save", "-m", "bulk")
    out = agents.run(agents.a, "ls").splitlines()
    assert len(out) == 21
    assert out[-1] == "+5 more"


# --- claiming ----------------------------------------------------------------


def test_claim_race_has_one_winner(agents: Agents):
    agents.start()
    agents.make(agents.a, "t-0001", "Fix login redirect")
    agents.run(agents.b, "sync")
    agents.run(agents.a, "claim", "t-0001")
    # Bob claims by hand from the stale state, as a racing agent would.
    path = agents.b / ".tickets/t-0001.md"
    path.write_text(path.read_text().replace("status: open", "status: in_progress\nassignee: bob"))
    out = agents.run(agents.b, "save", "-m", "claim", code=3)
    assert "assignee: bob" in out
    assert "@alice" in agents.run(agents.b, "ls")
    assert "in_progress by alice" in agents.run(agents.b, "claim", "t-0001", code=1)


def test_claim_refuses_blocked_tickets(agents: Agents):
    agents.start()
    agents.make(agents.a, "t-0001", "First")
    agents.make(agents.a, "t-0002", "Second", blocked_by="[t-0001]")
    assert "blocked by t-0001" in agents.run(agents.a, "claim", "t-0002", code=1)
    agents.run(agents.a, "claim", "t-0002", "--force")


def test_set_review_and_release(agents: Agents):
    agents.start()
    agents.make(agents.a, "t-0001", "Ship billing page")
    agents.run(agents.a, "claim", "t-0001")
    agents.run(agents.a, "set", "t-0001", "status=in_review", "pr=https://example.com/pr/1")
    assert "t-0001" not in agents.run(agents.b, "next")
    assert "yours" in agents.run(agents.a, "next")
    agents.run(agents.a, "set", "t-0001", "status=bogus", code=1)
    agents.run(agents.a, "set", "t-0001", "status=open")
    assert "assignee" not in (agents.a / ".tickets/t-0001.md").read_text()


# --- closing -----------------------------------------------------------------


def test_close_rules_and_reopen(agents: Agents):
    agents.start()
    agents.make(agents.a, "t-0001", "Cache user lookups")
    agents.make(agents.a, "t-0002", "Memoise user lookups")
    agents.run(agents.a, "close", "t-0002", "wontfix", code=1)
    agents.run(agents.a, "close", "t-0002", "duplicate", "--reason", "same work", code=1)
    agents.run(agents.a, "close", "t-0002", "duplicate", "--reason", "same work", "--by", "t-0001")
    assert (agents.a / ".tickets/closed/t-0002.md").exists()
    assert "closed:duplicate  Memoise user lookups — same work (by t-0001)" in agents.run(
        agents.b, "ls", "--history"
    )
    agents.run(agents.a, "reopen", "t-0002", "--reason", "different cache layer")
    text = (agents.a / ".tickets/t-0002.md").read_text()
    assert "status: open" in text
    assert "resolution" not in text
    assert "Reopened" in text


def test_closing_a_blocker_frees_what_it_blocks(agents: Agents):
    agents.start()
    agents.make(agents.a, "t-0001", "First")
    agents.make(agents.a, "t-0002", "Second", blocked_by="[t-0001]")
    assert "t-0002" not in agents.run(agents.a, "next")
    agents.run(agents.a, "close", "t-0001")
    assert "t-0002" in agents.run(agents.a, "next")


def test_archive_moves_old_closed_tickets(agents: Agents):
    agents.start()
    agents.make(
        agents.a, "t-0001", "Old thing", place="closed/", resolution="done", closed="2020-01-01"
    )
    agents.make(agents.a, "t-0002", "Recent thing")
    agents.run(agents.a, "close", "t-0002")
    assert "archived 1" in agents.run(agents.a, "archive")
    assert (agents.a / ".tickets/archive/t-0001.md").exists()
    assert (agents.a / ".tickets/closed/t-0002.md").exists()


# --- creating ----------------------------------------------------------------


def test_new_tickets_reach_other_agents(agents: Agents):
    agents.start()
    out = agents.run(agents.a, "new", "Export reports as CSV", "-p", "1", "--ac", "works")
    tid = out.split()[0]
    assert f"{tid}  open  p1  Export reports as CSV" in agents.run(agents.b, "next")
    assert "- [ ] works" in (agents.a / ".tickets" / f"{tid}.md").read_text()


def test_new_checks_history_and_decisions(agents: Agents):
    agents.start()
    agents.make(
        agents.a,
        "t-0001",
        "Dark mode for settings page",
        place="closed/",
        resolution="wontfix",
        reason="brand rules forbid dark themes",
    )
    out = agents.run(agents.a, "new", "Add dark mode to settings", code=2)
    assert "t-0001" in out
    assert "brand rules forbid dark themes" in out
    out = agents.run(agents.a, "new", "Rate limiting in the runner", code=2)
    assert "docs/adr/0001-no-rate-limits-in-runner.md" in out
    agents.run(agents.a, "new", "Add dark mode to settings", "--force", "--relates-to", "t-0001")
    # Unrelated work is not blocked.
    agents.run(agents.a, "new", "Export invoices as PDF")


def test_search_hides_closed_without_history(agents: Agents):
    agents.start()
    agents.make(agents.a, "t-0001", "Invoice export", place="closed/", resolution="done")
    agents.make(agents.a, "t-0002", "Invoice emails")
    out = agents.run(agents.a, "search", "invoice")
    assert "t-0002" in out
    assert "t-0001" not in out
    assert "t-0001" in agents.run(agents.a, "search", "invoice", "--history")
