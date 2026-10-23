---
name: kitted-write-docs
version: "0.1.1"
description: "Use when a change on the current branch is built and reviewed and needs wrapping up before it ships, or after it merged: record learnings, update the agent docs, add domain terms and ADRs, file tech debt, and remove code the change left unused. Trigger on 'wrap up', 'reflect', 'capture learnings', 'update the docs for this change', or 'clean up after this feature'. Don't use while the change is still being built, for a general refactor, or to open the MR."
source:
  type: gt
---

# Write Docs

Leave the repo the way the next engineer needs it: the docs match the code, what was learned is written down, and nothing the change made unused is left behind. Run this before you open the MR, so the wrap-up lands in the same push. It also works on its own, before or after a merge.

## Input

The change is the branch's diff against the default branch: `git diff <default-branch>...HEAD`. Find the spec in `docs/specs/` and the plan in `docs/plans/` for this change, if they exist. A caller may pass the plan path and the decisions added during implementation or review directly. If the branch has no changes, say so and stop.

**Workspace guard.** Before you write a file: if you are on the default branch, `git fetch` and create a worktree from `origin/<default-branch>` on a `docs/<short-name>` branch, and enter it.

## 1. Consider each item

Do the ones that apply. For each one you skip, say why in one line. Read only the docs an item needs, as `AGENTS.md` `## Load context when you need it` says.

1. **Learnings.** If the change solved a problem a future engineer would hit again, write one learning to `docs/learnings/<topic>.md`: the problem, what did not work, what did, and how to spot it next time. High bar: one per change at most. Grep `docs/learnings/` first and extend a learning on the same topic instead of adding a second.

   Then decide if the learning must hold on every future change: a mistake a reviewer should block, not a tip. Signs: the same learning was extended before, or the change fixed a bug that the learning would have prevented. If yes, and `.kitted/guardrails.yaml` exists, ask the user whether to promote it to a team rule. On yes, invoke `/kitted-guardrail-checks` with "promote the learning in docs/learnings/<topic>.md to a rule". Ask once per change, and skip it when the learning is specific to one file or library version.

2. **Agent docs.** If the change added a module, a command, a service, a test layer, a surface, or a convention, update the matching section of `AGENTS.md` (`## Tests`, `## Check the running app`, `## Verify before you finish`, the structure list) or `docs/ARCHITECTURE.md`. If setup changed, update `init.sh`. Change only the sections that are now wrong.
3. **Domain terms.** If new domain terms appeared, add them to `CONTEXT.md` directly. Use the names the code uses.
4. **Decisions.** Invoke `/kitted-write-adr` once with the decisions from the plan's `## Decisions` that have no ADR yet. It applies its own tests and writes ADRs only for the ones that need one.
5. **Unused code.** Find what the change made unused and remove it:
   - functions, exports, components, routes, config keys, environment variables, feature flags, and dependencies the change replaced but did not delete;
   - files the change stopped importing;
   - leftover debug output, commented-out code, and `TODO`s the change resolved.

   Search for each candidate's callers before you remove it (grep the name across the repo, including tests, scripts, and config). Remove only what this change made unused, not code that was already dead before it; list that as tech debt instead. Run typecheck and the tests for the files you touched after each removal.

6. **Tech debt.** File each problem you found and did not fix with `/kitted-write-issue`, and keep the links. This includes each load target in the spec that has no load test because the repo has no suite: "REQ-N load target has no load test".
7. **Handoff.** If the work continues in another session, invoke `/kitted-handoff`.
8. **OpenSpec.** If the change is under `openspec/changes/`, invoke `openspec-sync-specs`, then `openspec-archive-change` (or the `opsx:` forms) with the change name, when they are installed.

## 2. Commit

Commit each kind of change on its own, with a conventional commit message: `docs: ...` for docs and learnings, `refactor: remove ...` for unused code. Do not push: the user does.

If the change already merged, do this on a new branch, push, and merge it directly.

## Output

One line per item: what changed, with a link, or why it was skipped. Then the commits, the tech debt issue links, and the new learnings and ADRs, for the MR description.
