---
name: kitted-writing-tests
version: "0.1.1"
description: "Use when writing or changing automated tests for a feature, a bug fix, or a plan's acceptance criteria. Trigger on 'red-green-refactor', TDD, test-first, or integration tests. Don't use for choosing a test framework, setting up CI, or reviewing someone else's tests (use kitted-code-review)."

source:
  type: composite
  inspirations:
    - name: tdd
      url: https://github.com/mattpocock/skills/tree/main/skills/engineering/tdd
      license: MIT
      what: Test behaviour through public interfaces, not implementation
    - name: test-driven-development
      url: https://github.com/addyosmani/agent-skills/tree/main/skills/test-driven-development
      license: MIT
      what: Writing Good Tests, Test Anti-Patterns, and the Prove-It pattern
---

# Writing Tests

Tests verify behavior through public interfaces, not implementation details. The code can change completely; the tests should not. A good test reads like a specification and survives a refactor.

## The TDD cycle

1. **List the behaviors to test.** If a plan already lists them (for example, a task's acceptance criteria), use that list. Otherwise, agree the interface and the most important behaviors with the user first. Put effort into critical paths and complex logic, not every possible edge case.
2. **One behavior at a time.** RED: write one test and run it; see it fail for the right reason. GREEN: write the minimum code to pass it; run it again. Then the next behavior. Never write all the tests first and then all the code.
3. **Refactor when green.** Remove duplication and move complexity behind simple interfaces. Run the tests after each step. Never refactor while red.

## What to test

Verify documentation criteria by named inspection of accuracy and explanation
coverage, plus relevant lint/format checks; never tests that match comment text.
For Auth/DB behavior, select relevant cases from [Auth/DB design](../kitted-project-resources/specs/auth-db-design-spec.md) and the adopted profile.
Test invariants through real database/API boundaries without private helper order.


- Each behavior the plan or spec lists, including its error and boundary cases.
- For a bug fix, first write a test that reproduces the bug and see it fail. Then fix the code, see the test pass, and run the full suite for regressions.

## Writing good tests

**Test state, not interactions.** Assert on the outcome of an operation, not on which methods were called inside it. A test of the call sequence breaks on a refactor even when the behavior is the same.

```typescript
// Good: tests what the function does
it("returns tasks sorted by creation date, newest first", async () => {
  const tasks = await listTasks({ sortBy: "createdAt", sortOrder: "desc" });
  expect(tasks[0].createdAt.getTime()).toBeGreaterThan(tasks[1].createdAt.getTime());
});

// Bad: tests how the function works inside
it("calls db.query with ORDER BY created_at DESC", async () => {
  await listTasks({ sortBy: "createdAt", sortOrder: "desc" });
  expect(db.query).toHaveBeenCalledWith(expect.stringContaining("ORDER BY created_at DESC"));
});
```

**Check the full result.** Assert the returned value or response body, not only the status code. For an error, also check which error it was.

**DAMP over DRY.** Each test tells its whole story without making the reader trace shared helpers. Duplication in tests is fine when it makes each test understandable on its own.

**Prefer real implementations.** Use the simplest test double that works, in this order: real implementation, fake (an in-memory version), stub (canned data), mock (verifies calls). Mock only at a boundary that is too slow, non-deterministic, or has side effects you cannot control, such as an external API or email. Over-mocked tests pass while production breaks.

**Arrange, Act, Assert.** Set up the scenario, perform the one action, then verify the outcome.

**One concept per test.** `rejects empty titles`, `trims whitespace from titles`, and `enforces maximum title length` are three tests, not one `validates titles correctly`.

**Name tests like a specification.** `throws NotFoundError for non-existent task`, not `handles errors` or `test 3`.

## Test anti-patterns to avoid

| Anti-pattern                          | Problem                                             | Fix                                              |
| ------------------------------------- | --------------------------------------------------- | ------------------------------------------------ |
| Flaky tests (timing, order-dependent) | Erode trust in the suite                            | Use deterministic assertions, isolate test state |
| No test isolation                     | Tests pass alone but fail together                  | Each test sets up and tears down its own state   |
| Testing framework code                | Tests third-party behavior                          | Test only your own code                          |
| Snapshot abuse                        | Large snapshots nobody reviews, break on any change | Use snapshots sparingly and review every change  |
