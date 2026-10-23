---
name: kitted-guardrail-checks-checks
version: "0.1.2"
description: "Use when a workflow step (planning, code review, or a custom step) needs the project's engineering standards, either as constraints before the work is written or as a graded check after, when a skill says to inject, grade, or check standards, or when the user asks 'which rules apply here', 'suppress a rule', 'add a team standard', or 'turn this learning into a rule'. Don't use for general code quality review (use kitted-code-review)."
source:
  type: gt
---

# kitted-guardrail-checks

Finds the standards that apply to one workflow step. In `inject` mode it returns them as constraints. In `validate` mode it grades each one and returns a validated verdict.

Invocation: `/kitted-guardrail-checks phase:<step> [mode:inject|validate] [scope:<diff | path | "task text">] [plan:<path>] [base:<ref>] [recheck:true] [dispatch:caller]`

- `phase` is required. The built-in steps are `plan` (inject, before the artifact exists) and `review` (validate, graded check after). Any other name is a custom step and only matches rules that list it in `phases`, or have no `phases`.
- `mode` defaults to `validate`. Use `inject` before the artifact exists (usually `phase:plan`).
- `scope` defaults to `diff`. `base` defaults to `main`.
- `plan` is the plan file. Rule ids it cites (e.g. `[AUTH-005]`) always get in-depth grading. If `scope` is a plan path, it is also the `plan`.
- `recheck:true` (validate only) regrades only the rules that failed in the last run of this phase, after fixes, and keeps every other grade. It runs the resolver again, so the grader sees the fixed code, and skips triage. Use it in fix rounds. It does not catch a fix that breaks a rule that passed before. Use it for fix rounds anyway: a second full run regrades every rule for the cost of the first, and the code review that runs next to it covers what the fixes changed.
- `dispatch:caller` (validate only) runs the resolver but starts no subagent. It returns the validator values for the caller to hand to its own isolated reviewer (e.g. `kitted-code-review`), so one subagent does both the review and the grading.

All files for a run share the prefix `.kitted/runs/<phase>` (written as `<prefix>` below) and are overwritten by the next run of that phase.

`<skill-dir>` is the directory that contains this SKILL.md. Use the base directory the skill launch reports; do not search for it.

**Keep the main context small.** Pass file paths, not file contents. In validate mode, do not read the prompt files, rule files, triage output, or grades yourself.

**Use at most one subagent per validate run.** Inject mode uses none: you triage inline. In validate mode, one validator subagent triages, then grades, in its own context. With `dispatch:caller`, the caller's reviewer is that subagent. Send every follow-up to the same validator (Claude Code: `SendMessage` to its agent id; Codex: the same thread). Dispatch a replacement only if it can no longer be reached.

**Keep going until Section 5 is done.** Run the validator in the foreground, so its reply arrives in the same turn. If the agent tool runs it in the background anyway, wait for its completion notification without ending the turn: do not schedule a wakeup, because ending the turn can interrupt the subagent. A "waiting for the validator" message is not a result; the result is the Section 5 summary, also written to `<prefix>.summary.md`.

---

## Section 1: Collect scope

1. **Parse arguments.** If `phase` is missing, infer it from context: planning work maps to `plan`, a review maps to `review`. If there is no clear context, ask the user. Done when `phase`, `mode`, and `scope` are known.

2. **Collect files in scope.**
   - If `scope` is `diff`: do not list files yourself. The resolver lists them in step 4 (`--diff-base`).
   - If `scope` is a file path (plan or spec): read it and list every repository file path it names.
   - If `scope` is task text: use no files.

   Done when the file list exists (it can be empty).

---

## Section 2: Resolve

If `recheck` is true: run Section 2, then skip Section 3 and go to step 8. The resolver refreshes `<prefix>.diff` and the files in scope, so the grader sees the fixed code.

3. **Prepare the run directory.** Run `mkdir -p .kitted/runs`. If neither `.gitignore` nor `$(git rev-parse --git-path info/exclude)` contains `.kitted/runs/`, append that line to the exclude file. Do not edit `.gitignore`: a change to a tracked file would show up in the diff under review. Done when the directory exists and git ignores it.

