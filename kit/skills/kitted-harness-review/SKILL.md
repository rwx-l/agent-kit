---
name: kitted-harness-review
version: "0.1.2"
description: "Use when implementation on the current branch is complete and needs review and verification before it ships. Trigger on 'review this', 'QA this', 'verify it works', or 'is it ready to ship'. Don't use for third-party code, code not on the current branch, or a review with no intent to fix (use kitted-code-review)."
source:
  type: composite
  inspirations:
    - name: impeccable layout
      url: https://github.com/pbakaus/impeccable/blob/main/skill/reference/layout.md
      license: Apache-2.0
      what: Layout assessment questions (structure vs framework default, density, adaptation), answered with rendered evidence
---

# Review

Four passes on the branch, in order: an isolated code review, a full regression run, a check of the plan's acceptance criteria, and a walk of the spec against the running app that also captures the MR evidence. Fix what they find, then report.

Use this full workflow for release readiness. An explanation, comment-only edit
or isolated diagnostic check does not automatically enter it. Reuse valid checks
for unchanged code; sequence expensive builds before browser tests on constrained
hosts. Report failed, skipped, unrun and pre-existing checks and tested boundaries.
Reviewers receive the adopted Auth/DB profile alongside the relevant design reference.

## Artifacts

- **Spec and plan:** paths in the arguments win. Otherwise use the spec and plan this branch added or changed last. A bug fix's plan is its fix record, which may have no spec.
- **Findings file:** the reviewer's JSON, passed as `findings:<path>` when the caller ran the reviewer.
- **Review report:** `.kitted/runs/review.md`.
- **Evidence folder:** `.kitted/runs/evidence/`. Git must ignore `.kitted/runs/`.

Pass paths to the reviewer, not contents.

## 1. Code review and standards (one isolated reviewer)

One subagent reviews the code and grades the engineering standards, so the diff, spec, and plan are read once.

