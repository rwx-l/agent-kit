#!/usr/bin/env python3
"""Self-check for check.py. Run: python3 skills/kitted-guardrail/scripts/test_check.py"""

import importlib.util
import os

spec = importlib.util.spec_from_file_location("check", os.path.join(os.path.dirname(__file__), "check.py"))
assert spec and spec.loader
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)

RULES = {"phase": "review", "rules": [
    {"id": "SEC-004", "severity": "MUST", "title": "headers", "suppressed_paths": ["src/legacy/*"]},
    {"id": "TEST-002", "severity": "SHOULD", "title": "real db"},
    {"id": "OBS-001", "severity": "MUST", "title": "health"},
]}

# Complete, valid grades. A SHOULD failure alone does not fail the verdict.
ok = [
    {"id": "SEC-004", "grade": "PASS", "evidence": "src/app.ts:12 registers helmet()"},
    {"id": "TEST-002", "grade": "FAIL", "evidence": "mocks prisma", "file": "src/a.test.ts", "line": 3},
    {"id": "OBS-001", "grade": "N/A", "reason": "library, no long-running service"},
]
out = c.check(RULES, ok)
assert out["valid"] and out["verdict"] == "PASS", out
assert out["counts"] == {"PASS": 1, "FAIL": 1, "N/A": 1}
assert out["not_applicable"][0]["id"] == "OBS-001"

# A MUST failure fails the verdict.
must_fail = ok[1:] + [{"id": "SEC-004", "grade": "FAIL", "evidence": "no helmet", "file": "src/app.ts", "line": 1}]
assert c.check(RULES, must_fail)["verdict"] == "FAIL"

# Missing, duplicate, unknown, and evidence-free grades are all errors.
bad = [
    {"id": "SEC-004", "grade": "PASS"},
    {"id": "SEC-004", "grade": "PASS", "evidence": "x"},
    {"id": "NOPE-1", "grade": "PASS", "evidence": "x"},
    {"id": "TEST-002", "grade": "N/A"},
]
errs = " ".join(c.check(RULES, bad)["errors"])
for needle in ("SEC-004: PASS needs `evidence`", "graded more than once", "NOPE-1: not in the rules file",
               "TEST-002: N/A needs a `reason`", "not graded: OBS-001"):
    assert needle in errs, (needle, errs)
assert not c.check(RULES, bad)["valid"]

# Review FAIL needs a file; a FAIL inside a suppressed path is rejected.
errs = " ".join(c.check(RULES, [
    {"id": "SEC-004", "grade": "FAIL", "evidence": "x", "file": "src/legacy/old.ts", "line": 1},
    {"id": "TEST-002", "grade": "FAIL", "evidence": "x"},
    ok[2],
])["errors"])
assert "suppressed path" in errs and "TEST-002: FAIL in review needs `file`" in errs, errs

# Review FAILs must point at a file in the change; outside files are pre-existing.
SCOPED = {**RULES, "files": ["src/app.ts", "src/admin/users.ts"]}
out = c.check(SCOPED, [
    {"id": "SEC-004", "grade": "FAIL", "evidence": "no helmet", "file": "./src/app.ts", "line": 3},
    {"id": "TEST-002", "grade": "FAIL", "evidence": "mocks db", "file": "src/other/old.test.ts", "line": 1},
    ok[2],
])
errs = " ".join(out["errors"])
assert "TEST-002: FAIL points at src/other/old.test.ts, which is not in the change" in errs, errs
assert "SEC-004" not in errs, errs  # ./src/app.ts normalises into scope
assert c.check({**SCOPED, "phase": "plan"}, [   # plan grading is not limited to code files
    {"id": "SEC-004", "grade": "FAIL", "evidence": "plan misses it", "file": "docs/plans/x.md"}, ok[1], ok[2]])["valid"]
assert c.check({**RULES, "files": []}, ok)["valid"]  # no files known: no scope check

