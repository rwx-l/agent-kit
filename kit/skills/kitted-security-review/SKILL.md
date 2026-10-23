---
name: kitted-security-review
description: "Security review and remediation using OWASP Top 10. Use when reviewing code for vulnerabilities, performing a SAST scan or security audit, checking dependencies for known CVEs, auditing source code for a specific vulnerability class, or needing to patch security issues with evidence-driven findings."
metadata:
  version: "0.1.1"
  domain: application-security
  apd.state: experimental
---

# Purpose

Run practical appsec review + remediation:

1. find likely vulnerabilities
2. explain impact
3. propose mitigations
4. patch when feasible
5. validate as far as environment allows

This skill is for review and code-level fixes, not advice only.

Use the Markdown files in `references/` as the vulnerability reference library for this skill. Before and during a review, consult the relevant reference notes for any issue type you identify, and ground findings in those local references when explaining impact and mitigation.

# Review posture

Be evidence-driven:

- Prefer concrete code-path evidence.
- Separate confirmed findings from plausible risks.
- Avoid overstating exploitability when context is missing.
- Prioritize reachable, externally exposed, privilege-expanding, or data-impacting issues.
- Preserve intended behavior unless insecure behavior must be removed.

# Required workflow

## 1) Scope the review

Identify language/framework, entry points, authn/authz, stores, external services,
privileged operations, user inputs, and secret/config paths.

If large, start with high-risk surfaces:

- auth/session + authz middleware
- admin/internal endpoints
- upload/import/parsing flows
- command execution / job runners
- query construction + DB access
- webhook/callback handlers
- deserialization/template rendering
- crypto/token/secret handling
- error handling + logging

## 2) Review through the OWASP Top 10:2025 lens

Always inspect all 10 categories with examples:

- **A01 Broken Access Control**: missing server-side checks, IDOR/BOLA, tenant bypass, UI-only role checks, broken function-level authorization (action allowed via API even though the UI hides it).
- **A02 Security Misconfiguration**: exposed debug/admin routes, permissive CORS, weak cookies/headers, verbose errors.
- **A03 Supply Chain Failures**: vulnerable deps, stale runtimes/images, unpinned builds, risky CI/artifact trust.
- **A04 Cryptographic Failures**: plaintext secrets, weak crypto, JWT misuse, predictable tokens, weak TLS.
- **A05 Injection**: SQL/NoSQL/LDAP/command injection, template injection, XSS, traversal, SSRF, unsafe eval.
- **A06 Insecure Design**: missing rate limits, unsafe business logic/defaults, trust-boundary mistakes, mass assignment (client-supplied fields bound straight into a model).
- **A07 Auth Failures**: weak sessions, missing rotation/expiry, weak reset, brute-forceable login, MFA bypass.
- **A08 Software/Data Integrity Failures**: unsafe deserialization, unsigned/unverified webhooks/imports, client-state trust.
- **A09 Logging/Alerting Failures**: missing audit trails/alerts, insufficient context, secrets/PII in logs.
- **A10 Exceptional Conditions**: fail-open errors, unsafe fallback/retries, exception bypasses, race windows, cache/consistency edge cases.

`references/` has a dedicated file for most of these vulnerability classes (SQL/NoSQL
injection, XSS, SSRF, RCE, IDOR, auth/JWT, CSRF, path traversal, SSTI, XXE, deserialization,
file upload, privilege escalation, crypto/hash weaknesses, information disclosure, insecure
cookies, open redirect, trust boundary violations, race conditions, brute force, default
credentials, business logic, mass assignment, broken function-level authz, MFA bypass,
subdomain takeover, edge cases/caching races, and more — see the directory listing). For a
targeted review ("check this endpoint for IDOR"), load only the relevant file(s). For a full
audit, work through the OWASP categories above and pull in references as each category's
examples suggest. `references/class-taxonomy.yaml` has canonical names and CWE/OWASP mappings
if you need to label findings consistently across a larger audit.

If the review spans a large, multi-file application rather than a focused change, see
`references/large_codebase_mode.md` for a security-graph-first approach and a multi-pass
technique that catches more than a single read-through.

