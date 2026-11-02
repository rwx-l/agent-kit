---
name: kitted-harness-plan
version: "0.1.2"
description: "Use when a feature or change needs scoping, a spec, or an implementation plan before code is written: requirements are vague, a spec exists and needs tasks, the work feels too large to start, or the user says 'brainstorm', 'scope this', 'what should be built', 'plan this', 'break it down', or 'make a plan'. Don't use for a single-file fix with obvious scope, or for feasibility spikes that produce no plan."

source:
  type: composite
  inspirations:
    - name: interview-me
      url: https://github.com/addyosmani/agent-skills/tree/main/skills/interview-me
      license: MIT
      what: Hypothesis first, one decision question at a time, explicit confirmation
    - name: spec-driven-development
      url: https://github.com/addyosmani/agent-skills/tree/main/skills/spec-driven-development
      license: MIT
      what: Surface assumptions, reframe vague requirements as testable conditions
    - name: planning-and-task-breakdown
      url: https://github.com/addyosmani/agent-skills/tree/main/skills/planning-and-task-breakdown
      license: MIT
      what: Vertical slicing, never overwrite an unfinished plan
    - name: to-spec
      url: https://github.com/mattpocock/skills/tree/main/skills/engineering/to-spec
      license: MIT
      what: Seam identification, out-of-scope section
    - name: impeccable layout
      url: https://github.com/pbakaus/impeccable/blob/main/skill/reference/layout.md
      license: Apache-2.0
      what: Spatial thesis before building a screen (task path, what belongs together, what leads, density, adaptation)
    - name: prototype
      url: https://github.com/emilkowalski/skills/tree/main/skills/prototype
      license: MIT
      what: Optional working layout variants when a screen's composition is an open choice
---

# Plan

Turn a request into a confirmed spec and a short plan. The spec says what must be true. The plan says how to get there. Keep both as short as the change allows.

## Output files

- **Spec:** `docs/specs/YYYY-MM-DD-<feature>.md` (date from `date +%F`), in the format of `assets/spec-template.md`.
- **Plan:** `docs/plans/YYYY-MM-DD-<feature>.md`, in the format of `assets/plan-template.md`.

If the project already keeps specs or plans somewhere else, use its location and naming instead.

## Scope first

An explanation receives an explanation. A clear comment-only or small authorized
edit does not require this feature-planning workflow. A requested amendment spec
is itself authorized; deliver it without a second permission gate. Reuse existing
authorization and ask only about unresolved material decisions.

## 1. Read before you ask

1. Read the request, any spec the user names, the project's domain terms if it records them, and the code the change touches. Then load the other docs the change needs: the architecture doc if the change adds a module, route, or data flow, and only the decision records and learnings that match the area.
2. If a plan for this feature exists with unchecked tasks for different work, stop and ask. Another session may be building it. If it is the same work, update it in place.
3. If the request covers several independent subsystems, say so and plan the first one only.

For Auth/DB work, read relevant sections of [Auth/DB design](../kitted-project-resources/specs/auth-db-design-spec.md) and the adopted project profile. Reuse decisions in chat, code and project docs; record only unresolved choices.

Facts are yours to find. Decisions are the user's. Do not ask a question the code can answer.

**Workspace guard.** Before you write a file: if you are on the default branch, `git fetch` and create a worktree from `origin/<default-branch>` (local if the fetch fails; say so) on a `<type>/<short-name>` branch, and enter it.

## 2. Settle intent

Write your current understanding:

```
INTENT:
- Outcome:      <one line>
- User:         <who benefits>
- Success:      <how we know it worked>
- Constraint:   <the binding limit>
- Out of scope: <what we are not doing>
ASSUMPTIONS:
1. <assumption>
```

Then:

- **Supervised:** if a real decision is open (scope, trade-off, business rule), ask it with `AskUserQuestion`, one question per call, your recommendation first. Stop asking when you can predict the user's answers. The user confirms the result on the written spec in step 3.
- **Auto, or the user said not to ask:** decide each open question yourself, and record each one as an assumption.

If the request is vague ("make it faster"), turn it into a testable target ("p95 < 200 ms on /search") before you go on.

**Load targets.** A latency, throughput, or concurrent-user target needs a load test. Plan one only if the repo already has a load-test suite. If it does not, do not build one: record the target as an untested assumption, and in supervised mode raise it at the spec gate. Correctness under concurrency, such as two parallel bookings for one slot, is not a load target: it always gets a parallel-request test in the normal suite.

**Storyboard trigger.** If the feature has a UI and the user moves through more than one screen archetype (see [app-surfaces-spec.md](../kitted-project-resources/specs/app-surfaces-spec.md) §"Choosing an archetype") to complete it, or the path branches on an error, empty, or permission state that isn't obvious from a single screen, draw the flow before writing the spec. Skip this for a single-screen change, a backend-only change, or a change that only edits an existing screen without adding a path through it.

