# Plan: <feature>

**Spec:** <path to spec>

## Approach
<At most 5 sentences: how the change works and which existing code it builds on.>

## Decisions
<Only choices with a real alternative. If an ADR covers one, link the ADR and write nothing more.>
- <Decision>: <reason>. Cost if wrong: <cost>.

## Tasks

### Task 1: <Short title>
**What:** <One paragraph: what works after this task, and how.>
**Covers:** REQ-1, REQ-2
**Depends on:** None
**Files:** <at most 5 files this task creates or changes>
**Size:** S (1-2 files) | M (3-5 files)
**Done when:**
- [ ] REQ-1 <scenario>: test `<behaviour, e.g. creates an incomplete todo>` in `<test file>` passes
- [ ] REQ-2 <error scenario>: test `<behaviour, e.g. rejects an empty title>` passes and asserts the error kind, not only the status
- [ ] Edge cases: <empty title, 101-character title, missing role> each have a test
- [ ] Conflict: <two parallel bookings for one slot create one booking> (only where the spec forbids conflicts)
For documentation-only criteria, replace test items with named accuracy/coverage inspection and relevant lint evidence. Do not add tests that match comment text.
**Verify:** `<scoped test command, or inspection/lint checks for documentation criteria>`

### Task 2: E2e: REQ-1 <critical path> (at least one per critical path)
**What:** <The user journey this test walks.>
**Covers:** REQ-1
**Depends on:** Task 1
**Files:** `<end-to-end test file, in the layer AGENTS.md ## Tests names>`
**Size:** S
**Done when:**
- [ ] The test walks the Given/When/Then and passes
- [ ] It asserts what the spec fixes (route, labels, status) and matches other text loosely
**Verify:** `<e2e command for this spec file>`

## Risks
- <Risk>: <mitigation>
