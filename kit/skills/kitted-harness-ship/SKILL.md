---
name: kitted-harness-ship
version: "0.1.1"
description: "Use when reviewed code is ready to ship: wrap it up, open the PR / MR in one push, get the pipeline green, and merge it. Trigger on 'ship it', 'open the PR', 'open the MR', or 'ship and wrap up this feature'. Don't use while implementation or review is still in progress, or for wrap-up without shipping (use kitted-write-docs)."
source:
  type: gt
---

# Ship

Record what the next engineer needs, then ship the branch in one push. Wrap-up goes first so it lands in the same commit set the reviewers see, and the pipeline runs once.

Read [platform detection](../kitted-project-resources/references/platform.md) to detect whether this repo uses GitHub or GitLab. Use the matching CLI (`gh` or `glab`) and terminology (PR or MR) throughout.

## 0. Read the review

This step can run in a new session, so read what kitted-harness-review left on disk, not the conversation:

- The review report (`.kitted/runs/review.md`). Its first line names the verified commit.
- The evidence folder (`.kitted/runs/evidence/`): the screenshots, video, and request/response files.
- The spec and plan, found as kitted-harness-review finds them.

If the review report is missing, review has not run on this branch: say so and offer `/kitted-harness-review`. Supervised: ask before you continue without it. Auto: continue, and run the local checks yourself before pushing (lint, typecheck, test, build — whatever the project uses).

## 1. Wrap up

Invoke the `kitted-write-docs` skill (`Skill("kitted-write-docs")`, not a plugin's same-named command) with the plan path and the decisions added to the plan's `## Decisions` during implement or review. kitted-harness-plan already considered ADRs for the decisions made up front. It updates the docs, records learnings, domain terms, and ADRs, removes code the change left unused, files tech debt, and commits. Keep its output for the PR / MR description: the links to new learnings and ADRs, and the tech debt issues.

Review already ran the full suite, so do not run it again. `kitted-write-docs` runs typecheck and the tests for any code it removes.

## 2. Open a PR / MR to run CI, then merge it yourself

Solo workflow: the PR/MR here exists only to make CI run against the change, not for human review — kitted-harness-review already did that. No template, no draft/ready ceremony, no bot-comment handling. You merge it once it's green.

1. Commit any other uncommitted changes.
2. Supervised: show what will be pushed (branch, commit list, title) and ask once "Push, run CI, and merge once green?". This is the last gate.
3. Push and open a minimal PR / MR:
   - **GH:** `git push -u origin HEAD && gh pr create --title "<conventional-commit-title>" --body "<one-paragraph summary from the plan/decisions>" --base main`
   - **GL:** `git push -u origin HEAD && glab mr create --title "<conventional-commit-title>" --description "<one-paragraph summary from the plan/decisions>" --target-branch main --remove-source-branch`
   - Include links to new learnings/ADRs and tech debt issues from the wrap-up step in the body.
4. Attach the files in the evidence folder to the PR / MR, so the diff carries its own proof. Read `references/pr-attachments.md` for how. If the wrap-up changed a UI file, capture that scenario again first, as in kitted-harness-review step 4.
5. If you started an app, stop it. It is not needed after this.

## 3. Watch the pipeline

Start a background agent with model size `small` (Claude Code: `haiku`), so the polling stays out of the main context.

**GitHub:**

```
Agent({
  name: "pipeline-watch",
  model: "haiku",
  description: "Watch PR workflow",
  prompt: "Watch the latest workflow run for PR #<number> in <repo-path>. Poll `gh pr checks <number>` every 60s until it finishes. If it failed, fetch the failed job logs with `gh run view <run-id> --log-failed` and report the root cause. Do not fix anything."
})
```

**GitLab:**

```
Agent({
  name: "pipeline-watch",
  model: "haiku",
  description: "Watch MR pipeline",
  prompt: "Watch the latest pipeline of MR !<iid> in <repo-path>. Poll `glab ci status` every 60s until it finishes. If it failed, fetch the failed job logs with `glab ci view` and report the root cause. Do not fix anything."
})
```

Wait for its report.

If you are a subagent and cannot start another, do the same polling yourself in one Bash command that loops until the pipeline finishes:

- **GH:** `until gh pr checks <number> --json bucket --jq 'all(.bucket == "pass")' 2>/dev/null | grep -q true; do sleep 60; done`
- **GL:** `until glab ci status --branch <branch> | grep -qE 'success|failed|canceled'; do sleep 60; done`

## 4. Act on the pipeline

- **Green:** merge it — **GH:** `gh pr merge <number> --squash --delete-branch`; **GL:** `glab mr merge <iid> --squash --remove-source-branch`. Done.
- **Failed:** fix the root cause, push, and watch the new pipeline as in step 3. Stop after 3 fix rounds and report to the user.

Do not finish without the result of the latest pipeline.

## Output

The PR / MR URL (now merged, or still open if blocked), the pipeline status, and the wrap-up items done or skipped.