4. **Run the resolver** from the repository root:

   ```
   printf '%s\n' <files> | python3 <skill-dir>/scripts/resolve.py --phase <phase> --files-from - --out <prefix> [--diff-base <base>] [--strict]
   ```

   When `scope` is `diff`, pipe nothing and add `--diff-base <base>`. The resolver lists the changed and untracked files itself and writes the change to `<prefix>.diff`, so neither you nor the subagents run git. In validate mode, add `--strict`: `.kitted/guardrails.local.yaml` is not committed, so no reviewer sees it, and `--strict` stops it from suppressing or lowering a MUST rule. The report lists each entry it ignored.

   The resolver loads the `sources:` in `.kitted/guardrails.yaml` and `.kitted/guardrails.local.yaml` in order (shipped `pack:` entries, `git:` pack repos, your own `path:` entries, then inline `rules:`), applies `overrides:`, filters by phase and paths, and writes `<prefix>.rules.json` and `<prefix>.triage-input.json`. It prints a summary only.
   - If exit code is 1: show the error to the user and stop.
   - If the summary's `rules` is 0: report "No rules apply to <phase>" with `suppressed` and `warnings`, and stop. In a recheck, report that the failed rules no longer apply, and stop.
   - Otherwise: keep the summary's `sources`, `severity_changed`, `suppressed`, `expired_overrides`, and `warnings` for the report. Done.

   With no `sources:` key, the resolver uses every general pack plus the stack packs it detects from marker files (go.mod, pom.xml, tsconfig.json, pyproject.toml). Read `references/rule-format.md` only if the resolver reports warnings or the user asks how to add, override, or suppress a rule.

---

## Section 3: Triage (inject mode)

5. **If `mode` is `validate`: go to Section 4.**

6. **Triage inline.** No code exists yet, so there is nothing to anchor on, and review grades every rule later. Read `<skill-dir>/assets/triage-prompt.md` and follow it yourself with these values:

   ```
   phase: <phase>
   mode: inject
   scope: <scope argument>
   plan: <plan path, or none>
   triage_path: <prefix>.triage-input.json
   diff_path: none
   out_path: <prefix>.triage.json
   ```

   Done when `<prefix>.triage.json` exists.

7. **Check the triage.**
   ```
   python3 <skill-dir>/scripts/check.py triage <prefix> [--plan <plan>] --inject
   ```
   It requires one entry per rule, APPLIES or N/A, and a reason for every N/A. It writes `<prefix>.constraints.json` and prints the inject report.
   - If exit code is 1: fix the `errors` in `<prefix>.triage.json` and repeat step 7. After 2 failed corrections, stop and show the errors to the user.
   - Otherwise: go to Section 5.

---

## Section 4: Validate (validate mode)

8. **Dispatch the validator.** Validation MUST run in a separate subagent, because the caller often wrote the change. Do not triage or grade inline.

   **If `dispatch` is `caller`:** do not dispatch. Return the values block below (without its first line) to the caller, and stop. The caller sends it to its own isolated reviewer, which reads `<skill-dir>/assets/validate-prompt.md` and writes the same files. The caller then runs steps 9 to 11 itself. With `recheck:true`, the caller sends it to that same reviewer.

   Otherwise, send this prompt, with the values filled in, and nothing else:

   ```
   Read <skill-dir>/assets/validate-prompt.md and follow it with these values.
   skill_dir: <skill-dir>
   phase: <phase>
   scope: <scope argument, plus base for diffs>
   plan: <plan path, or none>
   prefix: <prefix>
   recheck: <true or false>
   diff_path: <prefix>.diff, or none if the resolver did not write it
   ```

   Use model size `medium`. **Claude Code**: Agent tool, `subagent_type: "general-purpose"`, `model: "sonnet"`. **Codex**: spawn a subagent thread with the same prompt, on a medium model.

   **Recheck reuses the validator.** If `recheck` is true and the validator from this phase's last run can still be reached, send it the same values with `recheck: true` (Claude Code: `SendMessage` to its agent id; Codex: the same thread), instead of dispatching a new one. It already holds the rules and the old diff, so the recheck costs only the changed lines. The resolver has refreshed `<prefix>.diff`, so it grades the fixed code. Dispatch a new validator only if the old one cannot be reached.

   Return the validator's agent id with the report, so a caller can send the recheck to it.

   The validator runs `check.py triage` and `check.py grades` itself, corrects its own errors, and replies with `<prefix>.summary.md`, or with a line that starts `FAILED`. Done when it replies.

9. **Check the result.**
   - If the reply starts `FAILED tree changed`: show `git status` to the user, and stop. Do not undo changes you did not make.
   - If the reply starts `FAILED` otherwise: show the errors to the user and stop.
   - Otherwise: run `python3 <skill-dir>/scripts/check.py grades <prefix>`. Add `--plan <plan path>` when there is a plan: the report then lists each SHOULD FAIL that the plan's `## Decisions` does not cite. The validator already ran it and checked that every MUST and SHOULD N/A reason is specific; this run confirms the result and prints the report. It validates the grades, rejects the run if a file outside `.kitted/runs/` changed since triage, merges the grades with the triage N/As into `<prefix>.grades.json`, computes `verdict` (FAIL if any MUST rule failed), and prints the report. If exit code is 1, send the errors to the validator and ask it to fix them, at most 2 times. Done when it exits 0.

