---
name: kitted-harness-debug
version: "0.1.1"
description: "Use when the user says 'debug this', 'diagnose', 'why is this failing', 'find the root cause', or reports something broken, throwing, failing, flaky, or slow. Also use when kitted-harness-implement hits a bug mid-task. Don't use for writing new features or for merge conflicts."

source:
  type: open-source
  url: https://github.com/mattpocock/skills/blob/main/skills/engineering/diagnosing-bugs/SKILL.md
  license: MIT
---

# Debug

Diagnose a bug with a tight feedback loop and fix it with a regression test. This skill stops at a committed fix. It never reviews, pushes, or opens an MR — that's a separate step, driven by `kitted-harness-ship` or the user. Do not skip a phase unless this file says you can.

If the user asked only for the cause ("just find the cause", "don't fix it"), stop after Phase 4 and report the confirmed hypothesis with its evidence.

## Redact

You will show commands, outputs, and captured artifacts. Replace every secret with `<REDACTED>` first. Put credentials in env vars, not in the loop command. Quote only the lines of a captured artifact that carry the signal. If the redacted output is not enough to diagnose, say so and ask the user.

## Before you start

1. If on the default branch, create a `fix/<short-name>` branch first.
2. Read `CONTEXT.md` (or `GLOSSARY.md`) and ADRs under `docs/adr/` near the code in question.

## Phase 1: Build a feedback loop

This is the core of the skill. A tight pass/fail signal that goes red on this bug finds the cause. No signal means no amount of code reading will.

1. Read `references/feedback-loops.md` now. It lists ways to build a loop, how to tighten one, and how to handle flaky bugs.
2. Build the loop. Prefer a failing test at a seam that reaches the bug. Go down the list in the reference only when a higher option is not possible.
3. If a human must act (click, sign in), copy `scripts/hitl-loop.template.sh`, edit the steps, and run it with the user. The script keeps a human-driven loop structured, so prefer it over a free-form "try it and tell me".
4. If you cannot build a loop: stop. List what you tried. Ask the user for environment access, a redacted artifact (HAR, log dump, recording), or permission for temporary instrumentation. Do not hypothesise without a loop.

**Done when** you can name ONE command that you have already run (show invocation and redacted output) and that is:

- [ ] **Red-capable**: drives the real bug path and asserts the user's exact symptom.
- [ ] **Deterministic**: same verdict every run, or a pinned high repro rate for flaky bugs.
- [ ] **Fast**: seconds, not minutes.
- [ ] **Agent-runnable**: runs unattended, or through the HITL script.

If you are reading code to build a theory before this command exists, stop. That is the failure this skill prevents.

## Phase 2: Reproduce and minimise

1. Run the loop. Confirm it goes red with the failure the **user** described, not a nearby one. Wrong bug, wrong fix.
2. Confirm it reproduces across runs. Capture the exact symptom (error text, wrong output, timing).
3. Minimise. Cut inputs, callers, config, data, and steps one at a time. Re-run after each cut. Keep only what makes it go red.

**Done when** removing any remaining element makes the loop go green.

## Phase 3: Hypothesise

1. Find similar code in the codebase that works, and list every difference from the broken path, however small. Check recent changes too (`git log -p` on the files involved, dependency and config changes). These are your first leads.
2. Write 3 to 5 ranked hypotheses before you test any. One hypothesis anchors on the first plausible idea.
3. Make each falsifiable: "If X is the cause, then changing Y makes the bug disappear, and changing Z makes it worse." A hypothesis with no prediction is a guess. Sharpen it or drop it.
4. Show the ranked list to the user. They may re-rank it from domain knowledge. Supervised: wait briefly for input. Auto or user away: continue with your ranking.

**Done when** the ranked list is shown.

## Phase 4: Instrument

1. Map every probe to one prediction from Phase 3. Change one variable at a time.
2. Prefer a debugger or REPL. Then targeted logs at the boundaries that separate hypotheses. Never log everything and grep.
3. Tag every debug log with a unique prefix, for example `[DEBUG-a4f2]`, so cleanup is one grep.
4. Performance bugs: do not use logs. Measure a baseline (timing harness, profiler, query plan), then bisect.
5. Error deep in the call stack, or unclear where a bad value came from: read `references/root-cause-tracing.md`. If a test run leaves a stray file or state behind, use `scripts/find-polluter.sh` from that reference.
6. Flaky test with a fixed `sleep` or `setTimeout`: read `references/condition-based-waiting.md`.

**Done when** one hypothesis is confirmed and the others are ruled out by evidence.

## Phase 5: Fix with a regression test

1. Find the correct seam: one where a test exercises the real bug pattern as it occurs at the call site. A seam that is too shallow (single caller when the bug needs several, unit test that cannot reproduce the chain) gives false confidence.
2. If a correct seam exists:
   1. Turn the minimised repro into a failing test at that seam. Watch it fail.
   2. Fix the root cause. Before you edit a shared function, grep its callers so the fix covers them all.
   3. Watch the test pass.
   4. Re-run the Phase 1 loop against the original, un-minimised scenario.
3. If no correct seam exists, that is a finding. Record it. kitted-harness-ship files it as tech debt.
4. If the bug came from invalid data, read `references/defense-in-depth.md` and add cheap checks at the other layers the data passes through.
5. If the fix does not turn the loop green, do not stack another fix on it. Revert it and go back to Phase 3 with the new evidence. After 3 failed fixes, stop. Each failure that shows a new problem in a different place points to the design, not the bug. Show the user the three attempts and what each one revealed, and ask whether to keep fixing or rethink the design.
6. Commit with a conventional `fix:` message. State the confirmed hypothesis in the body.

**Done when** the regression test passes (or the missing seam is recorded) and the original loop is green.

## Phase 6: Cleanup

Check every item:

- [ ] Original Phase 1 loop no longer reproduces the bug.
- [ ] Regression test passes, or the missing seam is recorded.
- [ ] `grep -rn "\[DEBUG-" .` returns nothing.
- [ ] Throwaway harnesses and scripts deleted, or moved to a marked debug folder.
- [ ] The full test suite, typecheck, and lint pass.

## Phase 7: Fix record

Write `docs/plans/YYYY-MM-DD-fix-<short-name>.md` (date from `date +%F`). Include: symptom, Phase 1 loop command, confirmed hypothesis, fix summary, fix commit, regression test path, and any missing-seam finding. kitted-harness-review reads this file. If a plan file for the current task already exists, append a `## Debug: <short-name>` section to it instead.

**Done when** the fix record is committed. Return the plan path and a one-paragraph summary, then stop. If the user invoked this skill directly, end with: "To review and ship, run `/kitted-harness-review <plan path>`, then `/kitted-harness-ship`."
