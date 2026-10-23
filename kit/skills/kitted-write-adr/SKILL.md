---
name: kitted-write-adr
version: "0.1.1"
description: "Use when the user says 'record this decision', 'why did we pick X', or 'write an ADR'. When offering unprompted, all three must hold: the decision is hard to reverse, surprising without context, and the result of a real trade-off. Don't use for standard practices, obvious choices, or minor library picks."

source:
  type: open-source
  url: https://github.com/affaan-m/ECC.git
  license: MIT
---

# ADR Writer

## Overview

Captures architectural decisions as structured ADR documents. Decisions that were contested, non-obvious, or constrain future work get recorded so future developers and agents understand why.

## When to Use

- User explicitly asks to record a decision
- User asks "why did we choose X?" (lookup existing ADRs)

When offering to create an ADR (not explicitly requested), all three must be true:

1. **Hard to reverse:** the cost of changing your mind later is meaningful.
2. **Surprising without context:** a future reader will wonder "why did they do it this way?"
3. **The result of a real trade-off:** there were genuine alternatives and you picked one for specific reasons.

Do NOT write ADRs for:

- Standard practices (health checks, logging format)
- Obvious choices with no real alternatives
- Minor library choices that do not affect architecture

## ADR Format

Keep ADRs short. Most should be 50 to 100 lines.

```markdown
# ADR NNN: [Short title]

## Status

Accepted | Trial | Superseded by ADR-NNN

## Context

What problem are we solving? What constraints do we have?
Be specific. "TypeORM types were wrong at runtime" not "we needed a robust ORM."

## Decision

One sentence. What did we pick?

## Why

The real reasons. Valid examples:

- "It was popular and we found lots of examples"
- "The team already knew it"
- "The alternative was not v1.0 yet"
- "Legal required it for compliance"

## Alternatives Considered

| Alternative | Why rejected      |
| ----------- | ----------------- |
| [Option B]  | [Specific reason] |
| [Option C]  | [Specific reason] |

## Trade-offs

What is annoying about this choice? Be honest.

## References

Only if actually useful. Skip generic docs links.
```

## Workflow

1. Detect decision moment (explicit or implicit). When a workflow skill passes a list of decisions, apply the three tests above to each one, write ADRs only for those that pass, and report the rest in one line each with the test they failed.
2. Draft ADR using format above
3. Present draft to user for approval before writing. When a workflow skill passed the decisions, or in an autonomous run, write the ADR without asking and list it in the summary: the user reviews it in the MR.
4. Create file in `docs/adr/` with next sequential number (e.g., `docs/adr/0003-chose-prisma.md`)
5. Update `docs/adr/README.md` index with one-line entry

## Numbering

```bash
last=$(ls docs/adr 2>/dev/null | sed -n 's/^\([0-9][0-9]*\)-.*/\1/p' | sort -n | tail -1)
printf '%04d\n' $(( 10#${last:-0} + 1 ))
```

This prints the next number, zero-padded to 4 digits (e.g. `0002`). It reads only the leading number of each filename, so digits in a title (e.g. `node22`) do not count. If `docs/adr/` does not exist, create it. If `docs/adr/README.md` does not exist, create it with the index format below and list any existing ADRs.

## README.md Index Format

```markdown
# Architecture Decision Records

| ADR                            | Title                      | Status   | Date       |
| ------------------------------ | -------------------------- | -------- | ---------- |
| [0001](0001-use-app-router.md) | Use Next.js App Router     | Accepted | 2026-05-15 |
| [0002](0002-chose-prisma.md)   | Choose Prisma over Drizzle | Accepted | 2026-05-20 |
```

## Quality Standards

Follow ASD-STE100 Simplified Technical English: active voice, approved words where practical, prefer short sentences, one idea per sentence.

- Be specific: "Use Prisma ORM" not "use an ORM"
- Explain WHY with mechanisms, not assertions
- Include rejected alternatives with honest reasons
- Acknowledge trade-offs (what is annoying about this choice)
- Keep concise (2 minute read max)
- No marketing language ("robust", "comprehensive", "excellent")
- Real trade-offs are lopsided. Do not artificially balance pros and cons.

## Lookup

When user asks "why did we choose X?":

1. Search `docs/adr/` for relevant files
2. Present the decision context and rationale
3. Note if status is still Accepted or has been Superseded

## Exit Criteria

1. ADR file exists in `docs/adr/` with correct sequential number
2. README.md index updated with new entry
3. Human approved the ADR content before file was written
4. ADR follows format (all sections present, no marketing language, alternatives listed)

## Common Mistakes

- Writing ADRs for obvious decisions nobody will question
- Using vague reasons ("better developer experience" without saying how)
- Forgetting to list alternatives considered
- Not updating README.md index after creating the file
- Marking decisions as Accepted before human approves
- Asserting qualities without explaining mechanisms (say HOW, not just THAT)
