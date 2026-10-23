#!/usr/bin/env python3
"""Validate triage and grades for one kitted-guardrail run, and compute the verdict.

All files share a prefix, e.g. .kitted/runs/review, written by resolve.py --out.

Stage 1, after triage:
  python3 check.py triage <prefix> [--plan docs/plans/x.md] [--inject]
  Reads  <prefix>.rules.json, <prefix>.triage.json
  Writes <prefix>.constraints.json   rules that apply (inject mode uses this)
         <prefix>.deep.json          the rules to grade in depth (validate mode)
  <prefix>.triage.json is a JSON list, one entry per rule:
    {"id": "SEC-004", "triage": "APPLIES | N/A", "reason": "..."}   # reason required for N/A
  Rule ids cited in --plan (e.g. "[AUTH-005]") always go to in-depth grading.

Stage 2, after grading:
  python3 check.py grades <prefix> [--plan docs/plans/x.md]
  Reads  <prefix>.deep.json with <prefix>.deep.grades.json, and the triage result
  Writes <prefix>.grades.json        full ledger: grades plus triage N/As
  With --plan, the report lists each SHOULD FAIL that the plan's `## Decisions` does not cite.
  Grade entries: {"id", "grade": "PASS | FAIL | N/A", "evidence", "file", "line", "reason", "remedy"}

Recheck, after fixes for a validate run:
  python3 check.py recheck <prefix>
  Reads  <prefix>.grades.json (the last ledger) and <prefix>.rules.json
  Writes <prefix>.deep.json          only the rules that failed last time
         <prefix>.recheck-base.json  every other ledger entry, kept as is
  Then grade <prefix>.deep.json and run `check.py grades`, which merges the base back in.

Output: a short JSON summary on stdout. Exit 1 when input is missing or invalid;
fix the file that `errors` names and run again. A valid run with verdict
FAIL still exits 0.
"""

import argparse
import fnmatch
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

GRADES = ("PASS", "FAIL", "N/A")
TRIAGE = ("APPLIES", "N/A")
CITE = re.compile(r"\b[A-Z]+-\d{3}\b")


def check(rules_doc, grades):
    """Validate one set of grades against the rules it must cover."""
    phase = rules_doc["phase"]
    rules = {r["id"]: r for r in rules_doc["rules"]}
    # Review grades the change: a FAIL must point at a file in scope.
    scope = rules_doc.get("files")
    scope = {os.path.normpath(f) for f in scope} if isinstance(scope, list) and phase == "review" else set()
    errors, seen, failures, na = [], set(), [], []

    if not isinstance(grades, list):
        return {"valid": False, "errors": ["grades must be a JSON list"], "failures": [], "not_applicable": []}

    for g in grades:
        gid = g.get("id") if isinstance(g, dict) else None
        if gid not in rules:
            errors.append(f"{gid}: not in the rules file. Remove it.")
            continue
        if gid in seen:
            errors.append(f"{gid}: graded more than once. Keep one grade.")
            continue
        seen.add(gid)
        grade, rule = g.get("grade"), rules[gid]
        if grade not in GRADES:
            errors.append(f"{gid}: grade must be one of {', '.join(GRADES)}, got {grade!r}")
        elif grade == "N/A":
            if not g.get("reason"):
                errors.append(f"{gid}: N/A needs a `reason` naming why no applies_when situation matches.")
            na.append({"id": gid, "severity": rule["severity"], "reason": g.get("reason")})
        else:
            if not g.get("evidence"):
                errors.append(f"{gid}: {grade} needs `evidence` (file:line inspected or command and output).")
            if grade == "FAIL":
                if phase == "review" and not g.get("file"):
                    errors.append(f"{gid}: FAIL in review needs `file` and `line`.")
                if scope and g.get("file") and os.path.normpath(g["file"]) not in scope:
                    errors.append(f"{gid}: FAIL points at {g['file']}, which is not in the change "
                                  f"({', '.join(sorted(scope))}). Point at the changed line, or grade N/A "
                                  "with a reason starting `pre-existing:`.")
                if g.get("file") and any(fnmatch.fnmatch(g["file"], p) for p in rule.get("suppressed_paths", [])):
                    errors.append(f"{gid}: {g['file']} is in a suppressed path. Grade PASS or N/A for that file.")
                failures.append({"id": gid, "severity": rule["severity"], "title": rule["title"],
                                 **{k: g[k] for k in ("file", "line", "evidence", "remedy") if k in g}})

    missing = [rid for rid in rules if rid not in seen]
    if missing:
        errors.append(f"not graded: {', '.join(missing)}. Every rule needs PASS, FAIL, or N/A.")

    counts = {k: sum(1 for g in grades if isinstance(g, dict) and g.get("grade") == k) for k in GRADES}
    return {
        "valid": not errors,
        "errors": errors,
        "verdict": "FAIL" if any(f["severity"] == "MUST" for f in failures) else "PASS",
        "counts": counts,
        "failures": failures,
        "not_applicable": na,
    }


