# Auth/DB design standard

Read only relevant sections for explanations and edits. Follow the adopted project profile. Examples are illustrative, not a universal schema or framework.

## REQ-1: Apply the standard during small edits as well as planned work

Read only the relevant sections when explaining, adding, or changing auth models,
app/database selection, ownership enforcement, initialization, or maintenance.
Follow the project's adopted profile over generic examples. A question receives
an explanation; an edit request receives the edit. Explanation alone does not
authorize a rename, migration, new security mechanism, or deleted safeguard.

**Given** a request to explain hashes, **when** the skill is used, **then** the
agent explains their actual role and necessity without modifying the application.

**Given** a request to comment an entire Auth/DB file, **when** the scope is clear,
**then** the agent annotates the file and checks it without requesting a plan first.

## REQ-2: Make selection exhaustive and validate before side effects

App, tenant, provider, and database selectors must not turn an unknown value into
a valid default. Validate untrusted strings at a named boundary before loading
app-specific components or touching databases. Internal helpers may accept an
already-validated closed type, but a public string-taking helper must reject
unknown values. A type annotation alone is not runtime validation.

Prefer a short explicit branch or an explicit registry for a small fixed set.
Keep ordinary imports at module scope; retain a documented local import where
loading only the selected app is intentional. Do not introduce a plugin framework
to select between two known applications.

Illustrative public selector:

```python
def identity_model(app: str) -> type[FirstAppIdentity] | type[SecondAppIdentity]:
    """Select an identity table; reject unknown apps before any database work."""
    if app == "first":
        return FirstAppIdentity
    if app == "second":
        return SecondAppIdentity
    message = "Unknown application. Expected first or second."
    raise ValueError(message)
```

**Given** `first`, `second`, and an unknown app, **when** selection is tested, **then**
each valid value selects only its own resources and the unknown value fails
without opening a connection, changing metadata, or populating a cache.

## REQ-3: Separate database and process lifecycles

| Operation | When it belongs | Required explanation |
| --- | --- | --- |
| Define/import models; append ownership constraints to metadata | Controlled model setup in each process that needs those definitions | Changes Python schema descriptions; persistent tables change only through migration/DDL. |
| Register ORM query/write listeners | Initialization of every relevant application process | Process-local hooks are lost on process exit; a deployment script cannot install them for future workers. Registration is idempotent. |
| Build per-app metadata | Once per selected app per process, as needed | Copies table definitions, not database rows. Publish a cache entry only when construction succeeds. |
| Apply schema changes | Explicit migration/deployment operation | State database target, old/new schema compatibility, recovery, and destructive effects. |
| Delete expired records | Runtime maintenance with bounded work | Request-time expiry checks remain authoritative between cleanup runs. |

Document whether initialization is safe to repeat and how concurrent calls are
protected. Use explicit model groups where app ownership is a correctness
boundary. A naming convention can support organization, but must not silently
include an unassigned private table in the wrong app. Detect missing and duplicate
assignments and ensure referenced tables are available in the selected metadata.

Distinguish `SUPPORTED_APPS` from a metadata cache. A valid app can have no cached
entry yet. For immutable process metadata, explain that code/schema definitions
are fixed for the process lifetime; no arbitrary TTL is needed. Any supported
runtime model registration needs an explicit rebuild/invalidation mechanism.

Legacy combined metadata belongs behind an explicitly named entry point if real
migration or regression consumers still need it. Inspect those callers before
removing it. Do not make `None` quietly broaden ordinary app access.

**Given** repeated or concurrent initialization, **when** setup completes, **then**
constraints and listeners are not duplicated and no partially built metadata is
returned. A first call for a second valid app builds that app's metadata.

**Given** ownership setup only ran in a deployment process, **when** a fresh API
process starts, **then** it still installs its own required ORM protections.

## REQ-4: Explain fields, representations, constraints, and consequences

Each Auth/DB module needs a short purpose and lifecycle explanation. Each model
needs to identify what one row represents. Each security-sensitive or non-obvious
field needs enough nearby explanation to answer: where does it come from, why is
it stored, how is it checked or recovered, and when is it removed?

Explain consequential constraints where they are declared:

- `unique=True` on a session identity enforces one stored session per identity;
  explain the effect on signing in from another device and enforce the selected
  policy transactionally.
- A foreign key establishes a relationship. Explain cascade direction and the
  effect on retained accounts, identities, and sessions.
