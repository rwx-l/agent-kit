# Large-Codebase Mode

The default review workflow (scope → OWASP sweep → judge → patch) works well for a
single file, a module, or a focused review. For a full audit of a large, multi-file
application — or when a compliance requirement demands maximum recall — two extra
techniques pay for their added overhead: building a security graph first, and running
multiple independent passes.

Use this mode when: the review spans many files/endpoints, or recall matters more than
speed (compliance audit, pre-release security sign-off). Skip it for routine PR review,
single-file fixes, or targeted checks ("is this endpoint vulnerable to IDOR?").

## Step 1: Build a security graph before scanning

Instead of reviewing file-by-file from memory, build a persisted map of the codebase's
security-relevant structure first. This enables cross-file taint tracking and lets later
passes reuse the same map instead of re-deriving it.

Write `security-graph.yaml` with:

- **entry_points** — every route/handler/listener, with file:line, HTTP method, and an
  `auth_classification` of `none` / `fail-open` / `fail-closed`.
- **call_graph** — caller → callee edges with `taint_propagated` and `sanitization_applied`
  flags, so you can trace a tainted value across function boundaries.
- **data_flows** — each source → transform(s) → sink path, with a `sanitization_status`
  (`none`/`partial`/`complete`) and a `verdict_hint` (`likely_vuln`/`needs_verification`/`likely_safe`).
- **trust_boundaries** — named boundaries (e.g. "internet → internal API"), what crosses
  them, and the privilege delta.
- **cross_language_interfaces** — for polyglot repos: REST/gRPC/queue/shared-DB boundaries
  between components, and whether auth is re-validated on the receiving side (it should be
  — auth is never inherited across a boundary crossing).

For repos over ~30 source files, graph incrementally: always graph route handlers, auth
middleware, and security config; expand into services/models/DB access only where a taint
path actually leads there; skip generated code, `vendor/`/`node_modules/`, tests, and
migrations unless a taint path requires them.

Once built, reuse the graph for the rest of the review — don't regenerate it per pass.
Use `entry_points[].auth_classification` to prioritize which endpoints need the closest
look, and `data_flows[].sink.type` to decide which reference files in `references/` are
worth loading for this codebase.

**Caveat:** a finding that relies on a graph edge (an auth classification, a taint-propagation
claim) must still be verified against the actual source during the Judge pass
(`references/judge_and_fp_guardrails.md`) — if the graph's claim is contradicted by what the
code actually does, mark that edge disputed and re-evaluate the finding from source alone. A
disputed graph edge does not automatically make the finding a false positive.

## Step 2: Multiple independent passes, then union

A single read-through of a large app reliably catches the obvious bugs and misses the
subtle ones. Running the review twice with the *same* approach barely helps; running it
with genuinely different methodologies and merging the results catches substantially more.

Three complementary passes, reusing the same security graph:

1. **Broad taint scan** — source→sink tracing without loading any vulnerability reference
   files. Unconstrained by pattern lists, so it tends to surface unexpected combinations
   the reference-driven passes miss.
2. **Structural/access-control scan** — driven by the graph's `entry_points` and
   `trust_boundaries`. For every entry point with `auth_classification: none` or
   `fail-open`, ask whether it should require auth. For every data flow touching a
   resource, verify an ownership check exists (IDOR). For every trust-boundary crossing,
   verify the receiving side re-validates.
3. **Targeted reference scan** — pick 2-3 vulnerability classes you suspect but haven't
   confirmed (based on sink types the graph surfaced, or framework-specific risk — e.g.
   SSTI for a Jinja2 app, deserialization for a Java app) and load only those reference
   files for a focused pass. Don't load more than 2-3 reference files at once — loading
   many simultaneously measurably increases how much gets missed.

If you have access to parallel subagents, running these three passes as independent
agents (each building its own graph, no shared context) catches more than running them
sequentially with shared context — independence is what creates the coverage gain, so
don't let agents see each other's intermediate findings.

**Merging results:** dedupe on `(file, line ±5, vulnerability class)` — same file and
class within a few lines is one finding; keep the more detailed write-up. Different
classes at the same location are genuinely separate findings — keep both. After merging,
run the Judge pass (`references/judge_and_fp_guardrails.md`) again on the *merged* set —
a finding that looked solid in one pass's isolation can be contradicted by evidence another
pass turned up.

## Canonical class names

When an audit this size will be compared across multiple runs or tracked over time,
consistent class naming matters more than it does for a one-off review. Use
`references/class-taxonomy.yaml` to pick the canonical name for a finding's vulnerability
class (e.g. always `sql_injection`, never a mix of `sqli`/`SQL Injection`/`sql-injection`
across findings) — it also lists `do_not_confuse_with` pairs for classes that are easy to
mislabel (e.g. `rce` vs `ssti`, `idor` vs `insecure_design`).
