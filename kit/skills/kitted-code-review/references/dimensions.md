# Review Dimensions

Evaluate every change across these six dimensions. Not every dimension will have findings for every change. Report only what you actually observe, not what you checked for and didn't find.

## 1. Correctness

Does the code do what it is supposed to do? Does it meet the spec or acceptance criteria?

**Check for:**
- Logic errors: does the code produce correct output for all inputs?
- Edge cases: null, empty, zero, negative, boundary values, concurrent access
- Error paths: what happens when things fail? Are errors surfaced or swallowed?
- Spec compliance (when a spec/issue/requirements are provided):
  - Requirements that are missing or only partially implemented
  - Behavior that was not asked for (scope creep)
  - Requirements that look implemented but contradict the spec
- Race conditions, off-by-one errors, state inconsistencies
- Return value correctness: does the function return what callers expect?

**Testing (part of correctness):**
- Coverage: are new behaviors and branches tested?
- Assertion quality: do tests verify meaningful outcomes, not implementation details?
- Edge case coverage: are boundary conditions and error paths tested?
- Test isolation: does each test stand alone without depending on other test state?
- `.only` or `.skip` left in committed tests
- Tests that never fail (assertions so loose they accept anything)
- Testing implementation details (mocking internals, asserting call counts)
- Missing negative tests (only testing the happy path)

**Spec-scenario coverage (when a spec or plan is provided):**
- For each Given/When/Then scenario (REQ-N, KEEP-N) and each plan acceptance item (**Done when**), find the behavior test that proves it, or named accuracy/coverage inspection and relevant lint evidence for documentation-only criteria. The plan's **Done when** item names the evidence; test names describe behaviour and do not carry the REQ id.
- The test must assert the outcome the spec states (status, response, UI state, side effect). A test that would still pass if the behaviour broke does not count, for example one that asserts only that the code runs, or that it returns whatever the code happens to return.
- Name the scenario id and required behavioral assertion or missing documentation evidence. Never require comment-text tests; documentation findings use the adopted quality contract.

**Severity guidance:**
- KEEP scenario (behaviour that must not change) with no test that proves it: `critical`
- Behavioral REQ scenario or plan acceptance item with no test, or with a test that would still pass if the behaviour broke: `important`
- Missing a core requirement from the spec: `critical`
- Edge case not handled that leads to wrong output: `important`
- Scope creep (extra behavior not in spec): `important`
- `.only` left in test file: `critical` (breaks CI for others)
- No tests for new behavior: `important`
- Weak assertions (toBeTruthy instead of specific value) outside spec-scenario tests: `nit`
- Minor spec ambiguity where implementation is reasonable: `nit`

## 2. Quality

For changed Auth/DB code, check the adopted [Auth/DB design](../../kitted-project-resources/specs/auth-db-design-spec.md)
and project profile. Can a reader identify row purpose, sensitive values and
representations, constraint consequences, app scope, lifecycle, invalid-input
behavior and the code enforcing claimed protections? Missing explanations required
by the adopted profile are actionable quality findings. False security/ownership
claims can be correctness findings. Do not grade comment quantity or wording
preferences as vulnerabilities.


Readability and maintainability. Can another engineer understand and modify this code?

**Check for:**
- Naming: do names communicate intent? Are they consistent with surrounding code?
- Control flow: can you follow the logic without a debugger?
- Duplication: is logic repeated that should be extracted?

**Code smell baseline** (flag when you see these):
- Feature Envy: a method that uses another object's data more than its own
- Data Clumps: the same group of parameters passed together repeatedly
- Long Method: a function doing more than one conceptual thing
- Primitive Obsession: using strings/numbers where a domain type would prevent bugs
- Shotgun Surgery: one change requires touching many unrelated files
- Divergent Change: one file changes for many unrelated reasons

**Anti-patterns:**
- Boolean parameters that change behavior ("god arguments")
- Deeply nested conditionals (>3 levels)
- Magic numbers without named constants
- Catch-all error handlers that swallow context

## 3. Performance

Will this code perform acceptably at expected scale?

**Check for:**
- N+1 queries: loop that issues a query per iteration instead of batching
- Unbounded data: fetching all rows without limit/pagination
- Missing indexes: new WHERE/ORDER BY clause on a column without an index
- Blocking operations: synchronous I/O on an async path
- Memory growth: collections that grow without bounds, unclosed streams/connections
- Redundant computation: same expensive operation repeated in a loop

**Anti-patterns:**
- `SELECT *` when only 2 columns are needed
- Loading an entire table to count rows
- String concatenation in a tight loop (quadratic allocation)
- Recursive calls without depth limits
- Missing connection pooling for external services
- Synchronous file reads on request paths

**Severity guidance:**
- N+1 with small data: `important` (it will bite later)
- N+1 at scale or in a hot path: `critical`
- Missing pagination on internal tools: `nit`
- Missing pagination on user-facing endpoints: `important`

## 4. Security

Could this code be exploited? Does it protect sensitive data?

**Check for:**
- Injection: SQL, command, template, LDAP, XPath, header injection
- Authentication: can unauthenticated users reach this endpoint?
- Authorization: can users access or modify resources they shouldn't?
- Secrets: are keys, tokens, passwords in code/logs/VCS?
- Input validation: is user input validated at the system boundary?
- Output encoding: is output escaped to prevent XSS?
- Cryptography: weak algorithms (MD5, SHA1 for security), hardcoded keys
- Timing attacks: non-constant-time comparison of secrets

**OWASP Top 10 quick reference:**
- A01 Broken Access Control: missing authorization checks, IDOR
- A02 Cryptographic Failures: weak hashing, plaintext secrets, missing TLS
- A03 Injection: unparameterized queries, template injection, eval()
- A04 Insecure Design: missing rate limits, no account lockout
- A05 Security Misconfiguration: debug mode in prod, default credentials
- A07 Auth Failures: weak passwords allowed, missing MFA where expected
- A09 Logging Failures: security events not logged, sensitive data in logs

**Severity guidance:**
- SQL injection, RCE, auth bypass: always `critical`
- Hardcoded non-production secrets in code: `important`
- Missing rate limiting: `important` for public endpoints, `nit` for internal
- Weak hash for non-security use (cache keys): not a finding

## 5. Architecture

Does the change fit the system's structure? Will it cause problems as the codebase grows?

**Check for:**
- Pattern consistency: does it follow existing patterns or introduce a new one?
- Justified novelty: if a new pattern, is the reason clear? (performance, new requirement, replacing a deprecated approach)
- Module boundaries: are concerns separated? Any circular dependencies?
- Coupling: can this component change without cascading changes elsewhere?
- Abstraction level: appropriate for the problem? (not over-engineered, not too primitive)
- Dependency direction: do high-level modules depend on low-level, or the reverse?
- Change sizing: is this change focused on one thing? (>500 lines suggests splitting)

**Anti-patterns:**
- God objects: one class/module that knows about everything
- Leaky abstractions: implementation details exposed through the interface
- Inappropriate intimacy: one module reaching into another's internals
- Speculative generality: abstractions built for requirements that don't exist yet
- Orphaned code: adding functions that nothing calls yet with no clear plan
- Layer skipping: a controller reaching directly into the database, bypassing service layer

**Severity guidance:**
- Circular dependency between modules: `important`
- New pattern without justification: `important`
- Over-engineering a simple feature: `nit`
- Missing abstraction that will cause duplication: `important` if imminent, `nit` if theoretical