**If the caller passed `findings:<path>`,** the review already ran — a calling skill started the reviewer from its own session, because a subagent cannot start one. Read the findings from that file (the reviewer's JSON, with the standards summary path in its `standards` field) and skip items 1 to 4 below. For a second round, stop and ask the caller for it, with the commit range of your fixes and whether standards need a recheck.

1. Invoke `/kitted-guardrail-checks phase:review scope:diff plan:<plan path> dispatch:caller` (omit `plan:` if there is no plan). It runs the resolver and returns a values block. It starts no subagent.
2. Invoke `Skill("kitted-code-review")` on the branch diff against the default branch, and pass the values block as its standards check. Do not read the diff yourself first: the reviewer must not share your context. Also pass:
   - The spec and plan paths, as the review scope. With them, kitted-code-review checks each REQ, KEEP, and plan assumption, and checks that each behavioral scenario and **Done when** item has a test that proves it; documentation-only criteria have named accuracy/coverage inspection and relevant lint evidence (its spec-scenario coverage rule).
   - Check the project's own rules and agent instructions. A violation of a project rule is CRITICAL.
3. Wait for the reviewer in this turn. Do not end the turn or schedule a wakeup while it runs.
4. Run `python3 <guardrails-dir>/scripts/check.py grades .kitted/runs/review --plan <plan path>` (kitted-guardrail-checks step 9; omit `--plan` if there is no plan), where `<guardrails-dir>` is the `skill_dir` in the values block. If it exits 1, send the errors to the same reviewer, at most 2 times. Its report lists each FAIL: MUST is CRITICAL, SHOULD is IMPORTANT, MAY is NITPICK.

Fix every CRITICAL and IMPORTANT finding, with a test that reproduces it where it is a behaviour bug, and commit each fix. For a behavioral coverage finding, write the test the finding describes; if it fails, fix the app. For documentation coverage, supply the missing explanation and named inspection/lint evidence. Fix a NITPICK only when it is a one-line change. If you reject a finding, write the reason in the plan under `## Decisions`. For a standards FAIL, cite its rule id in that entry, e.g. `- TEST-002 kept: no test database in CI yet, #12`.

**At most one more round, and only for what failed.** Keep the reviewer's agent id, and send round two to that same reviewer in one message. It already holds the rules, the spec, and the first diff, so a follow-up costs only the new commits. A fresh reviewer would re-read everything.

- Send round two only if the first round had a CRITICAL finding or a standards FAIL of any severity. Other IMPORTANT findings you fixed need no second review.
- Ask for the re-review with the commit range of your fixes. If standards failed, first run `/kitted-guardrail-checks phase:review scope:diff plan:<plan path> dispatch:caller recheck:true` to refresh the diff, and ask in the same message for the recheck, with the new values block. It regrades only the failed rules. Never run a full standards check a second time.
- Run `check.py grades --plan <plan path>` again after the recheck.
- If CRITICAL or IMPORTANT findings remain after this, or the report has a `SHOULD FAIL not in the plan's ## Decisions` line, stop and show them to the user.

**Ask only when the fix changes scope.** If a finding needs a choice the spec does not settle (for example, a bound the spec left out), pick the option closest to the spec, record it under `## Decisions`, and continue. Ask the user only if every option changes what the user sees or what the spec promises.

## 2. Regression run

Run every check and test suite the project has, on the whole project, not only the files this branch changed: typecheck, lint, and every test layer, end-to-end included. Run the end-to-end tests against a local running app, and keep it for step 4.

If the plan has a `Load: REQ-N` task, run the load test once, after the rest is green. A threshold miss is a failure.

Then check that no existing test was lost. List deleted test files, removed test cases, and new skips:

```bash
git diff --name-status --diff-filter=D <default-branch>...HEAD
git diff <default-branch>...HEAD | grep -E '^-\s*(it|test|describe)(\.each)?\(' | head
git diff <default-branch>...HEAD | grep -E '^\+.*\b(it|test|describe)\.(skip|only)\(|^\+\s*(xit|xdescribe)\('
```

Read each hit. A deleted, skipped, or weakened test is a CRITICAL finding unless a REQ in the spec changed that behaviour and the commit says so. A test that was moved or renamed is fine.

For each failure:

- A test that broke because the app regressed: fix the app.
- An end-to-end test that broke on a locator, a timing, or test data: fix the test.
- A test that is wrong because the spec changed the behaviour: change it, and name the REQ in the commit.

Rerun only the failed tests after each fix. Run the whole suite once more only if a fix touched shared code, and do not continue until it is green.

## 3. Acceptance criteria

The reviewer in step 1 judged whether the tests prove the spec, because it did not write them. Do not re-judge coverage here. Instead, close the plan:

- Tick each behavioral **Done when** item whose test exists and passed in step 2; documentation-only items require recorded accuracy/coverage inspection and relevant lint evidence.
- If an item is still open, its coverage finding was rejected or deferred. Record which, and why, under `## Decisions`.

If the change is an OpenSpec change and `openspec-verify-change` (or `opsx:verify-change`) is installed, invoke it with the change name and treat its gaps the same way.

## 4. Walk the spec against the running app

The tests check what the agent thought to test. This step checks the running app against the spec itself, and captures the MR evidence in the same pass. Run it last, after the fixes above, so the evidence shows the final code. Do it inline; do not dispatch a subagent.

1. Use the app from step 2. Empty the evidence folder (written as `$EVID` below) once, before the walk.
2. For each scenario, walk each Given, When, and Then on the surface it touches, and save the evidence to `$EVID` with the REQ id in each file name. Check each Then against the spec's wording, not the test's. For a UI, save screenshots and a video. For an API, CLI, or job, save the request or command and its output.
3. Check a page's content from its text (`find "<expected text>"`, or the snapshot the browser tool writes), not from a screenshot. An image costs many times more tokens than the same page as text, and every later turn carries it. Text proves that a label or a value is there. It cannot show how the screen uses its space: the layout check in item 4 reads screenshots for that, and only for that.
4. **Layout check.** For each screen in the spec's `## Screens`, and each screen the diff adds that has no entry there, read one screenshot at the sketch's viewport (1440×900 if there is no sketch) with the REQ's data or a realistic amount. Read one more at compact width only if the spec states compact behaviour. Answer each question below with what the screenshot shows; a bare "yes" is not an answer:
   - **Task:** Can the user do the screen's task (the **Task** line) from this view, with the **Together** elements visible at once?
   - **Structure:** Does the layout match the task, or is it a framework default, such as a single column of cards repeated down the page?
   - **Width:** Does the task use the width, or does most of it stay empty while the page scrolls?
   - **Density:** Does the information in each region fit how often the user needs it and how hard the decision is?
   - **Context:** Does the selected item, or the context the user chose, stay visible while they work below it?
   - **Scroll:** Do long lists scroll inside their regions, while headers and selections stay fixed as the sketch says?

   A failed answer is an IMPORTANT finding against the composition REQ. A screen with no `## Screens` entry is judged against its archetype in [app-surfaces-spec.md](../kitted-project-resources/specs/app-surfaces-spec.md). Fix the layout, rerun the viewport e2e test, and read one new screenshot of that screen only.
5. If `break-ui` is installed, run it on each screen the layout check read. If `/impeccable critique` is installed, run it on the same screens. Treat their findings like step 1 findings: fix CRITICAL and IMPORTANT ones, and record each rejected finding with its reason under `## Decisions`.
6. A step that does not match the spec is a finding: fix it with a test that reproduces it, rerun the failed tests, and capture that scenario again. Recapture only that scenario, never the whole walk. If a scenario cannot be captured after 3 attempts, record it as an open finding and move on.
7. If you started the app, stop it when you finish.

Skip this step for a library, which has no running surface.

## 5. Wrap the pass

- If the diff changes Markdown, ADRs, or doc comments and `/kitted-no-ai-slop` is installed, run it in edit mode on those files.
- If the fixes changed files, tests, or scope, update the plan so it matches what was built.

## 6. Gate

Report:

- Review findings: fixed, rejected (with reason), and open.
- Regression run: pass and fail counts per check, and confirmation that no existing test was removed or skipped.
- Acceptance: each **Done when** item with its behavior test or documentation inspection/lint evidence, the tests added for coverage findings, and any item left open with the reason.
- Layout: per screen, the answers to the layout check questions, with the screenshot file, and the `break-ui` or impeccable findings if those ran.
- Evidence: the `$EVID` folder, with the screenshots, video, and request/response file per scenario. kitted-harness-ship attaches them to the MR.

Commit the fixes first, then write the review report. Its first line is `Verified commit: <git rev-parse HEAD>`, so kitted-harness-ship can run in a new session and still know what review checked. Show the same report to the user.

Then go straight to Integrate: do not ask to continue. If findings remain open, ask the user how to proceed.