---

## Section 5: Report

10. **Return the report.** The scripts write it to `<prefix>.summary.md` and print it: `check.py triage --inject` in inject mode (the rules that apply, MUST first), `check.py grades` in validate mode (verdict, FAILs with file, line, evidence, and fix, MUST N/As, suppressions). Return that text as printed. Do not rewrite it, and do not read the ledger or rule files. Do not add a claim the report does not make: a rule the report lists as FAIL is still FAIL, even after a fix you expected to clear it. After a recheck, the `Recheck:` line names the rules that were regraded, not the rules that passed. A caller that received an early message (for example while the validator ran in the background) reads the result from `<prefix>.summary.md`.

    If the user asks for the full ledger, read `<prefix>.grades.json` and show it as a table. Done when the report is returned.

11. **Apply the phase contract** for the caller:
    - `plan`, inject: add each MUST constraint as a **Done when** item on the task whose code it constrains, with its id in brackets, e.g. `- [ ] New routes are closed by default [AUTH-005]`. SHOULD constraints go in task notes, with the id. Do not add work for a rule that the spec does not need. Leave out rules that apply to the whole change, not to one task: review grades every applicable rule.
    - `plan`, validate: each FAIL is plan text that contradicts a rule or a missing criterion. Fix the plan and run again.
    - `review`: MUST FAIL is CRITICAL, SHOULD FAIL is IMPORTANT, MAY FAIL is NITPICK. Cite as `[<id> <severity>] file:line`. A MUST FAIL is fixed. A SHOULD FAIL is fixed, or kept with a reason under the plan's `## Decisions` that cites its id. Recheck every fixed MUST or SHOULD FAIL.
    - Custom phase: return the result. The caller decides.

---

## Section 6: Change the standards (only when asked, or when kitted-write-docs promotes a learning)

12. **Prepare the config.** If `.kitted/guardrails.yaml` does not exist, copy `<skill-dir>/assets/guardrails.example.yaml` there, then replace its `sources:` list with the output of `python3 <skill-dir>/scripts/resolve.py --suggest`. Read `references/rule-format.md` only if the request is not one of the flows below. Done when the file exists.

13. **Make the change.** Pick the flow that matches the request:

    **Suppress a rule or change its severity.** Add an entry under `overrides:`. `reason` is required: name the incident, issue, or constraint, not "not needed".

    ```yaml
    overrides:
      - id: SEC-004 # exact id, or a wildcard such as OBS-*
        suppress: true # or: severity: SHOULD
        reason: Legacy module, migration tracked in #412
        paths: ["src/legacy/*"] # optional, suppress only
        until: 2026-12-31 # optional, ends the override
    ```

    **Add a team rule.** For one or two rules, add them under `rules:` in `.kitted/guardrails.yaml`. For more, write them to `docs/standards/<topic>.yaml` and list `- path: docs/standards` under `sources:`, after the `pack:` entries. Pick an id prefix for the team (`TEAM-`, `PAY-`) and the next free number. Do not reuse a shipped id unless the rule must replace it. `why` is required.

    ```yaml
    - id: TEAM-001
      title: Admin actions write an audit log entry
      severity: MUST
      phases: [plan, review] # plan only when a plan task must name it
      applies_when:
        - adding or changing an admin route or action
      rule: Every admin action writes an audit entry with actor, action, target, and time.
      why: Without an audit trail, nobody can find who changed what after an incident.
    ```

    **Add or remove a pack.** Add or delete a `- pack: <name>` line under `sources:`. `resolve.py --suggest` lists the packs for this repo. To keep a pack but drop part of it, suppress with a wildcard (`OBS-*`) instead. For packs from a shared repo, add a `- git: <url>` source with a pinned `ref:` after the shipped packs; read `references/rule-format.md` (Git sources) for the fields.

    **Promote a learning to a rule.** Use this when a learning in `docs/learnings/` describes a mistake the team must not repeat. Rewrite it as a prescriptive rule: `rule` says what to do, `why` is the failure from the learning, and `applies_when` uses the words of the task that caused it. Add it as a team rule (above). In the learning, add one line that links to the rule id. Do not delete the learning: it keeps the story behind the rule.

    Done when the edit is saved.

14. **Check the change.** Run `python3 <skill-dir>/scripts/validate_pack.py --config` from the repository root and fix every ERROR. Confirm the change shows: the source's rule count, `suppressed`, or the overrides list. Done when it exits 0 and shows the change.
