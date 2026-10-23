# Judge Pass — Verifying Findings Before They're Reported

Every candidate finding (vulnerable-looking code path) should pass this adversarial
re-check before it goes in the report. The goal is to kill false positives without
burying real findings under "needs more context."

## The three checks

For each candidate, answer all three:

**Reachability**
- Is the source actually user-controlled, or is it internal/trusted data?
- Is the path reachable from an entry point, or is it dead code / internal-only?
- Are there upstream guards (auth middleware, input filters) that block it before the sink?

**Sanitization**
- Is there sanitization you missed on the first pass? Check parent functions, middleware,
  framework internals — not just the immediate call site.
- Is the sanitization sufficient for this specific sink and context?
- Does the framework provide implicit protection for this pattern?

**Exploitability**
- Can the tainted value actually reach the sink in a form that triggers the vulnerability?
- Is exploitation conditional on specific environment, config, or privilege level?
- For logic bugs: is the business impact real, or hypothetical?

## Verdict

| Verdict | Meaning | Action |
|---|---|---|
| **CONFIRMED** | All three checks pass | Report it |
| **LIKELY** | Most checks pass, one uncertainty remains | Report it, flag the uncertainty |
| **NEEDS CONTEXT** | Can't determine without runtime behavior, config, or files you don't have | Note as "unverifiable without X" — don't drop it |
| **FALSE POSITIVE** | You found and can cite positive evidence of protection (exact file+line of the guard) | Drop silently |

**Burden of proof**: "uncertain" on any check is not enough to call something a false
positive. If you're uncertain after inspecting the sink, its callers, and framework
internals, use NEEDS CONTEXT instead — only use FALSE POSITIVE when you can point at the
specific sanitization, allowlist, guard, or framework auto-protection that makes the path safe.

## Common false-positive patterns

Skip (or downgrade) a finding when it matches one of these — but only when the specific
condition actually holds, not by default:

**Scope**
- The only vulnerable path is in `examples/`, `demo/`, or `sample/` — unless the bug is in
  the library/SDK itself, not just the example usage.
- The vulnerable config is non-default. Verify the *default* value before reporting; a
  non-default/deprecated requirement caps severity at Low, and anything explicitly labeled
  `legacy`/deprecated caps at Informational.

**Trust boundary**
- The "attacker" input is actually operator-supplied: config files the operator writes
  themselves, CLI flags they pass, commands they run by hand. That's not an attacker.
- The action is behind a trusted admin/owner role by design (`onlyAdmin`, `onlyOwner`) —
  only report if an *unprivileged* user can reach the same path.
- The whole codebase has zero auth and is clearly internal infra (VPC env vars, instance
  metadata, service-discovery references) — auth is enforced at the network layer instead.
- It's a codegen tool (`protoc`, `swagger-codegen`) whose "untrusted" input is actually
  developer-controlled source comments or local config.

**Protocol & architecture**
- SSRF where fetching a peer-supplied URL is required by the protocol spec (OAuth discovery,
  WebFinger, OIDC discovery, federation) — only report if the implementation allows schemes
  the protocol doesn't require (e.g. `file://`) or skips required domain validation.
- Blind SSRF where the response never reaches the attacker, there's no side effect, and no
  error oracle — downgrade to Informational rather than dropping, since it may still matter
  for defense in depth.
- A denial-of-service candidate where the iterated/allocated size has a natural bound
  (validator set size, gas limits, a request-body cap already enforced elsewhere) — not a
  finding unless the bound is attacker-controllable and unbounded.
- Rate-limiting gaps: only flag `brute_force` when you've checked for rate limiting in code,
  framework config, or referenced middleware — don't assume it's missing just because you
  didn't find it in the file you're looking at.
- Replay/idempotency: an operation that's idempotent *and* cryptographically signed against
  tampering isn't a business-logic replay bug.

**Platform-specific**
- Android: `SharedPreferences`/`DataStore` in app-private storage is fine as long as
  `android:allowBackup="true"` isn't set in a production manifest.
- Terraform: a provider writing secrets into state is expected, not a finding, when the
  attribute is marked `Sensitive: true`.
- CI/CD: a mutable action tag (`@v3`) is a supply-chain concern mainly for *third-party org*
  actions — not for actions published by the same org as the repo.

## Severity adjustments

- Exploitation requiring authentication, non-default config, or a chain of prerequisites:
  downgrade severity by one level from the class default.
- A LIKELY-verdict finding whose exploitability is uncertain: cap at one level below the
  class default regardless of vulnerability type.
- Corroboration (e.g. the same issue shows up via both code review and a dependency CVE, or
  both static review and a live DAST probe) can justify treating confidence as "Confirmed"
  even if either source alone would be "Likely."
