---
name: kitted-harness-implement
version: "0.1.2"
description: "Use when a plan or spec exists and the implementation needs to be built task by task, with tests. Don't use for exploratory coding without a plan, for single-line fixes, or for diagnosing a bug (use kitted-harness-debug)."
source:
  type: gt
---

# Implement

Build the plan task by task, with tests, in this session. The plan is the contract: build each task's **Done when** items, in order, and nothing outside them. Follow the project's agent instructions and checks.

## Scope first

For explanations and clear comment-only edits, use relevant sections of [Auth/DB design](../kitted-project-resources/specs/auth-db-design-spec.md)
and the adopted project profile directly; do not require a plan or full feature
workflow. Inspect the diff for accuracy and run relevant lint/format checks.
No behavior tests for prose, migrations, implicit renames or policy changes.
Required project gates remain binding; reuse existing authorization.

## Input

A plan, a spec, or an explicit task list. If none exists, stop and ask for one.

**Workspace guard.** Before you write a file: if you are on the default branch, `git fetch` and create a worktree from `origin/<default-branch>` (local if the fetch fails; say so) on a `<type>/<short-name>` branch, and enter it.

## Process

1. Read the plan, the spec, and the project's domain terms if it records them. Engineering standards arrive as **Done when** items that cite a rule id, such as `[AUTH-005]`; meet each one. Do not run kitted-guardrail-checks here. Use the domain terms in code and tests.
   For Auth/DB tasks, use relevant sections of [Auth/DB design](../kitted-project-resources/specs/auth-db-design-spec.md) and the adopted profile even if the plan omitted readability. Add accurate field/lifecycle comments with implementation; make missing acceptance items explicit without inventing product behavior or security mechanisms.
2. Invoke `/kitted-writing-tests` once, before the first task.
3. For each task, in order:
   1. Write the code and a test for each behavioral **Done when** item. Documentation-only criteria use named accuracy/coverage inspection and relevant lint evidence. A screenshot check item gets the check below instead.
   2. Run the task's **Verify** command, or, if it has none, the tests for the files this task touched. Do not run the full suite per task.
   3. Check off each **Done when** item and the task in the plan. Commit only the files this task touched, with a conventional commit message.
4. For an e2e task, run a local app and test against it. If you started it, stop it when you finish.
5. If a bug's cause is not clear after one attempt, invoke `/kitted-harness-debug`.

**Screenshot check.** A `screen matches the ## Screens sketch (screenshot check)` item gets this check instead of a test. Run the app at the sketch's viewport with the REQ's data, take one screenshot, and read it. Compare it with the sketch: the same regions in the same places, the **Together** elements visible at once, the width used by the task and not left empty, and nothing scrolling that the sketch keeps fixed. Fix a mismatch before the next task, then take one new screenshot. Check off the item only when the screenshot matches. Read one screenshot per check, not one per task.

**Gaps in the plan.** If a **Done when** item cannot be met as written, or the work needs something no task covers, do not improvise silently. Add the missing item to the task (or a new task), with the reason under `## Decisions`, then build it. If the change is to scope or architecture, stop and ask.

**Existing tests.** Never delete, skip, or weaken an existing test to make the suite pass. If a test is wrong because the spec changed the behaviour, change it, and name the REQ that changed it in the commit message.

## Rules

- Commit, never push. Integrate pushes.
- If a task fails after 3 attempts, or needs a change to the architecture in the plan, stop and ask the user.

## Verify

For behavioral implementation and required project gates, run once after the last task: the lint auto-fix if the project has one, then typecheck, lint, and the full unit test suite. Fix every failure. Leave the e2e suite to kitted-harness-review, which runs it once with the rest of the regression run.

Comment-only work uses the scoped checks above and REQ-9 of the shared reference. Report unrelated existing failures separately with evidence; do not claim failed checks passed or launch unrelated remediation. A later release review still runs required full regression.

## Gate

Summarize what was built, any **Done when** items added or changed and why, and the check results. Supervised: ask "Implementation done. Shall I run the review?" The user can try the change before the reviewers spend tokens on it. Auto: go straight to Review.