- One box per archetype instance the user sees (not per component); one arrow per decision or system event that moves them forward (not per click, not per field). Name each box's archetype by section (`§2 Settings`, `§4 Auth`, …).
- Draw the happy path first (the straight line of boxes with no branching) — that part has no open decision, so just show it, don't ask about it.
- Then walk the happy path box by box. At each box, if an error, empty, or permission-denied state exists and isn't the obvious single option, that's an open decision: resolve it the same way step 2 resolves scope decisions.
  - **Supervised:** ask it with `AskUserQuestion`, one branch per call, your recommendation first ("if the invite link is already used, I'd show an expired-link state with a re-request action — agree, or did you want something else?"). Stop asking at a box once you can predict the answer; move to the next box. Don't batch every branch into one call — each is its own decision and the user may want to redirect one without re-deciding the rest.
  - **Auto, or the user said not to ask:** decide each branch yourself and record it as an assumption, same as step 2.
  - A box with no real branch (the only sane error state is "show the error and let them retry") isn't a decision — draw it and move on without asking.
- Target 5–15 boxes. Fewer than 4 means the feature didn't need a storyboard — drop it and cite the single archetype instead. More than ~20 means the feature is two flows; split it and plan the first one (step 1.3 already covers this for subsystems — treat a flow this large the same way).
- Write the finished flow as a `## Flow` section in the spec: a short ASCII box-and-arrow diagram plus one line per box naming the archetype and the transition into it. This is the artifact that review cites; don't let it drift into a separate undocumented diagram.
- **Supervised:** the branch decisions were already confirmed box by box above, so the spec gate just shows the assembled diagram for a final look, not a re-litigation. **Auto:** include it and continue.
- If the flow is large or tangled enough that box-by-box questions aren't converging (the user keeps redirecting, or branches interact across boxes), stop and suggest `kitted-plan-interview` on the flow instead of continuing to ask one-off questions here.

**Screen composition trigger.** The storyboard covers the path between screens. This covers the space inside one screen. Do it for each screen the change adds, and for each existing screen where the change adds a region, a list, or a panel. Do it even for a single-screen change. Skip it for a backend-only change, or a change to copy or styling only.

Tests prove that the information is on the screen. They do not prove that the screen makes the user's job easy. A long stack of mostly empty cards and a three-column workspace both pass "shows every target and version". This step makes the difference a requirement.

