---
name: kitted-code-review
version: "0.1.1"
description: "Use when the user asks to review code, review a diff, review changes, review a branch, review since a commit, or says 'code review'. Performs isolated, principle-driven code review across five dimensions (quality, testing, performance, security, architecture) plus spec compliance when a spec or issue is available. Don't use for MR workflow (pipeline checks, addressing comments) or for self-reviewing your own output mid-task."
source:
  type: gt
---

# Code Review

Coordinator skill that dispatches an isolated reviewer subagent to evaluate code changes. The reviewer never sees the author's session context, preventing anchoring bias.

## Workflow

### 1. Dispatch reviewer subagent

Do NOT read the diff, code files, standards, or spec yourself. The subagent does all of that. Your only job is to dispatch it and return its output.

The reviewer MUST run in a separate subagent so it cannot see the author's session context. Never perform the review inline. This isolation prevents anchoring bias.

Dispatch with model size `medium`.

**Claude Code**: Use the Agent tool with `subagent_type: "general-purpose"` and `model: "sonnet"`.
**Codex**: Spawn a subagent thread (e.g. "spawn a reviewer agent for this task").

Model sizes: `small` (fast, cheap), `medium` (balanced), `large` (strong reasoning). Use the coding agent's model of that tier. In Claude Code, `small` is `haiku`, `medium` is `sonnet`, and `large` is `opus`.

Pass the review scope from the user (if any) and the feature/branch context. The subagent determines everything else.

Replace `<code_review_dir>` in the prompt with the absolute path of this skill's directory, the one that holds this SKILL.md. The skill can be installed per project, per user, or as a plugin, so do not assume `.claude/skills/kitted-code-review/`. The subagent cannot find these files without the path.

```
You are a code reviewer. Your job is to evaluate code and return structured JSON findings.

Review scope: [user's request, e.g. "review the full diff", "review src/auth.ts", or default to branch diff vs main]

First, read these files in order:
1. <code_review_dir>/references/principles.md
2. <code_review_dir>/references/dimensions.md
3. <code_review_dir>/assets/output-schema.json

Then:
1. Get the diff: run git diff $(git merge-base HEAD main)...HEAD (or scope to specific files if requested).
2. Find standards files: check for CLAUDE.md, .claude/rules/*.md, CONTRIBUTING.md, AGENTS.md, docs/adr/, .editorconfig, eslint.config.*, biome.json, tsconfig.json. Read any that exist. Do not re-check the engineering rules in the kitted-guardrail-checks packs: invoke `kitted-guardrail-checks` separately (`phase:review mode:validate`) for those.
3. Find spec and plan: use the paths given in the review scope if any. Otherwise check specs/, docs/specs/ for a spec and docs/plans/ for a plan matching the branch name. If found, also check for missing requirements, scope creep, contradictions, and spec-scenario coverage (dimensions.md). Tag these findings with dimension "correctness".

Review the diff. Read surrounding code when you need context.
Return ONLY valid JSON matching the output schema. No markdown, no explanation outside the JSON.
```

**Standards check (optional).** If the caller passes a kitted-guardrail-checks values block (from `/kitted-guardrail-checks ... dispatch:caller`), the same reviewer also grades the standards, so the change is read once. Append this to the prompt above, followed by the values block:

```
Standards check: after the review, read <skill_dir>/assets/validate-prompt.md and follow it with the values below. It writes grade files under .kitted/runs/; that is the only place you may write. Add "standards": "<summary path or FAILED line>" to your JSON. Do not add the standards FAILs to "findings": the caller reads them from the summary.
```

The caller then runs `check.py grades` and reads the summary itself (kitted-guardrail-checks steps 9 to 11).

The subagent must have access to Bash, Read, Grep, and Glob tools.

### 2. Return output

This skill's output is the JSON in `assets/output-schema.json`. Callers parse it from your last message, so do these in order:

1. If the harness offers a findings tool (such as `ReportFindings`), call it first, or skip it.
2. End your turn with one message that holds only the reviewer's agent id on one line, then the subagent's JSON response verbatim in a ```json fence. Write nothing after the fence: no table, no summary, no prose. Do not modify the findings.

### 3. Re-review after fixes

When a caller asks for a re-review and passes the reviewer's agent id, send the follow-up to that same reviewer (Claude Code: `SendMessage` to its agent id; Codex: the same thread). Do not dispatch a new one: it already holds the principles, the dimensions, the spec, and the first diff, so the re-review costs only the new commits. Send:

```
Re-review <old head>..<new head> (git diff <old head>...<new head>). For each of your earlier findings, say whether it is fixed. Then review the new diff in full and report anything the fixes introduced. Return JSON in the same schema.
```

If the first round had a standards check with FAILs, add to the same message: `Then recheck the standards: follow validate-prompt.md again with recheck: true.`, followed by the values block with `recheck: true`.

The reviewer has still never seen the author's session, so isolation holds. Dispatch a fresh reviewer, as in step 1, only if the old one cannot be reached.

If the user asks follow-up questions about findings, answer from the JSON. If they ask to fix something, proceed with the fix (the review is complete at that point).

## Output Schema

The reviewer returns JSON matching `assets/output-schema.json`:

```json
{
  "summary": "1-2 sentence overview",
  "verdict": "APPROVE | REQUEST_CHANGES",
  "findings": [
    {
      "id": "kebab-case-id",
      "severity": "critical | important | nit",
      "dimension": "quality | testing | performance | security | architecture",
      "title": "Short title",
      "description": "What's wrong and why",
      "file": "path/to/file.ts",
      "line": 42,
      "remedy": "How to fix it"
    }
  ],
  "strengths": ["What's done well"]
}
```

## Verdict Rules

- Any `critical` finding: REQUEST_CHANGES
- Two or more `important` findings: REQUEST_CHANGES
- One `important` finding: reviewer judgment (does it compromise code health?)
- Only `nit` findings: APPROVE
- No findings: APPROVE

## Principles

The reviewer reads `references/principles.md` before starting. These principles shape every judgment call. The short version:

1. Approve when the change improves code health, even if imperfect
2. Ground findings in technical facts, not preferences
3. Skip what tooling already enforces
4. Propose a fix for every critical/important finding
5. Acknowledge what's done well

## Dimensions

The reviewer evaluates across five dimensions defined in `references/dimensions.md`:

1. **Correctness** (does it work as intended, spec compliance, acceptance criteria, edge cases, test quality)
2. **Quality** (readability, naming, code smells, control flow)
3. **Performance** (queries, loops, resources, scaling)
4. **Security** (input validation, secrets, auth, injection)
5. **Architecture** (patterns, boundaries, coupling, sizing)

## What This Skill Does Not Do

- MR workflow (pipeline checks, comment resolution) belongs to `review-mr`
- Self-review during development is not this skill's job
