---
name: kitted-write-issue
version: "0.1.1"
description: "Use when the user says 'file tech debt', 'track this for later', 'create an issue', 'file a feature request', 'create issues from the design', or when cleaning up before a PR/MR. Creates issues (GitHub or GitLab) for tech debt, feature requests, bugs, improvements, documentation gaps, or planned features from an accepted RFC, adds TODO(#issue-number) comments in code for deferred work, and labels them for backlog triage. Don't use when the issue is blocking current work (fix it now) or already tracked."
source:
  type: gt
---

# Write Issue

Read [platform detection](../kitted-project-resources/references/platform.md) to detect whether this repo uses GitHub or GitLab. Use the matching CLI (`gh` or `glab`) and terminology throughout.

## Overview

Convert work items into tracked issues. Handles tech debt, feature requests, bugs, improvements, documentation gaps, and planned features from a design. Deferred work also gets a code-level TODO comment. Prevents work from living only in chat history or handoff notes.

## When to Use

- Implementation surfaced issues outside current scope
- User says "file tech debt", "track this for later", or "create an issue"
- User wants to request a feature or log an idea for later
- Cleaning up before a PR/MR
- After PR/MR is created and CI is green
- A design RFC merged and the user wants an issue per part to build

## When NOT to Use

- Issue is blocking current work (fix it now, don't defer)
- Issue is already tracked
- Simple TODO that will be done this session (just do it)

## Labels

Every issue gets exactly two labels: one **category** label and one **priority** label. A `feature` issue also gets one `phase::<name>` label.

### Category labels

Pick the one that best describes the issue:

| Label           | Use when                                                                         |
| --------------- | -------------------------------------------------------------------------------- |
| `tech-debt`     | Code works but is fragile, duplicated, hard to maintain, or violates conventions |
| `bug`           | Broken behavior that is not blocking the current task                            |
| `improvement`   | Existing feature works but could be better (performance, UX, DX)                 |
| `feature`       | Planned work that builds part of an accepted RFC or ADR                          |
| `enhancement`   | New capability that is out of scope for the current task                         |
| `documentation` | Missing or outdated docs, READMEs, ADRs, inline comments                         |

If none fit, use `tech-debt` as the default.

### Priority labels

Estimate impact if the issue is never fixed. These are the same scoped labels the automated triage flow applies, so a maintainer or the triage bot can change them later.

| Label          | Meaning                                                                           |
| -------------- | --------------------------------------------------------------------------------- |
| `priority::P1` | Will cause bugs or incidents if left unfixed. Major feature broken, no workaround |
| `priority::P2` | Slows down development or degrades quality over time. A bug with a workaround     |
| `priority::P3` | Cosmetic or minor, no real risk                                                   |

If the project does not have priority labels, create them:

**GH:**

```bash
gh label create "priority::P1" --color "dc143c"
gh label create "priority::P2" --color "ff8c00"
gh label create "priority::P3" --color "428bca"
```

**GL:**

```bash
glab label create --name "priority::P1" --color "#dc143c"
glab label create --name "priority::P2" --color "#ff8c00"
glab label create --name "priority::P3" --color "#428bca"
```

If label creation fails (permissions), skip priority and note it in the issue body. Do not create `severity::` labels. They duplicate `priority::`.

## Workflow

### Step 1: Gather deferred items

Sources: items discovered during implementation that are out of scope, patterns flagged in code review, known issues the user wants to defer, feature ideas, and improvement requests.

For `feature` issues, the source is an accepted, hand-written RFC (or a Feature's ADRs). One issue per row of its Roadmap table:

1. **No table?** Propose one: one row per large feature, in build order, with Phase, Depends on (real dependencies only, not build order), Blocked on, RFC sections, and Decisions. Confirm it with `AskUserQuestion`. Do not write it into the RFC: a merged RFC is frozen. Do not split rows into tasks here — that's a separate planning step.
2. **Pick rows** with `AskUserQuestion`, all rows first. File only those.
3. **Links.** Per row, find the ADRs for its Decisions and the Open question it is Blocked on. If the RFC is not on the default branch yet, warn that links break until it merges, and ask before filing.

### Step 2: Create issues

Pick the template based on the category label:

| Category      | Template                             |
| ------------- | ------------------------------------ |
| `feature`     | `assets/feature-template.md`         |
| `enhancement` | `assets/feature-request-template.md` |
| `bug`         | `assets/bug-report-template.md`      |
| All others    | `assets/issue-template.md`           |

Read the template relative to this skill. Fill in all placeholders. For each item:

**GH:**

```bash
gh issue create \
  --title "[category]: [short description]" \
  --body "$(cat <<'EOF'
[filled template content]
EOF
)" \
  --label "[category]" \
  --label "[priority]"
```

**GL:**

```bash
glab issue create \
  --title "[category]: [short description]" \
  --description "$(cat <<'EOF'
[filled template content]
EOF
)" \
  --label "[category]" \
  --label "[priority]"
```

Title prefix must match the category label (e.g. `tech-debt:`, `bug:`, `enhancement:`, `feature:`). File `feature` issues in Roadmap order so each can link the issues it depends on. Add a `phase::<name>` label from the row's Phase (create it if missing). Scope lists what the RFC assigns to this row. Out of scope lists what it assigns to other rows, with their issue links. Add nothing the RFC does not name.

### Step 3: Add TODO comments in code

Skip this step for `feature` issues: the code does not exist yet, and the issue links the design instead.

For each other issue created, add a TODO at the relevant location:

```typescript
// TODO(#142): Extract shared validation logic between registration and login
```

Format: `TODO(#<issue-number>): <one-line description>`

A TODO without an issue number is noise. An issue without a code TODO is forgotten. Both must exist together.

### Step 4: Verify linkage

```bash
grep -rn "TODO(#" src/ --include="*.ts" --include="*.tsx" --include="*.py" --include="*.go"
```

Every TODO must reference a real issue number. Every issue filed this step, except `feature` issues, must have a corresponding TODO in code.

## Examples

**Tech debt:**

```
| warning | N+1 query | src/db/posts.ts:23 | Loads author per post in loop | AC-7 |
```

Creates:

- issue #142: "tech-debt: N+1 query in posts DAO loads author per post in loop" with labels `tech-debt`, `priority::P2`
- Code comment at `src/db/posts.ts:23`: `// TODO(#142): Batch author loading to fix N+1`

**Planned feature:**
The notification service RFC merged. Its Roadmap has F1 "message store" and F2 "email channel worker" (MVP, depends on F1, decisions D2 and D3). The user picks both.
Creates:

- issue #144: "feature: message store" with labels `feature`, `priority::P2`, `phase::mvp`
- issue #145: "feature: email channel worker" with labels `feature`, `priority::P2`, `phase::mvp`. It depends on #144, links `docs/rfcs/2026-09-30-notification-service.md#components` and the ADRs for D2 and D3, and lists the SMS channel as out of scope
- No code TODO: the code does not exist yet

**Feature request:**
User says "we should add bulk export for reports later."
Creates:

- issue #143: "enhancement: bulk export for reports" with labels `enhancement`, `priority::P3`
- Code comment at `src/reports/controller.ts:10`: `// TODO(#143): Add bulk export endpoint`

## Exit Criteria

1. All deferred items have issues with a category label and a priority label
2. Each issue except `feature` has a corresponding `TODO(#N)` comment in code. Each `feature` issue maps to one Roadmap row, links its RFC sections and ADRs, and has a `phase::` label
3. No orphan TODOs (every TODO references a real issue)
4. Issues include location, context, impact, and suggested fix

## Common Mistakes

| Mistake                                 | Fix                                                                                        |
| --------------------------------------- | ------------------------------------------------------------------------------------------ |
| Filing issues without code TODOs        | Grep for the issue number in code. If missing, add the TODO.                               |
| Vague issue descriptions ("fix later")  | Include location, impact, and suggested approach.                                          |
| Filing blocking issues as deferred work | If it's blocking, fix it now. Filed issues are explicitly deferred.                        |
| TODOs without issue numbers             | `// TODO: fix this` is noise. Always `TODO(#N)`.                                           |
| Missing priority label                  | Every issue needs both a category and priority label. Default to `priority::P2` if unsure. |