def cited_ids(plan_text, rule_ids):
    return sorted(set(CITE.findall(plan_text or "")) & set(rule_ids))


def decided_ids(plan_text):
    """Rule ids cited under the plan's `## Decisions`: a SHOULD FAIL kept on purpose, with a reason."""
    m = re.search(r"^## Decisions[ \t]*$(.*?)(?=^## |\Z)", plan_text or "", re.M | re.S)
    return set(CITE.findall(m.group(1))) if m else set()


def check_triage(rules_doc, triage, cited):
    """Every rule is marked APPLIES, or N/A with a reason. Cited rules always go deep."""
    rules = {r["id"]: r for r in rules_doc["rules"]}
    errors, seen, applies, na = [], set(), set(), []
    if not isinstance(triage, list):
        return {"valid": False, "errors": ["triage must be a JSON list"]}
    for t in triage:
        tid = t.get("id") if isinstance(t, dict) else None
        if tid not in rules:
            errors.append(f"{tid}: not in the rules file. Remove it.")
            continue
        if tid in seen:
            errors.append(f"{tid}: triaged more than once. Keep one entry.")
            continue
        seen.add(tid)
        mark = t.get("triage")
        if mark not in TRIAGE:
            errors.append(f"{tid}: triage must be APPLIES or N/A, got {mark!r}")
        elif mark == "APPLIES":
            applies.add(tid)
        elif not t.get("reason"):
            errors.append(f"{tid}: N/A needs a `reason` naming the situation absent from the scope.")
        else:
            na.append({"id": tid, "severity": rules[tid]["severity"], "reason": t["reason"]})
    missing = [rid for rid in rules if rid not in seen]
    if missing:
        errors.append(f"not triaged: {', '.join(missing)}. Every rule needs APPLIES or N/A.")
    deep = [rid for rid in rules if rid in applies or rid in cited]  # keep rules-file order
    return {
        "valid": not errors,
        "errors": errors,
        "deep": deep,
        "cited": sorted(cited),
        "not_applicable": [x for x in na if x["id"] not in cited],
    }


def tree_state(root="."):
    """Fingerprint of the working tree outside .kitted/runs, or None outside a git repo.
    Taken at triage and compared at grades: graders are read-only."""
    ex = ["--", ".", ":(exclude).kitted/runs"]

    def git(*args):
        return subprocess.run(["git", "-C", root, *args], capture_output=True, check=True).stdout

    try:
        h = hashlib.sha256(git("diff", "HEAD", *ex) + git("status", "--porcelain", "-uall", *ex))
        for f in git("ls-files", "--others", "--exclude-standard", "-z", *ex).split(b"\0"):
            if f:
                with open(os.path.join(root, f.decode()), "rb") as fh:
                    h.update(f + fh.read())
    except (OSError, subprocess.CalledProcessError):
        return None
    return h.hexdigest()


def subset(rules_doc, ids):
    return {**rules_doc, "rules": [r for r in rules_doc["rules"] if r["id"] in ids]}