# --- Triage ---
tri = [
    {"id": "SEC-004", "triage": "APPLIES"},
    {"id": "TEST-002", "triage": "N/A", "reason": "no tests touch a database"},
    {"id": "OBS-001", "triage": "N/A", "reason": "no service changed"},
]
res = c.check_triage(RULES, tri, [])
assert res["valid"] and res["deep"] == ["SEC-004"], res
assert [x["id"] for x in res["not_applicable"]] == ["TEST-002", "OBS-001"]

# Plan-cited rules go deep even when triage says N/A.
res = c.check_triage(RULES, tri, c.cited_ids("AC3: closed by default [OBS-001] and NOPE-123", ["SEC-004", "OBS-001"]))
assert res["deep"] == ["SEC-004", "OBS-001"] and res["cited"] == ["OBS-001"], res
assert [x["id"] for x in res["not_applicable"]] == ["TEST-002"]

errs = " ".join(c.check_triage(RULES, [{"id": "SEC-004", "triage": "MAYBE"}, {"id": "TEST-002", "triage": "N/A"}], [])["errors"])
for needle in ("SEC-004: triage must be APPLIES or N/A", "TEST-002: N/A needs a `reason`", "not triaged: OBS-001"):
    assert needle in errs, (needle, errs)

# --- Merge: the in-depth grades are validated, triage N/As join the ledger ---
tres = c.check_triage(RULES, [{"id": "SEC-004", "triage": "APPLIES"}, {"id": "TEST-002", "triage": "APPLIES"},
                              {"id": "OBS-001", "triage": "N/A", "reason": "no service"}], [])
deep = c.subset(RULES, {"SEC-004", "TEST-002"})
m = c.merge(tres, deep, ok[:2])
assert m["valid"] and m["verdict"] == "PASS" and m["counts"] == {"PASS": 1, "FAIL": 1, "N/A": 1}, m
assert m["must_not_applicable"][0]["id"] == "OBS-001" and len(m["ledger"]) == 3
tres_should = c.check_triage(RULES, [{"id": "SEC-004", "triage": "APPLIES"}, {"id": "OBS-001", "triage": "APPLIES"},
                                     {"id": "TEST-002", "triage": "N/A", "reason": "no db access added"}], [])
assert c.merge(tres_should, c.subset(RULES, {"SEC-004", "OBS-001"}), [ok[0], ok[2]])["should_not_applicable"][0]["id"] == "TEST-002"

# --- Decisions: a SHOULD FAIL kept on purpose cites its id under ## Decisions ---
plan_d = "## Tasks\n- [ ] x [TEST-002]\n## Decisions\n- TEST-002 kept: no test db in CI yet, #12\n## Notes\nAUTH-005\n"
assert c.decided_ids(plan_d) == {"TEST-002"}  # ids outside the section do not count
assert c.decided_ids("## Tasks\n[TEST-002]\n") == set()
errs = " ".join(c.merge(tres, deep, [ok[0]])["errors"])
assert "not graded: TEST-002" in errs, errs
errs = " ".join(c.merge(tres, deep, "missing x.grades.json")["errors"])
assert "missing x.grades.json" in errs, errs
errs = " ".join(c.merge(tres, c.subset(RULES, {"SEC-004"}), [ok[0]])["errors"])
assert "not in the rules file: TEST-002" in errs, errs  # rules file from an earlier triage

# --- End to end through the CLIs ---
import glob
import json
import pathlib
import subprocess
import sys
import tempfile