- Cross-account relationships need the appropriate database ownership constraint
  as well as ORM protections. Explain why both exist and whether deferral is
  needed for a real transaction pattern. Verify the database constraint with an
  invalid cross-account write that bypasses ORM hooks, as well as API/session
  isolation tests; a filtered ORM query alone does not prove database enforcement.
- An expiry index accelerates queries; expiry rejection and deletion are separate
  application operations. String length limits do not validate app names.
- Explain shared mixins and separate physical tables once, without repeating a
  Python/SQLAlchemy tutorial on every field.

Use plain language and truthful names. Prefer `session_token_hash`,
`oauth_state_hash`, `browser_token_hash`, and `encrypted_login_data` for new code
where those names match the contents. Explain OAuth `state`, PKCE verifier, nonce,
and CSRF when they first appear. Existing renames need their own authorized scope
and compatibility handling; a comment request does not imply a schema rename.

Example of the desired level of explanation:

```python
class LoginAttempt(Base):
    """A pending Google login, consumed once when its callback is accepted."""

    __tablename__ = "google_login_attempt"

    # Google returns the random OAuth state sent when login began. Hash it to
    # locate this attempt; store only the hash to reduce exposure of the raw value.
    oauth_state_hash: Mapped[str] = mapped_column(String(64), primary_key=True)

    # Encrypted JSON containing the PKCE verifier, nonce, client ID and callback
    # URL. The callback decrypts it because completing login needs the originals.
    encrypted_login_data: Mapped[str] = mapped_column(String(2048))
```

This is a field-comment example, not a complete model or a prescribed schema.
Comments should explain purpose and consequences. Reject filler such as “this is
a string,” repeated summaries of the next line, or comments claiming checks that
the code does not perform. Reference the setting that controls a duration instead
of copying a number into several places.

**Given** a reader unfamiliar with the implementation, **when** they read the
changed file, **then** they can explain each row's purpose, sensitive field,
constraint consequence, and lifecycle from the code and its nearby comments.

## REQ-5: Distinguish required protections from chosen storage mechanisms

For each introduced or questioned security mechanism, identify its purpose,
requirement source, implementation choice, and incremental cost. Keep this record
in comments or the existing design notes; a separate ledger is not mandatory for
a small change.

| Item | Required distinction |
| --- | --- |
| Session token hashing | Strong storage protection for a high-entropy bearer credential. Explain the database-read exposure it reduces; do not claim it protects against arbitrary database writes or a compromised application. |
| OAuth state and browser-token hashing | Callback correlation/browser binding and the choice to hash stored values are different decisions. Do not label the stored hashes an OAuth requirement. |
| Local used-code table | Additional local duplicate rejection. OAuth requires the provider to reject authorization-code reuse; the table's incremental benefit must justify its schema, transactions, and cleanup. Existing controls remain until a change is authorized and verified. |
| Encrypted verifier/nonce bundle | State what needs recovery and where the key lives. Encryption protects stored recoverable values; signing and hashing have different properties. Do not add encryption layers without identifying the exposure they address. |
| Session cardinality and duration | Product decisions. Preserve the adopted policy and describe its user-visible consequences; do not infer it from a template. |
| ORM listeners and composite ownership FKs | Different enforcement layers. Removing one requires evidence that its guarantees remain enforced at the relevant entry points. |

Do not confuse high-entropy random-token hashing with password hashing. Use
established protocol and cryptographic libraries. Keep expiry, issuer/audience,
signature, nonce/PKCE, CSRF, and authorization checks appropriate to the actual
provider and flow; a simpler schema is not evidence that these can be removed.

**Given** “are all these hashes required?”, **when** answering or designing,
**then** the agent distinguishes the protected invariant from its storage format,
identifies optional layers, and does not silently remove them.

## REQ-6: Minimize identity data and follow the actual provider contract

Every persisted claim needs a current consumer or explicit requirement. Use a
stable provider identity; for multiple OIDC issuers, scope subject IDs to the
verified issuer. Do not use mutable email as the default identity or silently
request/store email, name, or picture because the provider can return them.

Choose supported scopes from current provider documentation and disclose any
additional claims requested as a consequence. Discard unused claims. Do not copy
a GitHub user-info example into Google OIDC without the corresponding identity
token validation. Clearly separate provider-neutral rules and provider adapters.

Preserve the consuming project's verified identity and owner-matching contract.
An email feature needs an explicit purpose and product decision. Removing a
field includes its model, login use, response/UI, configuration, migrations, and
tests as applicable. Historic migrations remain intact.