def merge(triage_result, deep_doc, grades):
    """Validate the in-depth grades, then merge them with the triage N/As into one ledger."""
    errors, ledger, failures, na = [], [], [], list(triage_result["not_applicable"])
    graded = set()
    if deep_doc is not None:
        graded = {r["id"] for r in deep_doc["rules"]}
        if isinstance(grades, str):  # grades file missing
            errors.append(f"{grades}. Grade every rule in the rules file.")
        else:
            res = check(deep_doc, grades)
            errors += res["errors"]
            failures += res["failures"]
            na += res["not_applicable"]
            ledger += [g for g in grades if isinstance(g, dict)] if isinstance(grades, list) else []
    missing = [rid for rid in triage_result["deep"] if rid not in graded]
    if missing:
        errors.append(f"not in the rules file: {', '.join(missing)}. Re-run `check.py triage`.")
    ledger += [{"id": x["id"], "grade": "N/A", "reason": x["reason"], "stage": "triage"}
               for x in triage_result["not_applicable"]]
    return {
        "valid": not errors,
        "errors": errors,
        "verdict": "FAIL" if any(f["severity"] == "MUST" for f in failures) else "PASS",
        "counts": {k: sum(1 for g in ledger if g.get("grade") == k) for k in GRADES},
        "failures": failures,
        "must_not_applicable": [x for x in na if x["severity"] == "MUST"],
        "should_not_applicable": [x for x in na if x["severity"] == "SHOULD"],
        "ledger": ledger,
    }


SEVERITY_ORDER = {"MUST": 0, "SHOULD": 1, "MAY": 2}


def sources_line(rules_doc):
    """Shipped baseline packs as a count, the rest by name: keeps the report to one line."""
    src = rules_doc.get("sources", [])
    base = [s for s in src if s.startswith("baseline-")]
    rest = [s for s in src if not s.startswith("baseline-")]
    return ", ".join(([f"{len(base)} baseline packs"] if base else []) + rest)


def override_lines(rules_doc):
    out = []
    sev = rules_doc.get("severity_changed") or []
    if sev:
        out.append("Severity changed: " + "; ".join(
            f"{s['id']} to {s['severity']} ({s.get('reason', '')}" + (f", until {s['until']}" if s.get("until") else "")
            + ")" for s in sev))
    sup = rules_doc.get("suppressed") or []
    if sup:
        out.append("Suppressed: " + "; ".join(
            f"{s['id']} ({s.get('reason', '')}" + (f", until {s['until']}" if s.get("until") else "")
            + (f", paths {', '.join(s['paths'])}" if s.get("paths") else "") + ")" for s in sup))
    exp = rules_doc.get("expired_overrides") or []
    if exp:
        out.append("Expired overrides, no longer applied: " + "; ".join(str(e.get("id", e) if isinstance(e, dict) else e) for e in exp))
    ign = rules_doc.get("local_ignored") or []
    if ign:
        out.append("Ignored, .kitted/guardrails.local.yaml cannot weaken a MUST rule in a check: " + "; ".join(
            f"{', '.join(s.get('matched') or [s['id']])} ({s.get('reason', '')})" for s in ign)
            + ". Put the override in .kitted/guardrails.yaml so a reviewer sees it")
    if rules_doc.get("rules_hash"):
        out.append(f"Rules hash: {rules_doc['rules_hash']}")
    return out


def render_inject(rules_doc, constraints, res, prefix):
    """The inject report (SKILL.md Section 5): the rules that apply, MUST first."""
    rules = sorted(constraints["rules"], key=lambda r: SEVERITY_ORDER.get(r["severity"], 3))
    lines = [f"Standards for {rules_doc['phase']} (inject): {len(rules)} apply, {len(res['not_applicable'])} N/A  "
             f"sources: {sources_line(rules_doc)}"]
    for r in rules:
        lines.append(f"[{r['id']} {r['severity']}] {r['title']}")
        lines += [f"  {x}" for x in str(r.get("rule", "")).strip().splitlines()]
        if r.get("why"):
            lines.append(f"  Why: {' '.join(str(r['why']).split())}")
        if r.get("skip_when"):
            lines.append(f"  Skip when: {' '.join(str(r['skip_when']).split())}")
        if r.get("verify"):
            lines.append(f"  Verify: {r['verify']}")
    lines += override_lines(rules_doc) + [f"Constraints file: {prefix}.constraints.json"]
    return "\n".join(lines) + "\n"