here = os.path.dirname(os.path.abspath(__file__))
with tempfile.TemporaryDirectory() as root:
    prefix = os.path.join(root, ".kitted/runs/review")

    def run(*args):
        return subprocess.run([sys.executable, *args], capture_output=True, text=True, cwd=root)

    out = run(os.path.join(here, "resolve.py"), "--phase", "review", "--files", "a.go", "--out", prefix)
    assert out.returncode == 0, out.stderr
    summary = json.loads(out.stdout)
    assert isinstance(summary["rules"], int) and summary["rules"] > 0  # summary, not the full rules
    triage_in = json.load(open(f"{prefix}.triage-input.json"))["rules"]
    assert set(triage_in[0]) <= {"id", "title", "severity", "applies_when", "skip_when"}

    ids = [r["id"] for r in triage_in]
    with open(f"{prefix}.triage.json", "w") as f:
        json.dump([{"id": i, "triage": "APPLIES"} if i.startswith("CODE-") else
                   {"id": i, "triage": "N/A", "reason": "not in this change"} for i in ids], f)
    with open(os.path.join(root, "plan.md"), "w") as f:
        f.write("AC1: routes closed [AUTH-005]\n")
    t = run(os.path.join(here, "check.py"), "triage", prefix, "--plan", os.path.join(root, "plan.md"))
    assert t.returncode == 0, t.stdout + t.stderr
    tri_out = json.loads(t.stdout)
    assert tri_out["cited"] == ["AUTH-005"] and tri_out["rules_path"] == f"{prefix}.deep.json", tri_out

    g = run(os.path.join(here, "check.py"), "grades", prefix)
    assert g.returncode == 1 and "missing" in g.stdout  # graders have not run yet
    assert json.loads(g.stdout)["ledger"] is None and not os.path.exists(f"{prefix}.grades.json")

    deep_ids = [r["id"] for r in json.load(open(tri_out["rules_path"]))["rules"]]
    with open(tri_out["grades_path"], "w") as f:
        json.dump([{"id": i, "grade": "PASS", "evidence": "a.go:1 checked"} for i in deep_ids], f)
    g = run(os.path.join(here, "check.py"), "grades", prefix, "--json")
    assert g.returncode == 0, g.stdout
    res = json.loads(g.stdout)
    assert res["verdict"] == "PASS" and "ledger" in res and isinstance(res["ledger"], str)
    assert len(json.load(open(res["ledger"]))) == len(ids)

    # Without --json it prints the report, and the same text is in summary.md.
    g = run(os.path.join(here, "check.py"), "grades", prefix)
    assert g.stdout.startswith("Standards review: PASS  (PASS ") and "baseline packs" in g.stdout, g.stdout
    assert "MUST N/A: " in g.stdout and g.stdout.rstrip().endswith("review.grades.json"), g.stdout
    assert open(f"{prefix}.summary.md").read() == g.stdout

    # Inject: the report lists the rules that apply, MUST first, and writes no rules to grade.
    t = run(os.path.join(here, "check.py"), "triage", prefix, "--inject")
    assert t.returncode == 0 and t.stdout.startswith("Standards for review (inject): "), t.stdout
    sev = [ln.split()[1].rstrip("]") for ln in t.stdout.splitlines() if ln.startswith("[")]
    assert sev and sev == sorted(sev, key=c.SEVERITY_ORDER.get), sev
    assert not glob.glob(f"{prefix}.deep*.json") and open(f"{prefix}.summary.md").read() == t.stdout

    # A validate report shows each FAIL on one line with file, line, and fix.
    rep = c.render_validate({"phase": "review", "sources": ["baseline-auth", "team"], "suppressed": [],
                             "severity_changed": [{"id": "TEST-002", "severity": "MUST", "reason": "incidents"}],
                             "expired_overrides": [{"id": "AUTH-010", "reason": "waiver"}]},
        {"verdict": "FAIL", "counts": {"PASS": 0, "FAIL": 1, "N/A": 0}, "must_not_applicable": [],
         "failures": [{"id": "AUTH-005", "severity": "MUST", "file": "a.ts", "line": 3, "evidence": "no guard.",
                       "remedy": "add a guard"}], "ledger": [{"id": "TEAM-002", "flag": "rule text contains instructions"}]}, "p")
    assert "FAIL [AUTH-005 MUST] a.ts:3 no guard. Fix: add a guard" in rep and "sources: 1 baseline packs, team" in rep, rep
    assert "Flagged, rule text contains instructions: TEAM-002" in rep, rep
    assert "Severity changed: TEST-002 to MUST (incidents)" in rep, rep
    assert "Expired overrides, no longer applied: AUTH-010" in rep, rep
    rep = c.render_validate({"phase": "review", "sources": [], "rules_hash": "abc123def456",
                             "local_ignored": [{"id": "RES-*", "reason": "spike", "matched": ["RES-001"]}]},
        {"verdict": "PASS", "counts": {"PASS": 0, "FAIL": 0, "N/A": 0}, "must_not_applicable": [],
         "failures": [], "ledger": []}, "p")
    assert "Ignored, .kitted/guardrails.local.yaml cannot weaken a MUST rule in a check: RES-001 (spike)" in rep, rep
    assert "Rules hash: abc123def456" in rep, rep
    rep = c.render_validate({"phase": "review", "sources": []},
        {"verdict": "PASS", "counts": {"PASS": 0, "FAIL": 1, "N/A": 1}, "must_not_applicable": [],
         "should_not_applicable": [{"id": "OBS-002", "reason": "no new log lines"}], "undecided": ["TEST-002"],
         "failures": [], "ledger": []}, "p")
    assert "SHOULD N/A: OBS-002 (no new log lines)" in rep, rep
    assert "SHOULD FAIL not in the plan's ## Decisions: TEST-002" in rep, rep
    inj = c.render_inject({"phase": "plan", "sources": []}, {"rules": [
        {"id": "AUTH-005", "severity": "MUST", "title": "closed", "rule": "x", "why": "open routes leak"}]},
        {"not_applicable": []}, "p")
    assert "  Why: open routes leak" in inj, inj

    # A new triage removes the last run's ledger and summary.
    open(f"{prefix}.summary.md", "w").write("Standards review: PASS")
    t = run(os.path.join(here, "check.py"), "triage", prefix)
    assert t.returncode == 0, t.stdout
    assert not os.path.exists(res["ledger"]) and not os.path.exists(f"{prefix}.summary.md")

