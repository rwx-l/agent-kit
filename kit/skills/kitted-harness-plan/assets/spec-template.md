# <Feature Name>

## Objective
- Outcome: <one line>
- User:    <who benefits>
- Why now: <what changed>

## Requirements
- Success: <how we know it worked>

### REQ-1: <Short title>

<One or two sentences.>

**Given** <precondition>
**When** <action>
**Then** <observable outcome: status code, response shape, UI state, or side effect>

<One Given/When/Then per scenario, including each error and boundary case.>

### REQ-2: <Short title>
...

### KEEP-1: <Behaviour that must not change> (bug fixes and changes to existing behaviour only)

**Given** ... **When** ... **Then** <the current behaviour>

## Flow (UI features spanning more than one screen archetype only)
<ASCII box-and-arrow diagram. One box per archetype instance, named by section
(§2 Settings, §4 Auth, …); one arrow per decision or system event. Branch for
error, empty, and permission-denied paths.>

- <Box>: <archetype> — <how the user gets here>
- ...

## Screens (UI changes that add or reshape a screen only)
### <Screen name> — <archetype, e.g. §5 Search & explore>
- Task:     <the comparison or decision the user makes here>
- Together: <what must be visible at the same time>
- Leads:    <the leading region; the supporting ones>
- Scrolls:  <regions that scroll on their own; what stays fixed>
- Viewport: <e.g. 1440×900>; compact: <what changes>

<ASCII sketch at that viewport, with representative data: real field names,
realistic counts, longest realistic values.>

Composition REQ: REQ-<N>

## Constraints
<Binding limits: from the user, from AGENTS.md, from the codebase.>

## Out of scope
- <Each item the change does not do, one per line.>

## Assumptions
- <Each assumption made without asking. The reviewer checks these.>