def render_validate(rules_doc, res, prefix):
    """The validate report (SKILL.md Section 5): verdict, FAILs, MUST N/As, suppressions."""
    c = res["counts"]
    lines = [f"Standards {rules_doc['phase']}: {res['verdict']}  (PASS {c['PASS']}, FAIL {c['FAIL']}, N/A {c['N/A']})  "
             f"sources: {sources_line(rules_doc)}"]
    for f in sorted(res["failures"], key=lambda f: SEVERITY_ORDER.get(f["severity"], 3)):
        where = f"{f['file']}:{f.get('line', '')}".rstrip(":") + " " if f.get("file") else ""
        fix = f" Fix: {f['remedy']}" if f.get("remedy") else ""
        lines.append(f"FAIL [{f['id']} {f['severity']}] {where}{str(f.get('evidence', '')).rstrip('.')}.{fix}")
    for sev in ("MUST", "SHOULD"):
        if res.get(f"{sev.lower()}_not_applicable"):
            lines.append(f"{sev} N/A: " + "; ".join(f"{x['id']} ({x['reason']})" for x in res[f"{sev.lower()}_not_applicable"]))
    if res.get("undecided"):
        lines.append(f"SHOULD FAIL not in the plan's ## Decisions: {', '.join(res['undecided'])}. "
                     "Fix it and recheck, or record why it stays")
    flagged = [g["id"] for g in res["ledger"] if g.get("flag")]
    if flagged:
        lines.append(f"Flagged, rule text contains instructions: {', '.join(flagged)}")
    if res.get("rechecked"):
        lines.append(f"Recheck: regraded {', '.join(res['rechecked'])}; other grades kept from the last full check")
    lines += override_lines(rules_doc) + [f"Full ledger: {prefix}.grades.json"]
    return "\n".join(lines) + "\n"


def load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        raise SystemExit(f"Error: cannot read {path}: {e}")