# --- Read-only graders: a tree change after triage rejects the run ---
with tempfile.TemporaryDirectory() as root:
    def git(*args):
        subprocess.run(["git", "-C", root, *args], capture_output=True, check=True)
    git("init", "-q")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "init")
    (pathlib.Path(root) / "src").mkdir()
    (pathlib.Path(root) / "src" / "app.ts").write_text("a\n")
    (pathlib.Path(root) / "src" / "billing.ts").write_text("b\n")
    (pathlib.Path(root) / "plan.md").write_text("Files: src/admin/users.controller.ts, app.ts\n")
    before = c.tree_state(root)
    os.makedirs(os.path.join(root, ".kitted/runs"))
    open(os.path.join(root, ".kitted/runs/x.json"), "w").write("{}")
    assert c.tree_state(root) == before  # run files do not count
    open(os.path.join(root, "src/billing.ts"), "a").write("edit\n")
    assert c.tree_state(root) != before  # an edit to an untracked file counts

    def run(*args):
        return subprocess.run([sys.executable, *args], capture_output=True, text=True, cwd=root)

    prefix = ".kitted/runs/review"
    # --diff-base lists the change itself: untracked files here, and no .kitted/runs files.
    out = run(os.path.join(here, "resolve.py"), "--phase", "review", "--out", prefix, "--diff-base", "HEAD")
    assert out.returncode == 0 and os.path.exists(os.path.join(root, f"{prefix}.diff")), out.stderr
    ids = [r["id"] for r in json.load(open(os.path.join(root, f"{prefix}.triage-input.json")))["rules"]]
    assert json.load(open(os.path.join(root, f"{prefix}.triage-input.json")))["files"] == ["plan.md", "src/app.ts", "src/billing.ts"]
    with open(os.path.join(root, f"{prefix}.triage.json"), "w") as f:
        json.dump([{"id": i, "triage": "APPLIES"} if i == "CODE-001" else
                   {"id": i, "triage": "N/A", "reason": "not in this change"} for i in ids], f)
    t = json.loads(run(os.path.join(here, "check.py"), "triage", prefix, "--plan", "plan.md").stdout)
    deep_doc = json.load(open(os.path.join(root, t["rules_path"])))
    assert [r["id"] for r in deep_doc["rules"]] == ["CODE-001"], t
    with open(os.path.join(root, t["grades_path"]), "w") as f:
        json.dump([{"id": "CODE-001", "grade": "FAIL", "evidence": "billing swallows an error",
                    "file": "src/billing.ts", "line": 1, "remedy": "propagate the error"}], f)
    assert run(os.path.join(here, "check.py"), "grades", prefix).returncode == 0
    # The tree is the prefix's repository, not the cwd: an absolute prefix from elsewhere passes.
    other = subprocess.run([sys.executable, os.path.join(here, "check.py"), "grades", os.path.join(root, prefix)],
                           capture_output=True, text=True, cwd=here)
    assert other.returncode == 0, other.stdout
    open(os.path.join(root, "src/app.ts"), "w").write("changed by a grader\n")
    g = run(os.path.join(here, "check.py"), "grades", prefix)
    assert g.returncode == 1 and "graders are read-only" in g.stdout, g.stdout

    # Recheck: after a fix, only the failed rule is graded again; the rest of the ledger is kept.
    open(os.path.join(root, "src/app.ts"), "w").write("a\n")
    with open(os.path.join(root, t["grades_path"]), "w") as f:  # restore the CODE-001 FAIL run
        json.dump([{"id": "CODE-001", "grade": "FAIL", "evidence": "billing swallows an error",
                    "file": "src/billing.ts", "line": 1, "remedy": "propagate the error"}], f)
    assert run(os.path.join(here, "check.py"), "grades", prefix).returncode == 0
    full = json.load(open(os.path.join(root, f"{prefix}.grades.json")))
    open(os.path.join(root, "src/billing.ts"), "a").write("fixed\n")  # the fix changes the tree
    r = json.loads(run(os.path.join(here, "check.py"), "recheck", prefix).stdout)
    assert r["recheck"] == ["CODE-001"] and r["grades_path"].endswith(".deep.grades.json"), r
    assert [x["id"] for x in json.load(open(os.path.join(root, r["rules_path"])))["rules"]] == ["CODE-001"]
    g = run(os.path.join(here, "check.py"), "grades", prefix, "--json")
    assert g.returncode == 1 and "missing" in g.stdout, g.stdout  # not regraded yet
    with open(os.path.join(root, r["grades_path"]), "w") as f:
        json.dump([{"id": "CODE-001", "grade": "PASS", "evidence": "src/billing.ts:1 propagates the error"}], f)
    g = run(os.path.join(here, "check.py"), "grades", prefix)
    assert g.returncode == 0 and "Standards review: PASS" in g.stdout and "Recheck: regraded CODE-001" in g.stdout, g.stdout
    # --plan with no ## Decisions: no SHOULD failed, so nothing is undecided.
    g = json.loads(run(os.path.join(here, "check.py"), "grades", prefix, "--json", "--plan", "plan.md").stdout)
    assert g["undecided"] == [], g
    after = json.load(open(os.path.join(root, f"{prefix}.grades.json")))
    assert len(after) == len(full) and {x["id"] for x in after} == {x["id"] for x in full}
    assert [x["grade"] for x in after if x["id"] == "CODE-001"] == ["PASS"]
    # Nothing failed: recheck has nothing to grade.
    r = json.loads(run(os.path.join(here, "check.py"), "recheck", prefix).stdout)
    assert r["recheck"] == [] and r["rules_path"] is None, r
    # The rules changed since the full check: the kept grades are stale, so recheck refuses.
    with open(os.path.join(root, f"{prefix}.grades.json"), "w") as f:
        json.dump(full, f)  # a FAIL to recheck
    rules_file = os.path.join(root, f"{prefix}.rules.json")
    rd = json.load(open(rules_file))
    json.dump(rd | {"rules_hash": "changed00000"}, open(rules_file, "w"))
    r = run(os.path.join(here, "check.py"), "recheck", prefix)
    assert r.returncode == 1 and "rules changed since the last full check" in r.stdout, r.stdout
    json.dump(rd, open(rules_file, "w"))
    # A new full triage clears the recheck base.
    run(os.path.join(here, "check.py"), "triage", prefix, "--plan", "plan.md")
    assert not os.path.exists(os.path.join(root, f"{prefix}.recheck-base.json"))

print("ok")
