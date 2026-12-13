---
name: kitted-commits
description: Commit work in well-scoped steps with short, concise messages that a junior developer can review, understand and push back on. Use whenever committing, scoping commits for a task, or writing commit messages. Never changes the code being written.
---

# Reviewable commits

A commit should be easy for a junior developer to read, understand and
question. That is about how finished work is **committed and described**.

## Scope: this never touches the code

This skill only governs when work is committed, how it is grouped and how
messages are written. It must not influence what code is written, how much of
it, or how it is structured. Do the work the task needs, at full quality, then
commit it well.

- No size limits. A 300-line refactor that makes the code better is a good
  commit. Don't shrink, defer or split work to make a commit look smaller.
- Never trim comments, docstrings, tests or docs to make a diff smaller.

## When to commit

Commit as you go, at checkpoints, not all at the end:

- A checkpoint is a coherent step that works and passes its tests.
- Revert experiments and dead ends; don't commit them.
- Don't restructure code afterwards to make the commits come out cleaner.
- To fix an earlier unpushed commit, use `git commit --fixup <sha>`, then fold
  fixups in before pushing:
  `GIT_SEQUENCE_EDITOR=: git rebase -i --autosquash <base>`.
- Never rewrite history that has been pushed.

## How to scope commits

A ticket is usually one pull or merge request made of a few commits. Scope
commits by how much scrutiny each part needs, not by size: give the risky
logic its own commits so it isn't buried in bulk.

- **One idea per commit.** Keep unrelated changes apart (a drive-by
  formatting or typo fix gets its own commit). Don't split a coherent change.
- **Give risky parts their own commit.** A part needs one if it handles auth
  or permissions, money, deleting or migrating data, concurrency or retries,
  a public API or file format others rely on, or anything hard to undo.
- **Every commit builds and passes tests.** Order the work so each commit is a
  working state.
- **New code is not one idea.** When writing a new file or feature, build it
  in the order its parts depend on each other and commit each part once it
  works and has tests, so the part that needs the most scrutiny arrives on
  its own.
- **Mechanical before meaningful.** Plumbing, renames and moves with no
  behaviour change go first, and say "no behaviour change" in the message.
- **Tests travel with what they test.** Never one big "add tests" commit.
  Shared test setup (fixtures, fakes, helpers) used by later commits can come
  first as its own commit.

Example: "Implement Google SSO" touching 20 files.

1. `Add test helpers for authenticated requests` (fake provider, logged-in
   fixture)
2. `Pass auth context through request handlers` (plumbing across the 20
   files plus matching test updates; no behaviour change)
3. `Add Google SSO login and callback` (OAuth flow, token validation,
   session, with tests; the security core, nothing enforced yet)
4. `Require authentication on protected routes` (the checks, with
   allowed/denied tests)
5. `Document Google SSO setup`

## Documentation

Docs go with the change that makes them true. After any commit, docs must not
describe something the code doesn't do (missing for a moment is fine; wrong
is not).

- **Comments and docstrings:** same commit as the code.
- **API and reference docs** (endpoints, config, flags): the commit that
  changes the API.
- **Guides and READMEs** covering a whole feature: their own commit at the end
  of the sequence, in the same pull or merge request.
- **Design docs and ADRs:** before the code, as the first commit or, better,
  in a pull or merge request agreed first.
- **Changelog:** follow the repo's convention.

If the reason behind code will matter to the next person editing it, put it in
a comment or the docs, not the commit message. Nobody runs `git log` before
changing a line.

## Messages

A commit is not an issue or a pull or merge request. Keep it short.

- **Subject:** imperative mood, ideally ≤ 50 characters, hard cap 72, no
  trailing period. Say what the commit does in plain words.
- **Body:** optional. Add one only when the *why* of the change isn't obvious
  from the subject and diff, and keep it to a few lines. Wrap at 72
  characters.
- Leave out what belongs in an issue or a pull or merge request: test plans,
  checklists, file-by-file walkthroughs, background essays, lists of
  alternatives.
- Plain language. No jargon a junior wouldn't know, no filler
  ("This commit...", "Various improvements").
- Follow the repo's existing convention if it has one
  (`git log --oneline -20`).

Good:

```
Retry payment webhook on 5xx responses

Provider returns 503 during its deploys and we were dropping
those events.
```

```
Pass auth context through request handlers

No behaviour change.
```

Too little: `fix stuff`, `wip`, `updates`.

Too much: a body with headings, a test plan, and a paragraph per file.
