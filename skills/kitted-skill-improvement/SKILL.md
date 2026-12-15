---
name: kitted-skill-improvement
description: Diagnose substantive corrections to any skill-guided work, including code, tests, commits, tickets, ADRs, documentation and reviews. Use when a user requests a revision, rejects part of an earlier output or reviews a substantive edit, to decide whether the producing skill needs improvement before correcting the output.
---

# Learn from corrections

A correction may expose a reusable problem in how work is produced, or
it may simply reflect a new decision. Fix the cause, not just the output.
Do not change a shared skill merely because a user edited something.

## Compare before changing anything

For each substantive correction, read the original output (whether a
proposal or already accepted work), the requested or actual edit, and
the reason for it. Use the review, conversation or git diff and history
as available. Routine state updates, such as closing a completed ticket,
do not need this investigation.

Find the instructions that applied when the original was produced.
Inspect the actual skill version, its description, template and relevant
project instructions. Do not assume today's version was used. Check the
installed copy and source revision if available. If no skill covered the
work, consider whether reusable guidance is missing; propose a new skill
only when no existing skill is an appropriate home for it.

Separate what the agent knew or could reasonably have checked at the
time from what became known later. If the original instructions or
reason for the edit are missing, say what is unknown.

## Classify the correction

- **Decision change or new information.** The goal, preference,
  constraint or evidence changed, or was not available to the original
  agent. Update the affected project work, not the shared skill, unless a
  separate gap is demonstrated.
- **Skill gap.** The instructions are missing, ambiguous, contradictory
  or too weak to guide an agent towards the correct outcome using the
  information available at the time. A general rule or template change
  would help in other projects.
- **Execution error.** The applicable instructions already required
  the correct behaviour. Correct the output. Check why the rule was
  missed, including whether relevant evidence was available but not
  checked. Do not add another copy of the rule. Treat a demonstrated
  discovery or usability problem as a separate skill gap.
- **Skill version or selection problem.** The relevant rule exists but
  the wrong skill or an older version was used. Fix the selection or
  installed version. Do not add a rule already present upstream.
- **Editorial or project-specific correction.** A typo, local naming
  convention or preference does not warrant a shared rule. Record
  lasting project-specific constraints in the appropriate project file.

An edit can have more than one cause. Classify its parts separately.
If evidence is insufficient, report uncertainty rather than guessing.

## Decide whether to improve a skill

For a suspected skill gap, ask: could an agent reasonably following the
original skill, with the same request, evidence and constraints, still
have made the mistake?

If so, identify the missing or conflicting instruction and show how
a revised instruction would prevent the mistake. Check that it applies
beyond the current project and does not duplicate an existing rule.
One clear counterexample can establish a gap; repeated mistakes alone
do not prove one.

Tell the user the classification, the evidence and the proposed action.
When the skill already covers the case, explain why no skill edit is
needed.

## Fix a confirmed gap first

1. Identify the owning skill and its source, not just its installed copy.
   Put the smallest reusable correction in the appropriate instruction,
   description or template. Keep project decisions out of shared skills.
2. With authority to change the source, prepare the skill update through
   its normal review and approval process. Permission to correct an
   output does not by itself authorise changes to a shared skill. Check
   the original case and at least one contrasting case where the new rule
   should not change the outcome. Report which checks were actually
   performed.
3. Once approved, update the installed skill through the project's usual
   installation mechanism and verify that the revised instructions and
   any required version or lock metadata are present. Do not silently
   edit a vendored copy or claim a pending source change is installed.
4. Revisit the affected output using the revised skill. Preserve the
   user's intended changes and check related work for inconsistencies
   introduced by the correction.

If the source, approval or installation is unavailable, explain the
blocker and propose the skill patch. Leave the dependent agent-authored
correction pending unless the user authorises a local fix first. Never
revert a correction the user has already made just to enforce this order.
Do not delay an urgent safety correction for a skill review.

For other classifications, correct the output without waiting for an
unnecessary skill change. Follow the project's existing review and
history rules: revise drafts, preserve accepted decision history when
the decision itself changes, and keep tests and docs consistent with
code corrections. For a correction that cannot be applied safely to
past work, apply the lesson to future work instead. Do not disguise a
new decision as an editorial fix.

## Examples, not templates

- A draft ticket puts a real integration behind optional infrastructure.
  If the original instructions failed to require a usable first workflow,
  improve that rule. If they already required it, fix the backlog and
  investigate why the rule was missed.
- The user replaces a previously approved implementation language.
  That is a decision change, not evidence that the ADR skill is wrong.
- An ADR binds the project to a particular installed skill. If the
  original skill did not distinguish architectural decisions from
  development guidance, add that distinction before revising the ADR.
- A code review identifies a missing error path. If the coding skill
  already requires that path to be handled, fix the code and add a
  regression test rather than repeating the rule in the shared skill.
- A commit combines unrelated changes. If the commit skill already
  requires separate commits, follow it for unpushed work and improve
  future commits. Do not rewrite published history to correct a review
  comment. If the skill instead conflates unrelated changes with a
  coherent feature, clarify the distinction in the skill first.