1. Name the screen's archetype from [app-surfaces-spec.md](../kitted-project-resources/specs/app-surfaces-spec.md) §"Choosing an archetype", and read that section's composition.
2. Write the spatial thesis, one line each:
   - **Task:** the comparison or decision the user makes on this screen ("pick a source, then compare its targets and versions").
   - **Together:** what must be visible at the same time to do the task without scrolling or navigating away.
   - **Leads:** which region leads and which support it.
   - **Scrolls:** which regions scroll on their own, and what stays fixed (headers, the selected item, filters).
   - **Viewport:** the desktop viewport the requirement is for (the project's stated one, else 1440×900), and what changes at compact width.
3. Sketch the screen in ASCII at that viewport, with representative data: real field names, realistic counts (a list of 3 hides the problem a list of 80 shows), and the longest realistic values. One sketch per screen, not per state.
4. If the composition is a real open choice (two archetypes fit, or you cannot predict which layout the user wants):
   - **Supervised:** ask with `AskUserQuestion`, your recommendation first, with each sketch in the option preview. If the `prototype` skill is installed and the choice depends on how it feels with real data, offer to run it on the screen's main region instead; the chosen variant becomes the sketch.
   - **Auto, or the user said not to ask:** take the archetype's composition, and record the choice as an assumption.
5. Write a `## Screens` section in the spec: per screen, the archetype, the thesis lines, and the sketch. Then add one composition REQ per screen, with a Given/When/Then that names the viewport, the data size, and what stays visible. For example:

   > **Given** a 1440×900 viewport and a source with 40 targets of 6 versions each
   > **When** the user selects the source
   > **Then** the source list, the target list, and the selected target's versions are visible together; each list scrolls inside its own region; the selected source stays visible while the user scrolls the targets

## 3. Write the spec

For touched Auth/DB surfaces, include selector validation boundaries, field purpose, enforcement/lifecycle owners and consequential constraints in the existing spec. Do not add a separate questionnaire or per-field document.

If a spec already exists, check it against the INTENT, add what is missing, and keep its date. Otherwise, write the spec. Read the template first.

**Preserve existing content.** Never drop or rewrite an existing `REQ-N`/`KEEP-N`, Constraint, Out-of-scope line, or Assumption to make room for new ones — extend the document instead. If the new INTENT genuinely conflicts with one (not just adds to it), flag the conflict and ask the user before removing or changing it; do not resolve it silently. At the spec gate, call out any requirement you did remove or materially reword so the user can object before it's gone.

- Give each requirement a `REQ-N` id and at least one Given/When/Then. Error and boundary cases get their own scenario.
- For a bug fix or a change to existing behaviour, add `KEEP-N` scenarios for what must not change.
- Copy the INTENT lines into Objective, Requirements, Constraints, and Out of scope. Copy the assumptions into Assumptions.
- Keep visual styling out of the spec: colours, fonts, spacing values, component libraries. What must be visible together, and what scrolls, is a requirement, not styling: it goes in `## Screens` and its REQ. Use ASD-STE100 Simplified Technical English.

**Spec gate.** The spec is the contract that the plan, the tests, and the review build on, so settle it before you plan.

- **Supervised:** show the full spec and its path, and ask "Spec ready. Does it look right? If so, I will write the plan next." Do not start the plan until the user confirms. If they refine, update the spec and ask again. "Whatever you think" or "sounds good" is not a confirmation: ask what they would change, or offer two concrete options.
- **Auto:** say "Spec written to <path>." and continue.

## 4. Write the plan

Write the plan in two passes: a draft, then the standards.

**4a. Draft.** Write the plan. Read the template first.

- Slice vertically: each task delivers one working path (schema, logic, route, UI), not one layer.
- Size each task: S is 1-2 files, M is 3-5 files. A task with more than 5 files or more than about 8 **Done when** items is L: split it. Shared setup that several slices need (a test database in CI, test env loading, seed data) is its own S task before the first slice that needs it.
- Each task has a **What** paragraph (what works after it, and how), the REQ ids it covers, the tasks it depends on, the files it changes, its size, its **Done when** items, and a **Verify** command scoped to the task. Write one item per Given/When/Then: the REQ id, then its behavior test, or named accuracy/coverage inspection and relevant lint for documentation-only criteria. Add items for the edge cases that apply (empty, zero, negative, maximum, malformed, missing or wrong role), and a parallel-request test where the spec forbids duplicates or conflicts. Implement builds exactly these items, so anything left out is not built.
- For a REQ with a load target, and only when the repo has a load-test suite, add a `Load: REQ-N` task. Its **Done when** item names the script in the existing suite and the threshold from the spec.
- After a task that changes what users or clients see, add `E2e: REQ-N` tasks so each critical path has at least one e2e test: the flows users depend on, and the failures they must see. Cover edge cases and error inputs with unit and route tests instead.
- For a composition REQ, the task that first renders the screen gets two **Done when** items: an e2e test that sets the REQ's viewport and data, and asserts that the elements in **Together** are in the viewport at once (Playwright `toBeInViewport()`) and that each long list scrolls inside its region, not the page; and `REQ-N screen matches the ## Screens sketch (screenshot check)`, which implement checks by eye. Order that task before any task that repeats the screen's pattern, so a wrong layout is caught once and not copied.
- An end-to-end test asserts only what the spec fixes and matches other wording loosely. Every other test asserts the exact result, including the error kind on an error path: `a member cannot approve (403, kind forbidden)`, not `(403)`.
- Keep `## Approach` to 5 sentences.
- Under `## Decisions`, record only choices with a real alternative that the spec does not settle, one line each: the decision, the reason, and the cost if it is wrong. If an ADR covers a decision, link the ADR and write nothing more. Implementation details (a library call, a helper's location, a validation function) go in the task's **What**.

**4b. Standards.** Invoke `/kitted-guardrail-checks phase:plan mode:inject scope:<plan path>`. The draft names the files and the design choices (session type, background jobs, new routes), so triage can match the rules they bring in. Then:

- Add each MUST rule it returns as a **Done when** item on the task it affects, with its id: `- [ ] New routes are closed by default [AUTH-005]`.
- Put SHOULD rules in the task as notes, with the id.
- Cite a rule only on the task whose code it constrains. Leave out rules that apply to the whole change (the suite passes, every behavioral scenario has a test and documentation criteria have inspection/lint evidence, code lives in its domain folder): review grades those anyway. Review grades every cited id.
- If a rule changes the design (for example, it needs a shared auth guard or an expand-contract migration), change the tasks to match, and record why under `## Decisions`.

**4c. Decisions.** Invoke `/kitted-write-adr` once with all the decisions, including any added in 4b. It applies its own tests and writes ADRs only for the ones that need one.

**Self-check before you hand off:**

1. Every REQ and KEEP has a task.
2. Every task serves a REQ or KEEP. Remove the rest.
3. Names, types, and paths match across tasks.
4. An implementer can start without asking a question.
5. The tasks are vertical. Each task except the first can be shown working on its own, through the UI or the API. A plan whose tasks are "schema", "logic", "API", "page" is layered: regroup it by user-visible path.
6. No task is size L, and each **Depends on** names only earlier tasks.
7. Each screen the change adds or reshapes has a `## Screens` entry, a composition REQ, and a task with its viewport test and screenshot check.

## 5. Gate

Show the plan path, the task list, and the decisions.

- **Supervised:** ask "Plan ready. Does it look right? If so, I will start implementing." If the user refines, update the plan and ask again. If the change affects a requirement, update the spec too and show what changed.
- **Auto:** say "Plan written to <path>. Proceeding." and stop.
