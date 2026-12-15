---
name: kitted-skill-improvement
description: Assess the impact of a change and decide whether to improve a skill. Use for substantive corrections to drafts or accepted work, review findings that challenge how work was done, proposed or agreed changes to architecture or project conventions, verified discoveries worth reusing, and explicit skill improvement requests. Skip routine work under existing conventions.
---

# Improve skills from evidence

Assess the change as soon as it comes up, even in conversation before
a file exists. Distinguish a question from a correction and a proposal
from an agreed decision. Never infer approval from silence.

## Establish what changed

- **Correction or review.** Compare the original work, the requested or
  actual edit and the reason. Use the conversation, review or change
  history, including edits the user already made. Separate what the
  agent could have checked then from evidence that arrived later.
- **New decision or proposed practice.** Identify the assumption that
  changes and where the choice should apply. Look for gaps before
  planning or doing dependent work, even if nothing has failed yet.
- **Successful discovery.** Identify the non-obvious step that worked,
  the conditions it needs and how the result was verified. A plausible
  workaround still needs testing before recommending it for reuse.
- **Skill review.** Name the behaviour to improve and a realistic task
  that would expose the problem. Look for needless work and conflicts
  between instructions.

Read the relevant project instructions, skill descriptions, rules and
templates. For earlier work, compare the version actually used with
the installed copy and upstream source. Say what is unknown if the
version, selection or reason for an edit cannot be established.

## Trace the impact

Follow the changed assumption through the work that relies on it.
Check relevant architecture decision records (ADRs), tickets, code,
tests, docs and operating procedures. Identify what breaks, what can
stay as it is and what depends on a fix. Finding an affected file
does not expand permission to edit it.

When sequencing matters, identify the first workflow someone can use
and how to keep it usable after each merge. Flag changes that must ship
together and risks that deserve separate review. Explain how these
affect the scope of commits and pull or merge requests.

For example, a team proposes adopting Alembic. Check how to initialise
a new database, preserve existing data during upgrades and recover from
failure. Find out who runs the migrations. A plan that tests only empty
databases may expose a reusable gap. The choice of Alembic belongs to
that project. An ordinary migration under an established convention
needs no skill review by itself.

## Classify each finding separately

A new project decision can expose a separate gap in reusable guidance.
Classify the parts independently. If the evidence is incomplete, say so.

- **Decision change, new evidence or local preference.** Keep it with
  the project. A typo or one-off edit needs only a local correction.
- **Wrong or stale skill.** If the source already covers the case,
  correct the selection or refresh and verify the installation. Avoid
  duplicating the rule.
- **Execution error.** If the agent missed a clear applicable rule or
  failed to check available evidence, correct the work. Investigate why
  it was missed. Treat a demonstrated discovery problem separately.
- **Reusable gap.** Could an agent reasonably following the instructions
  with the same evidence still produce the wrong result? Show the
  missing, ambiguous or conflicting guidance and how the proposed change
  would help another project. One counterexample can be enough. Repeated
  mistakes alone do not establish a gap.
- **Verified improvement.** A successful technique can be worth sharing
  even if the earlier approach worked. Check that it helps elsewhere
  and adds something missing from the guidance.

For example, a backlog delays the first real integration behind a
simulator. If the planning guidance allowed a simulation to count as
a usable integration, clarify the rule. If the current source already
addresses this, check which version the agent followed before editing
anything.

## Choose the remedy

- If the right skill was hard to find, check what the agent saw when
  choosing. Improve the name or description that led it astray.
- If a required field is missing, check the template. If the procedure
  is unclear, simplify the instructions. Remove duplication and resolve
  conflicts before adding rules.
- For a rule with an exact pass or fail condition, consider enforcing
  it with a test, linter or CI check. Look for an existing check first.
- Prefer the existing skill that owns the behaviour. Propose a new one
  only for a reusable workflow with no suitable home. Keep secrets and
  private examples out of shared guidance.

Briefly explain the finding, evidence, impact and proposed action,
including why a skill can stay unchanged. Flag any reversal of an
existing rule. Permission to fix an output does not by itself authorise
editing a shared skill.

## Verify and apply in order

For a confirmed gap, improve the skill before correcting work that
depends on the fix. Continue independent work. An optional improvement
does not block a working approach. If no skill change is needed,
proceed with the authorised project work.

1. Locate the source of the skill. When authorised, prepare the smallest
   reusable change there and follow its normal review process.
2. Check discovery. Compare a request that should select the skill with
   a similar one outside its scope. Supplying the skill directly cannot
   show whether an agent would have found it.
3. Check behaviour. State the expected result before comparing current
   and proposed guidance on the same task. Include a contrasting case
   whose outcome should stay the same. Report whether you reasoned
   through examples, observed an independent run or compared actual runs
   of both versions. Say what remains untested.
4. Once the approved revision is available, refresh the project's copy
   through its usual installation process. Verify the new instructions
   and any version or lock metadata. After a rename, check for stale
   copies under the old name. Never silently patch a vendored copy or
   present a pending change as installed.
5. Revisit dependent work using the verified guidance. Preserve user
   edits, revise drafts in place and preserve accepted decision history.
   Check affected workflows, tests and docs. Never rewrite published
   history to fix a past mistake.

If the source, approval or installation is unavailable, explain the
blocker and propose the patch. Leave the dependent correction pending
unless the user authorises a local fix first. Never undo a user's fix
to enforce this order or delay an urgent safety correction.