**Given** a provider response with a valid identity and unused email/profile
claims, **when** the application has no consumer or requirement for those claims,
**then** they are not persisted or exposed by the session API. Authentication does
not require email unless the adopted product contract explicitly needs it.

## REQ-7: Make migrations and recovery match the deployment mode

Default to expand-contract when old and new app versions can overlap. A column
drop must not run while code that still requires it is serving requests. State
the order of code and schema changes rather than prescribing one MR sequence for
every migration.

An explicitly adopted maintenance window can use a coordinated incompatible
change: stop old readers/writers/workers, verify recovery arrangements, migrate,
start compatible code, and check readiness. Do not infer permission to run this
against a user's existing database from permission to prepare the code.

Distinguish reversible changes, forward recovery, and destructive data removal.
Never invent deleted values merely to make a downgrade succeed. If deleted data
is unrecoverable, reject unsupported downgrades clearly and document recovery
options and their retention/privacy implications. Test upgrade and data/session
preservation on a disposable database; test the promised recovery behavior.

**Given** an authorized email-removal implementation, **when** migrations are
prepared, **then** identity/account/session links survive, stored email is removed
from the migrated test database, and the report distinguishes prepared migrations
from migrations applied to an existing deployment.

## REQ-8: Make worker behavior and SQLAlchemy typing explicit

Separate common maintenance from app-only jobs. One expected job failure must not
silently skip unrelated cleanup. Emit a safe operation/app/error classification
through existing observability; do not log tokens, provider payloads, or SQL
parameters. Preserve cancellation and orderly shutdown. Do not require a new
metrics platform merely to avoid an empty `except: pass`.

Use real SQLAlchemy types and checked narrowing. If an API yields a general
`FromClause`, establish that it is a `Table` before calling table-only methods.
Handle optional inspection/constraint results, or use an API mode that guarantees
the result. A validation-backed cast can be justified; blanket `Any`, suppression,
or invented attributes cannot substitute for understanding the object.

**Given** two applications with common cleanup and a purge belonging only to the
second app, **when** each runs, **then** both run common cleanup and only the
second app runs the purge. Its expected failure does
not prevent common cleanup; shutdown cancels and awaits the worker.

**Given** the reported mapper/optional-member diagnostics, **when** the code is
fixed, **then** the targeted checker passes through correct typing/narrowing,
without disabling those diagnostics.

## REQ-9: Verify the requested change without expanding it

| Change | Appropriate evidence |
| --- | --- |
| Explanation only | Read the relevant code and existing evidence; consult current provider/library documentation where needed. No application mutation or test environment. |
| Comments/docstrings only | Inspect the diff for accuracy and unintended behavior changes; run relevant lint/format checks. No new behavior tests or database migration. |
| App dispatch or initialization | Invalid/valid input cases; repeat/concurrent initialization where supported; no wrong-app effects. |
| Schema/ownership change | Migrated PostgreSQL tests, cross-account rejection, schema drift and recovery/preservation checks relevant to the change. |
| Auth behavior or session response | Provider validation, callback/session/CSRF behavior, independent apps, negative and relevant concurrency cases; affected browser journeys when UI behavior changes. |
| Release readiness | The project's full required regression/build/container checks. |

Project instructions remain binding. If they mandate full checks for a small
change, the skills do not silently override them; amend the project's verification
scope explicitly when adopting this proposal. Sequence expensive builds before
browser tests on constrained hosts. Reuse valid evidence for unchanged code.
Investigate failures before changing timeouts or weakening assertions.

Report passed, failed, skipped, unrun, and pre-existing checks accurately. An
optional type check that fails must not disappear behind “all checks passed.”
Unit fixtures are not proof of a real Google login, and generic OIDC tests do not
prove every Google-specific policy. Explain the tested boundary.

**Given** a comment-only request, **when** verification finishes, **then** no
application stack was started unless explicitly required by project instructions.

**Given** unrelated existing failures, **when** reporting, **then** identify them
and the evidence that they predate the change; do not repair unrelated systems
or present the failing command as green.

## KEEP-1: Preserve existing authorization and product decisions

**Given** this standards proposal, **when** it is adopted, **then** it does not
itself remove `UsedCode`, rename database columns, change session policy, add
provider scopes, merge app databases, or apply production migrations.

## KEEP-2: Preserve small-task autonomy

**Given** a clear authorized edit, **when** the skills are used, **then** they do
not require another approval merely because it touches auth or a database model.
Only unresolved decisions that materially affect the requested outcome need a
question. Existing permission to perform an action persists across workflow steps.