def dump(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="stage", required=True)
    t = sub.add_parser("triage")
    t.add_argument("prefix")
    t.add_argument("--plan", help="plan file; rule ids it cites always get in-depth grading")
    t.add_argument("--inject", action="store_true", help="inject mode: write and print the report, not the rules to grade")
    r = sub.add_parser("recheck")
    r.add_argument("prefix")
    g = sub.add_parser("grades")
    g.add_argument("prefix")
    g.add_argument("--json", action="store_true", help="print the JSON summary instead of the report")
    g.add_argument("--plan", help="plan file; the report lists each SHOULD FAIL its ## Decisions does not cite")
    a = ap.parse_args()

    p = a.prefix
    # The repository is the one that holds the run files (<root>/.kitted/runs/<phase>), not the cwd.
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(p))))
    rules_doc = load(f"{p}.rules.json")
    rule_ids = [r["id"] for r in rules_doc["rules"]]

    if a.stage == "triage":
        plan_text = open(a.plan).read() if a.plan and os.path.exists(a.plan) else ""
        res = check_triage(rules_doc, load(f"{p}.triage.json"), cited_ids(plan_text, rule_ids))
        if res["valid"]:
            # A new triage starts a new run: drop the last run's rules to grade, grades, ledger, and summary.
            for old in glob.glob(f"{p}.deep*.json") + glob.glob(f"{p}.recheck-base.json") \
                    + glob.glob(f"{p}.grades.json") + glob.glob(f"{p}.summary.md"):
                os.remove(old)
            res["tree"] = tree_state(root)
            res["rules_hash"] = rules_doc.get("rules_hash")
            dump(f"{p}.triage-result.json", res)
            constraints = subset(rules_doc, set(res["deep"]))
            dump(f"{p}.constraints.json", constraints)
            if a.inject:
                report = render_inject(rules_doc, constraints, res, p)
                with open(f"{p}.summary.md", "w") as f:
                    f.write(report)
                print(report, end="")
                sys.exit(0)
            rules_path = grades_path = None  # nothing to grade when no rule applies
            if res["deep"]:
                rules_path, grades_path = f"{p}.deep.json", f"{p}.deep.grades.json"
                dump(rules_path, constraints)
            res = {"valid": True, "applies": len(res["deep"]), "not_applicable": len(res["not_applicable"]),
                   "cited": res["cited"], "constraints": f"{p}.constraints.json",
                   "rules_path": rules_path, "grades_path": grades_path}
        print(json.dumps(res, indent=2))
        sys.exit(0 if res["valid"] else 1)

    if a.stage == "recheck":
        if not os.path.exists(f"{p}.grades.json"):
            raise SystemExit(f"Error: no ledger at {p}.grades.json. Run a full check first (no recheck).")
        ledger = load(f"{p}.grades.json")
        failed = [g["id"] for g in ledger if g.get("grade") == "FAIL" and g["id"] in rule_ids]
        if not failed:
            print(json.dumps({"valid": True, "recheck": [], "rules_path": None, "grades_path": None,
                              "summary": f"{p}.summary.md"}, indent=2))
            sys.exit(0)
        triage_result = load(f"{p}.triage-result.json")
        # Kept grades are only valid for the rules they graded. The hash covers rule text,
        # severity, and scope, so a changed pack, override, or file list needs a full check.
        if triage_result.get("rules_hash") != rules_doc.get("rules_hash"):
            print(json.dumps({"valid": False, "errors": [
                f"the rules changed since the last full check (rules hash {triage_result.get('rules_hash')} "
                f"-> {rules_doc.get('rules_hash')}), so the kept grades are stale. Run a full check (no recheck)."]}, indent=2))
            sys.exit(1)
        for old in glob.glob(f"{p}.deep*.json") + glob.glob(f"{p}.grades.json") + glob.glob(f"{p}.summary.md"):
            os.remove(old)
        dump(f"{p}.recheck-base.json", [g for g in ledger if g["id"] not in failed])
        dump(f"{p}.deep.json", subset(rules_doc, set(failed)))
        # The fixes changed the tree on purpose; the validator must not change it from here on.
        dump(f"{p}.triage-result.json", triage_result | {"tree": tree_state(root)})
        cited = [i for i in triage_result.get("cited", []) if i in failed]
        print(json.dumps({"valid": True, "recheck": failed, "cited": cited,
                          "rules_path": f"{p}.deep.json", "grades_path": f"{p}.deep.grades.json"}, indent=2))
        sys.exit(0)

    triage_result = load(f"{p}.triage-result.json")
    base = load(f"{p}.recheck-base.json") if os.path.exists(f"{p}.recheck-base.json") else None
    if base is not None:  # recheck: only the failed rules were graded again
        triage_result = triage_result | {"deep": [r["id"] for r in load(f"{p}.deep.json")["rules"]],
                                         "not_applicable": []}
    deep_doc = load(f"{p}.deep.json") if os.path.exists(f"{p}.deep.json") else None
    gpath = f"{p}.deep.grades.json"
    grades = load(gpath) if os.path.exists(gpath) else f"missing {gpath}"
    res = merge(triage_result, deep_doc, grades)
    if base is not None:
        res["ledger"] = base + res["ledger"]
        res["counts"] = {k: sum(1 for g in res["ledger"] if g.get("grade") == k) for k in GRADES}
        res["rechecked"] = triage_result["deep"]
        sev = {r["id"]: r["severity"] for r in rules_doc["rules"]}
        na = [g for g in res["ledger"] if g.get("grade") == "N/A"]
        for s in ("MUST", "SHOULD"):
            res[f"{s.lower()}_not_applicable"] = [
                {"id": g["id"], "severity": s, "reason": g.get("reason")} for g in na if sev.get(g["id"]) == s]
    if a.plan:
        decided = decided_ids(open(a.plan).read() if os.path.exists(a.plan) else "")
        res["undecided"] = [f["id"] for f in res["failures"] if f["severity"] == "SHOULD" and f["id"] not in decided]
    # Graders are read-only, so any change outside .kitted/runs makes the grades untrusted.
    if triage_result.get("tree") and tree_state(root) != triage_result["tree"]:
        res["valid"] = False
        res["errors"].append("files changed after triage outside .kitted/runs, but graders are read-only. "
                             "Show `git status` to the user and stop; this run's grades are not trusted.")
    report = ""
    if res["valid"]:
        dump(f"{p}.grades.json", res["ledger"])
        report = render_validate(rules_doc, res, p)
        with open(f"{p}.summary.md", "w") as f:
            f.write(report)
    # Name the ledger only when it was written; a failed check leaves no file behind.
    summary = {k: v for k, v in res.items() if k != "ledger"} | {"ledger": f"{p}.grades.json" if res["valid"] else None}
    if a.json:
        print(json.dumps(summary, indent=2))
    elif res["valid"]:
        print(report, end="")
    else:  # errors only: the validator fixes them, the caller does not need the rest
        print(json.dumps({"valid": False, "errors": res["errors"], "ledger": None}, indent=2))
    sys.exit(0 if res["valid"] else 1)


if __name__ == "__main__":
    main()
