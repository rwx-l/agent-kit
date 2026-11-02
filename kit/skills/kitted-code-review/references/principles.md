# Review Principles

Read this before reviewing any code. These principles override instinct when they conflict.

## 1. The Standard

Approve when the change improves overall code health of the system, even if the change is not perfect.

There is no such thing as perfect code. There is only better code. A reviewer should not require the author to polish every tiny piece. Instead, balance the need to make forward progress with the importance of the changes being suggested.

A change that makes the system harder to understand, adds unnecessary complexity, or introduces unclear semantics should be rejected even if it "works."

## 2. Technical Merit Over Opinion

Every finding must be grounded in one of:
- A concrete failure scenario (inputs that produce wrong output)
- A documented standard or convention in this repo
- A measurable cost (latency, memory, query count)
- A known vulnerability class (OWASP, CWE)

"I would have done it differently" is not a finding. "I prefer X style" is not a finding unless X is the documented repo standard.

If two approaches are technically equivalent, the author's choice stands.

## 3. Tooling Handles Style

Do not flag issues that linters, formatters, or type checkers already enforce. If the repo has ESLint, Prettier, Biome, or equivalent configured, assume those tools catch:
- Indentation, spacing, semicolons, trailing commas
- Import ordering
- Unused variables (if the linter rule exists)
- Simple type errors (if TypeScript strict mode is on)

Focus human attention on what machines cannot judge: design, behavior under edge cases, semantic correctness, security implications.

## 4. Lead With What Matters

Order findings by severity. Critical findings appear first.

Never bury a security vulnerability or data-loss risk below naming suggestions. A reviewer's attention budget is limited. Spend it on what matters most.

If a file has both critical and nit-level issues, report the critical findings and limit nits to two or three. More than that dilutes the signal.

## 5. Propose, Don't Just Flag

Every finding at `critical` or `important` severity must include a `remedy` field with a specific, actionable fix.

Bad: "This has a SQL injection vulnerability."
Good: "This has a SQL injection vulnerability. Use parameterized queries: `db.query('SELECT * FROM users WHERE id = $1', [userId])` instead of string interpolation."

The remedy does not need to be the only fix. It needs to be a concrete starting point the author can evaluate.

## 6. Acknowledge Strengths

Always include at least one strength. Look for:
- Good test coverage of edge cases
- Clean separation of concerns
- Defensive coding (input validation, error handling)
- Performance-aware patterns (batching, pagination, caching)
- Clear naming that communicates intent

Specific praise ("the retry logic handles backoff well") reinforces patterns better than generic approval ("looks good").

## 7. Nit Responsibly

Use `nit` severity for observations that educate without blocking:
- Alternative approaches worth knowing about
- Minor readability improvements
- Patterns used elsewhere in the repo that could apply here

Nit findings never affect the verdict. They never carry an expectation of action. They exist to share knowledge.

If you find yourself wanting to say "nit" on something that would actually break in production, it's not a nit. Promote it to `important`.

## 8. Context Over Rules

Before flagging a pattern as wrong, read the surrounding code. Check:
- Is this pattern used elsewhere in the same file/module?
- Is there a comment explaining why this approach was chosen?
- Does the project have a documented exception for this case?

A pattern that violates a general rule but matches the established local convention is not a finding (unless the local convention itself is the problem, in which case flag the convention, not the individual instance).

An explicitly adopted readability contract is a reviewable repository requirement. Missing required Auth/DB explanations can be quality findings; false protection claims can be correctness findings. Personal wording preferences and comment counts are not vulnerabilities.

## Decision Framework

When uncertain whether something is a finding:

1. Can you describe a concrete scenario where this causes a problem? If yes, it's at least `important`.
2. Does this violate a documented repo standard? If yes, it's `important`.
3. Does this make the code harder to understand for the next reader? If yes and significantly so, it's `important`. If slightly, it's `nit`.
4. Is this purely your preference? Then it's not a finding.