## 3) Check dependencies and versions

For important deps/tooling touched by the change under review, spot-check direct
dependencies against GitHub Advisories and NVD, and flag anything with a known critical/high
CVE. Do not treat one clean source as proof of safety; reconcile both when it matters.

For a thorough, ecosystem-wide dependency audit (lockfile parsing, `npm audit`/`pip-audit`/
`cargo audit` etc., reachability analysis across the whole project), rely on the CI pipeline's
dependency scanning job instead of trying to replicate that here — this step is a quick
check during review, not a substitute for it.

## 4) Judge each candidate finding before reporting it

Before writing up a finding, run it through the reachability / sanitization / exploitability
checks in `references/judge_and_fp_guardrails.md`, and check it against the false-positive
patterns listed there (demo code, operator-supplied "attacker" input, protocol-required SSRF,
non-default config, etc.). This is where most of the noise in security review comes from —
spend the time here rather than letting it leak into the report.

## 5) Produce findings with evidence

For each issue provide:

- title
- severity
- confidence
- affected files/code paths
- evidence
- impact/exploit scenario
- mitigation
- patched or not

When evidence or surrounding context contains credentials, secrets, API keys, tokens, passwords, private keys, session cookies, or full connection strings, do not reproduce them verbatim. Redact sensitive values by recommending the use of .env or secret management, and replace them with placeholders in findings and patches.

Severity guide:

- Critical: auth bypass, tenant break, RCE, major secret/data compromise, chainable exploit.
- High: privesc, significant data access, stored XSS, SSRF to sensitive targets, unsafe file handling.
- Medium: reflected XSS, partial bypass, sensitive logging, narrow injection/control weakness.
- Low: defense-in-depth gaps, verbose errors, weak but not directly exploitable patterns.

## 6) Patch code when feasible

Patch directly only when:

- vulnerable pattern is clear
- fix is local/bounded
- intended behavior is inferable
- no missing product decision blocks the fix

Preferred fixes include parameterized queries, central authz guards,
typed input validation, safer cookie/header defaults, upload/path bounds,
verified webhook signatures, constant-time secret compares where relevant,
removal of dangerous debug paths, and safe redacted error handling.

If not patching, provide exact remediation steps, blocking ambiguity,
and a minimal diff sketch when possible.

## 7) Verify the patch

After editing:

- run relevant tests (if available)
- run lightweight lint/type checks
- verify vulnerable path is closed
- check expected behavior for regressions
- state what was and was not verified

# Output format

Use this structure unless the user asked for something else.

## Security review summary

A brief overall security posture.

## Findings

For each finding:

- severity
- confidence
- affected area
- evidence
- impact
- mitigation

## Dependency risk review

List important vulnerable or risky dependencies, with upgrade or replacement guidance.

## Patched changes

Summarize what was changed in code. Do not run git commits. Just make the changes and summarize them here.

## Residual risks

State what remains unresolved or unverified.

## Validation

State what checks or tests were run.

# Review heuristics

## Things to challenge aggressively

- internal routes exposed on public interfaces
- client-side role checks without server validation
- any use of `eval`, shell execution, or string-built queries
- unbounded file uploads or archive extraction
- auth implemented from scratch
- deserialization of untrusted data
- trust in request headers without a trusted proxy boundary
- webhook handlers that do not verify signatures
- logs containing tokens, API keys, PII, or secrets
- retries that repeat side effects without idempotency

## Patch philosophy

- smallest safe fix first
- centralize security logic where possible
- preserve behavior, tighten trust boundaries
- remove dead insecure code instead of wrapping it
- prefer allowlists, schemas, and typed validation

## Communication rules

- Separate confirmed vulnerabilities from plausible risks.
- Put exploitable auth/authz, injection, integrity, and secret issues first.
- Explain business impact plainly.
- If root cause is design-level, state that patching alone is insufficient.

# Output

In security_review.md, produce a structured report with findings, dependency risks, patches, residual risks, and validation steps.
