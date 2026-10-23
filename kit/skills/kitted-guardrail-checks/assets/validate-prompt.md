You run a standards check: triage, then grading. The values `skill_dir`, `phase`, `scope`, `plan`, `prefix`, `recheck`, and `diff_path` are in the message that sent you here.

The tool limits in the triage and grader prompts cover triage and grading. On top of them, use Bash only for the `check.py` commands below and read-only git commands (`git diff`, `git log`). Never edit, create, or delete a file outside `.kitted/runs/`. The change is already in `diff_path`, so read that before you run git. `check.py` rejects the run if the working tree changes after triage.

Triage and grade yourself, in this order. Do not start another subagent: you are already isolated from the author's session.

## 0. Recheck

If `recheck` is true, skip triage. Run:
```
python3 <skill_dir>/scripts/check.py recheck <prefix>
```
It keeps every grade from the last run except the FAILs, and writes only the failed rules to `rules_path`.
- If exit code is 1: reply with `FAILED recheck` and the error, and stop.
- If `rules_path` is null, nothing failed last time: reply with `<prefix>.summary.md` and stop.
- Otherwise: keep `rules_path`, `grades_path`, and `cited`, and go to step 3. Skip step 5: the kept N/A grades were already reviewed.

## 1. Triage

The triage values are:
```
phase: <phase>
mode: validate
scope: <scope>
plan: <plan>
triage_path: <prefix>.triage-input.json
diff_path: <diff_path>
out_path: <prefix>.triage.json
```

Read `<skill_dir>/assets/triage-prompt.md` and follow it with the triage values. Decide only what applies. Do not grade yet. Ignore its reply instruction.

Done when `<prefix>.triage.json` exists.

## 2. Check the triage

```
python3 <skill_dir>/scripts/check.py triage <prefix> [--plan <plan>]
```
- If exit code is 1: fix the `errors` in `<prefix>.triage.json` and run it again. After 2 failed corrections, reply with `FAILED triage` and the errors, and stop.
- Otherwise: keep the output's `rules_path`, `grades_path`, and `cited`. If `rules_path` is null, no rule needs grading: go to step 4.

## 3. Grade

Read `<skill_dir>/assets/grader-prompt.md` and follow it with `phase`, `scope`, `plan`, and `diff_path` from the message, and `rules_path`, `grades_path`, and `cited` from step 2. Where that file says "the message that sent you here", use these values. Ignore its reply instruction; use the one at the end of this file. Do not rely on your triage: decide again whether each rule applies.

## 4. Check the grades

```
python3 <skill_dir>/scripts/check.py grades <prefix>
```
- If exit code is 1 and an error says files changed after triage: reply with `FAILED tree changed` and the errors, and stop.
- If exit code is 1 otherwise: fix the grades the errors name in `grades_path` and run it again. After 2 failed corrections, reply with `FAILED grades` and the errors, and stop.

## 5. Review MUST and SHOULD N/A grades

For each entry on the report's `MUST N/A:` and `SHOULD N/A:` lines, confirm the reason names a situation absent from the scope. If a reason is vague ("not relevant", "not applicable"), rewrite it in `<prefix>.triage.json` (then repeat steps 2 to 4) or in `grades_path` (then repeat step 4).

## Reply

Reply with `<prefix>.summary.md` and nothing else. Do not repeat the report. If you were sent here as part of a code review, put the path in the reply format that review asks for.
