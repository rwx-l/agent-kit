---
name: kitted-adr
description: Write, review and supersede architecture decision records (ADRs) in a repository. Use when deciding whether a design choice warrants an ADR, tracing why a choice was made or checking whether a proposed change conflicts with an earlier decision.
---

# Architecture decision records

Keep one decision per record. A future contributor should understand why
the choice made sense at the time and what would justify changing it.

## Decide what belongs

1. Search the repo's decision records for the problem, the proposed
   solution and other names for both. Follow links to replacements. Read
   the relevant discussion or change if the reason is unclear.
2. Reuse an existing record if it covers the choice. Flag conflicts with
   an accepted decision and explain what would have to change.
3. Write a record when the choice constrains future work across the
   system or would be costly to reverse. For a local, easily changed
   detail, keep the reason with the code.

Keep delivery order, prerequisites and acceptance checks in tickets.
Keep setup steps and tool versions in project docs and configuration.
Leave skill selection to skill descriptions. If every installed skill
changed tomorrow, the decision should still make sense.

For example, choosing Python for the host affects future integrations.
Record why it was chosen. A minimum version inherited from a setup
guide belongs in project metadata. If a compatibility constraint drove
the choice, explain that constraint.

## Write or review a record

- Follow the repo's location, numbering, template and status conventions.
  For a new collection, use `docs/adr/0001-short-title.md` and the
  [template](assets/adr.md). Take the next unused number after the
  highest existing one. Replace the sample title and prompts.
- State the problem and the constraints that influenced the choice.
  Separate known facts from assumptions. Cite the source of the decision
  when available. Say when the reason is unknown. Never invent
  alternatives, tests or agreement.
- Explain why the choice fits, which alternatives were considered and
  what the project gives up. Include any known conditions for revisiting it.
- Check each sentence against the evidence for that decision. For example,
  approval for operator control of a service says nothing about whether
  to build a simulator before connecting the service.

## Preserve the history

- Start with **Proposed** when agreement is unclear. Revise a draft in
  place. Mark **Accepted** only for the choice the user explicitly made
  or the project approved through its decision process. An agent's
  recommendation alone stays proposed.
- Mark a declined proposal **Rejected** and keep the reason. A pending or
  rejected proposal leaves the current decision in force.
- To change an accepted decision, write a new record that links to the
  old one and explains what changed. Once the replacement is accepted,
  mark the old record **Superseded** and link it to the new one. Preserve
  the old reasoning and check that both links resolve.
