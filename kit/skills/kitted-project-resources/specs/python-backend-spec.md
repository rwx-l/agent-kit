# Python Project Spec

Consolidated reference for Python project patterns. Organized by concern, not by
project type. Copy this specification wholesale when adopting it into a project;
keep conditional sections available as the project grows. Apply sections 1–6 as
the shared baseline, with the app/library and capability-specific additions that
apply. Record intentional deviations instead of silently omitting requirements.

The complete Ruff configuration in section 2 is part of that baseline. Adapt
package names, paths, and the Python target version to the project, and enforce
`uv run ruff check .` and `uv run ruff format --check .` in local verification
and CI. A copied specification alone does not enforce its configuration.

**Sources:** template-python (async job), template-fastapi (web API),
template-python-lib (distributable library).

---

## Framework choice (web APIs)

Default to **FastAPI + SQLAlchemy** (section 12 onward). Reject Django unless
an agent reviewing the specific project's requirements deems it absolutely
necessary — e.g. the project needs Django's admin site, its ORM-coupled auth
system, or another batteries-included piece out of the box, and building the
equivalent on FastAPI would cost more than adopting Django's conventions.
"The team knows Django" or "it's more mature" are not sufficient reasons on
their own. When Django is justified, document why in the plan or ADR before
scaffolding.

---

## Versions

Project configuration and lockfiles define versions. Examples are illustrative;
routine upgrades do not require a spec edit.

- Choose compatible stable releases at least seven days old; test and lock updates.
- Document and pin any pre-release exception, such as beta OTel instrumentation.
- Replace placeholders with tested project pins; use image digests for reproducibility.
- Align tooling with the minimum supported Python version and app runtimes across
  development, CI, and deployment. Test libraries on their supported versions.

---

## Secure and defensive coding requirements

These requirements are mandatory for new and changed code. Apply controls to the
capabilities and trust boundaries the change actually touches; a library must
expose the needed limits and cancellation hooks rather than invent an HTTP/auth
layer. Keep this section in the full adopted spec. Examples below need the
project's validation, authorization, and resource limits before production use.
Document exceptions with the affected requirement, rationale, compensating
control, owner, and review/expiry date.

### Trust boundaries and invariants

- Identify the caller, data sensitivity, protected operation, and failure behavior
  before implementing a boundary. Distinguish untrusted requests, messages, files,
  and external responses from already validated internal values. Stored data can
  cross a trust boundary too; revalidate where its producer or integrity is not
  trusted, rather than reparsing every internal value on every call.
- Limit bytes and structural complexity before expensive parsing; then validate
  types, lengths, ranges, finite numbers, enums, and allowed fields. Reject
  ambiguous encodings and duplicate security-sensitive parameters. Define any
  normalization or coercion explicitly and authorize the same canonical value
  that will be used. Reject unknown write fields; allow additive external response
  fields only when the consumed fields are validated and extras cannot affect behavior.
- Pass validated, typed values internally. Use explicit update and response field
  allowlists; never bind arbitrary input to persistence models. Keep domain
  invariants at state changes, with database constraints and atomic transactions
  where concurrency matters. Recheck mutable permissions/state in the transaction
  or enforce them in the write predicate to avoid check-then-use races.
- Validate configuration at startup, including positive limits and relationships
  between settings. Missing security-critical configuration must stop startup;
  development defaults and fake identities must be refused in production.

### Authorization, sessions, and browser boundaries

- Deny access by default through shared guards/dependencies, with explicitly public
  entry points. Authorize each protected operation against the authenticated
  identity, tenant, object, action, and privileged fields, including jobs and bulk
  operations. Enforce this in the server/data-access layer reached by every entry
  point; UI checks, opaque IDs, layouts, and redirects are insufficient.
- Fail closed when authentication or policy dependencies fail; return a safe
  unavailable response rather than permitting access. Use least-privilege service
  identities and database credentials. Keep failed login/account-recovery responses
  generic so they do not reveal account existence.
- Use maintained authentication libraries. For signed tokens, validate signatures,
  permitted algorithms, issuer, audience, expiry, and applicable replay protections.
  Prefer OIDC for login; OAuth access tokens alone are not proof of identity. Use
  library-supported state/nonce validation and PKCE for authorization-code flows. Verify
  webhook signatures over the protocol's exact bytes before acting, with bounded
  timestamp tolerance and atomic replay/deduplication checks.
- Rotate session identifiers on login/privilege changes, enforce expiry and
  server-side revocation on logout, and state the concurrent-session policy.
  Use `Secure` in HTTPS deployments, `HttpOnly`, and appropriate `SameSite`
  cookies; keep session credentials out of browser storage. Protect cookie-based
  mutations with framework CSRF protection or verified tokens and trusted-origin
  checks, including pre-login flows. GET/HEAD must not perform ordinary business
  mutations; authentication callbacks must validate their protocol's single-use state.
- Configure CORS only when needed, with explicit trusted origins for credentials;
  CORS is not authorization or CSRF protection. Trust forwarded host/protocol/IP
  headers only from configured proxies. Use configured canonical origins for
  security-sensitive URLs. Set appropriate CSP, anti-framing, MIME-sniffing, and
  HTTPS transport headers, including on error responses.

### Injection, data exposure, and external access

- Parameterize database values and allowlist dynamic identifiers/sort fields.
  Never interpolate untrusted input into SQL, shell commands, templates, or code.
  Invoke fixed executables without a shell, validate arguments, and use an option
  terminator where supported; argument arrays alone do not prevent option injection.
  Do not evaluate or deserialize executable untrusted input.
- Constrain untrusted file paths to allowed roots. Resolve traversal and symlinks,
  and use safe open/creation primitives to prevent races; a string-prefix check or
  check followed by an ordinary open is insufficient. Use restrictive permissions.
  Bound uploads and archives by bytes, expanded size, nesting, and entry count;
  reject unsafe archive paths/links and keep uploads outside executable/public roots.
- For user-influenced outbound requests, allowlist schemes, destinations, and
  ports. Check all resolved addresses, including IPv6, against allowed networks;
  block private, loopback, link-local, and metadata access unless the integration
  explicitly needs it. Ensure the connection uses the vetted destination to avoid
  DNS rebinding; recheck each redirect or disable redirects. Do not forward
  credentials across origins. Enforce egress limits and retain TLS verification.
- Keep credentials and sensitive data out of source, URLs, logs, telemetry, and
  public errors. Prefer allowlisted structured log fields; redact before export,
  including nested fields and exception text. Do not log whole request/response
  objects. Use safe public error codes/messages and a server-generated correlation
  ID; protected logs must still exclude secrets. Where a protocol requires a
  short-lived code in a URL, scrub it from access logs and referrers.
- Use maintained cryptographic libraries and secure random tokens; use library
  constant-time comparison for secrets after validating type/length. Use a password
  hashing library if passwords are stored, with rotation/revocation plans for keys
  and credentials. Escape output for its destination; sanitize intentionally
  supported rich HTML and validate URL schemes separately from HTML escaping.

### Bounded work and explicit failure handling

- Choose finite, documented per-operation limits for bytes, pages, batches,
  queues, concurrency, and expensive work; enforce them before allocation or side
  effects. Bound decompression and parsing complexity too. Rate-limit sensitive
  operations using a trusted identity/source and shared enforcement when deployed
  across replicas; avoid regex patterns with unbounded backtracking on untrusted input.
- Set I/O and total operation deadlines, covering retries and body consumption.
  Long-lived streams/workers need bounded messages, idle waits, and shutdown grace
  periods rather than an arbitrary lifetime cap. Propagate deadlines and cancellation;
  a timeout or cancelled await does not prove a thread, subprocess, or remote write
  stopped. Clean up resources and reconcile uncertain outcomes before retrying.
- Retry only documented transient failures with bounded attempts, backoff, jitter,
  and an overall budget. Honor `Retry-After` within that budget. Do not blindly
  retry validation, permission, or business failures. Retry mutations only with a
  proven idempotency contract: scope the key to actor/operation, bind it to the
  payload, and store the result atomically. Reuse a replayable request body.
- Catch narrow expected errors and translate them at defined boundaries. Broad
  catches belong at top-level error boundaries that report a safe failure and
  preserve diagnostics. Never convert broken invariants or dependency failures
  into empty success. Document partial-failure semantics; use durable queues or
  an outbox when work must survive the request/process. Close resources in cleanup
  paths, supervise background work, and bound shutdown/drain time.

### Python requirements

- Use type annotations and strict Mypy. For untrusted data use runtime schemas,
  strict fields where coercion is unsafe, and `extra="forbid"` for write payloads.
  Define intentional conversions for textual query/environment values; reject
  booleans as integers and non-finite floats when the domain requires numbers.
  Use explicit runtime checks for security and domain invariants; `assert` can
  disappear under optimization and cannot enforce production correctness.
- Avoid `eval`, `exec`, untrusted `pickle`, and unsafe YAML loaders. `yaml.safe_load`
  prevents object construction but still needs input/complexity limits and schema
  validation. Use `secrets` for security tokens and bound subprocess execution,
  output collection, and termination/cleanup.
- Use context managers for files, clients, sessions, and transactions. Prefer
  `asyncio.TaskGroup` and deadline scopes; bound task creation as well as active
  operations (a semaphore around millions of created tasks does not bound memory).
  Move blocking work off the event loop. Propagate `asyncio.CancelledError` after
  cleanup; cancelling `to_thread` does not stop its underlying thread.
- Keep the complete Ruff baseline, including security rules (`S`), enabled for
  production code. Suppress individual findings only with a local explanation;
  test-only exceptions must not disable application security checks.

### SSO development and testing

For projects with SSO, exercise the production OIDC client/token-validation code
against a real isolated provider. Use the following layers:

| Environment | Authentication setup | Evidence |
| --- | --- | --- |
| Local development | Local Keycloak (default) or Dex | Real login, callback, and logout flows |
| Unit tests | Inject validated principals/claims through test fixtures | Deterministic business authorization and RBAC tests |
| Integration tests and CI | Ephemeral Keycloak/Dex with automated provisioning | Real issuance, discovery/JWKS, token verification, and browser redirects |
| Staging/UAT | Actual provider with an isolated test tenant/app registration | Provider-specific claims, tenant behavior, MFA, and access policies |
| Production | Actual configured provider | Live authentication; never run destructive test scenarios here |

Keycloak suits users, groups, roles, and session testing; Dex suits smaller OIDC
fixtures. A maintained `oidc-provider` harness can generate protocol edge cases;
HTTP mocks such as WireMock can inject endpoint failures. Mocks complement real
protocol integration tests and cannot establish that the OIDC flow works.

- Provision realms, clients, exact redirect/logout URI allowlists, and synthetic
  admin, ordinary, restricted, and disabled users reproducibly. Pin a verified
  provider image/version/digest, isolate CI instances, wait for discovery readiness,
  and clean up state after tests. Follow the container-image policy; document a
  compatibility exception if a suitable hardened provider image is unavailable.
- Start the local provider with Docker or Podman/Compose. Publish development ports
  on loopback only; `start-dev` modes and HTTP issuers are local-test exceptions,
  never production defaults. Generate disposable local/CI credentials; keep them
  out of source, shared logs, and production configuration.
- Configure issuer, client ID, redirect URI, and server-side client credentials
  per environment. The browser and application containers must resolve the same
  canonical issuer; do not disable issuer/TLS validation to fix container routing.
  Use Authorization Code + PKCE, state, and OIDC nonce validation through the auth
  library. Confidential clients keep credentials and sessions on the server;
  bearer-token APIs independently validate access tokens and required scopes.
- Separate the OIDC adapter from application authorization through a validated
  principal (issuer, subject, tenant, roles/scopes). Unit fixtures inject principals
  only through the test harness. Do not ship `AUTH_BYPASS=true`, fake login routes,
  or runtime switches that turn off production authentication.
- Test valid login plus denied consent, mismatched/missing state or nonce, failed
  PKCE, code replay, expired tokens, wrong issuer/audience, invalid signatures,
  disallowed algorithms (including `none`), unknown key IDs, malformed claims,
  and ID-token/access-token confusion. Use a controlled issuer/fault harness for
  invalid tokens a normal provider will not issue; assert rejection before effects.
- Where supported/used, test JWKS rotation and bounded refresh on unknown keys,
  refresh-token rotation/reuse, session expiry, logout and old-session replay,
  missing roles/scopes, disabled users, and cross-user/tenant access. Exercise IdP
  outage/timeouts and fail closed. Local session revocation must take immediate
  effect; document upstream token-revocation propagation and access-token lifetime.
- Run real redirect/callback flows in browser integration tests and fail CI on auth
  regressions. Local providers do not reproduce Entra/Okta/Google-specific policies;
  verify those against the isolated actual-provider tenant before release. Treat
  unsupported features as explicit coverage gaps, not passing tests.

### Required verification

For each changed boundary, record applicable controls, concrete limits, and the
commands/tests that prove them. Test both accepted and rejected behavior; select
cases for the changed capability rather than building unused security machinery:

- Validation: malformed, unknown/duplicate fields, empty, zero, negative,
  non-finite, boundary-size, and oversized values where applicable.
- Access: missing/expired/revoked credentials, wrong role/tenant/object, and auth
  dependency outage; prove rejected requests cause no protected read/write/effect.
- State/work: concurrent writes, duplicate delivery/replay, idempotency-key payload
  mismatch, timeout, cancellation, retry exhaustion, partial failure, and cleanup.
- Exposure: safe errors and no secrets in logs/telemetry/responses; test browser
  bundles, CSRF, redirects, and cache isolation when those surfaces change.

Use deterministic fake clocks/transports for failure paths and real database or
framework integration tests for constraints, transactions, and middleware. Avoid
assertions that only prove a mocked validator or guard was called.

Run Ruff lint/format checks, strict Mypy, and relevant Pytest suites locally and
in CI. Run secret detection, dependency vulnerability scanning, and SAST in CI, following the project's security thresholds (agent-kit baseline: high/critical
dependency findings block; new SAST findings above the project threshold block).
Use maintained dependencies and frozen lockfile installs. Review scanner results
and narrow, expiring suppressions; missing/failed scans are not a pass. Static
checks complement the behavioral evidence above.

---

## 1. Project skeleton

### Directory layout

```
myproject/
  pyproject.toml
  uv.lock
  Makefile
  .python-version          # e.g. "3.14"
  .pre-commit-config.yaml
  .releaserc.yml
  .gitignore
  .env.example             # apps only (not libraries)
  .editorconfig            # optional, good for libraries
  src/
    mypackage/
      __init__.py
      ...
  tests/
    __init__.py
    test_*.py
```

Libraries use `src/mylib/`, apps use `src/app/`. Always `src/` layout — never
flat. Group application code by business capability (section 13).

### pyproject.toml — shared foundation

Add dependencies with `uv add` / `uv add --dev`; review bounds and commit `uv.lock`.

```toml
[project]
name = "myproject"
version = "0.1.1"
description = "..."
readme = "README.md"
requires-python = ">=3.14"
authors = [{ name = "Your Name", email = "you@example.com" }]
dependencies = []

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/mypackage"]

[dependency-groups]
dev = [
    "pytest",
    "pytest-cov",
    "ruff",
    "mypy",
    "pre-commit",
]

[tool.uv]
exclude-newer = "7 days"
```

**For async apps**, add to dev deps:

```toml
"pytest-asyncio",
```

**For libraries**, add to dev deps:

```toml
"build",
"twine",
```

**For libraries**, add sdist config and PyPI metadata:

```toml
[project.urls]
Homepage = "https://..."
Repository = "https://..."

[project.keywords]
keywords = ["..."]

[project.classifiers]
classifiers = [
    "Development Status :: 4 - Beta",
    "Programming Language :: Python :: 3.14",
]

[tool.hatch.build.targets.sdist]
include = ["/src", "/tests", "/LICENSE", "/README.md", "/pyproject.toml"]
```

---

## 2. Ruff (linting + formatting)

```toml
[tool.ruff]
line-length = 100
target-version = "py314"

[tool.ruff.lint]
# extend-select adds to Ruff's defaults.
extend-select = [
    "I", "UP", "B", "SIM", "C4", "RET", "PIE", "PTH", "DTZ", "G",
    "A", "ARG", "BLE", "S", "PGH", "RUF", "TRY", "T20",
    "PLC0415", "C901",
]
ignore = ["E501"]  # line length handled by formatter

[tool.ruff.lint.isort]
known-first-party = ["mypackage"]

[tool.ruff.lint.per-file-ignores]
"server/tests/**" = ["S101", "ARG", "PLR2004"]
```

Disable `T20` for CLI tools and scripts by adding per-file ignores for their actual paths; printing is expected there. Keep `T20` enabled for service and library code.
Match the test ignore path to the project layout (`server/tests/**` here, or `tests/**` for a standalone backend).

**For projects with generated code** (e.g. OpenAPI codegen), merge the following entry into the existing per-file-ignores table and add the formatter exclusion:

```toml
[tool.ruff.lint.per-file-ignores]
"src/app/generated/**/*.py" = ["E501", "UP", "I001"]

[tool.ruff.format]
exclude = ["src/app/generated/**"]
```

---

## 3. Mypy (type checking)

```toml
[tool.mypy]
python_version = "3.14"
strict = true

[[tool.mypy.overrides]]
module = "tests.*"
disallow_untyped_defs = false
```

**When using Pydantic** (apps, not libraries), add the plugin:

```toml
plugins = ["pydantic.mypy"]
```

**When using codegen** (generated Pydantic models), relax typing on generated code:

```toml
[[tool.mypy.overrides]]
module = "app.generated.*"
disallow_untyped_defs = false
```

---

## 4. Pytest

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = "test_*.py"
python_classes = "Test*"
python_functions = "test_*"
addopts = [
    "-v",
    "--strict-markers",
    "--cov=mypackage",
    "--cov-report=term-missing",
    "--cov-report=html",
    "--cov-report=xml",
]
```

**For async apps**, add:

```toml
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "function"
```

**For web APIs with unit/integration split**, add markers:

```toml
markers = [
    "unit: fast tests with no HTTP (models, utils)",
    "integration: tests that exercise the HTTP stack",
]
```

### Coverage config

```toml
[tool.coverage.run]
source = ["mypackage"]
omit = ["tests/*", "*/migrations/*"]

[tool.coverage.report]
exclude_lines = [
    "pragma: no cover",
    "def __repr__",
    "if __name__ == .__main__.:",
    "raise AssertionError",
    "raise NotImplementedError",
    "if TYPE_CHECKING:",
]
```

### Auto-applying markers by path (conftest.py)

_Source: template-fastapi_

```python
# tests/conftest.py
def pytest_configure(config):
    config.addinivalue_line("markers", "unit: fast tests with no HTTP")
    config.addinivalue_line("markers", "integration: tests that exercise the HTTP stack")

def pytest_collection_modifyitems(items):
    for item in items:
        if "/unit/" in str(item.fspath):
            item.add_marker("unit")
        elif "/integration/" in str(item.fspath):
            item.add_marker("integration")
```

---

## 5. Pre-commit hooks

Match hook tools and Pydantic to project versions. Hook environments are separate
from `uv.lock`; review their pins and release ages separately.

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: "<RUFF_REV>"
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format

  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: "<PRE_COMMIT_HOOKS_REV>"
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
      - id: check-json
      - id: check-toml
      - id: check-merge-conflict
      - id: detect-private-key

  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: "<MYPY_REV>"
    hooks:
      - id: mypy
        additional_dependencies: [pydantic]
        args: [] # strict config and python_version come from pyproject.toml
```

---

## 6. Makefile

```makefile
.PHONY: help
help: ## Display this help message
	@awk 'BEGIN {FS = ":.*##"; printf "\nUsage:\n  make \033[36m<target>\033[0m\n"} /^[a-zA-Z_-]+:.*?##/ { printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2 } /^##@/ { printf "\n\033[1m%s\033[0m\n", substr($$0, 5) } ' $(MAKEFILE_LIST)

.DEFAULT_GOAL := help

##@ Development

.PHONY: install
install: ## Install dependencies
	uv sync

.PHONY: install-dev
install-dev: ## Install with dev dependencies
	uv sync --all-extras

##@ Code Quality

.PHONY: format
format: ## Format code
	uv run ruff format .

.PHONY: format-check
format-check: ## Check formatting (CI gate)
	uv run ruff format --check .

.PHONY: lint
lint: ## Lint code
	uv run ruff check .

.PHONY: lint-fix
lint-fix: ## Lint and auto-fix
	uv run ruff check --fix .

.PHONY: typecheck
typecheck: ## Type check
	uv run mypy src/mypackage

.PHONY: check
check: format-check lint typecheck ## All quality checks

##@ Testing

.PHONY: test
test: ## Run tests
	uv run pytest

.PHONY: test-coverage
test-coverage: ## Tests with coverage
	uv run pytest --cov --cov-report=term-missing

.PHONY: clean
clean: ## Clean artifacts
	@rm -rf .pytest_cache .ruff_cache .mypy_cache htmlcov .coverage
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete

.PHONY: verify
verify: check test ## All checks + tests
```

**Additional targets for apps:**

```makefile
.PHONY: run
run: ## Run the application
	uv run python -m app.main

.PHONY: container-build
container-build: ## Build container image
	podman build -t myapp:latest .

.PHONY: container-up
container-up: ## Start with podman compose
	podman compose up -d

.PHONY: container-down
container-down: ## Stop services
	podman compose down
```

**Additional targets for web APIs:**

```makefile
.PHONY: test-unit
test-unit: ## Unit tests only
	uv run pytest -m unit

.PHONY: test-integration
test-integration: ## Integration tests only
	uv run pytest -m integration

.PHONY: gen-openapi
gen-openapi: ## Generate Pydantic models from OpenAPI spec
	uv run datamodel-codegen \
		--input docs/openapi.yml \
		--output src/app/generated/openapi/models.py \
		--output-model-type pydantic_v2.BaseModel \
		--target-python-version 3.14 \
		--use-standard-collections \
		--use-union-operator \
		--field-constraints \
		--use-double-quotes \
		--collapse-root-models \
		--disable-timestamp

.PHONY: spec-diff
spec-diff: ## Verify generated models match the spec
	@cp src/app/generated/openapi/models.py /tmp/models_backup.py
	@$(MAKE) gen-openapi
	@diff -u /tmp/models_backup.py src/app/generated/openapi/models.py || \
		(cp /tmp/models_backup.py src/app/generated/openapi/models.py && \
		echo "ERROR: Generated models are out of date. Run 'make gen-openapi'." && exit 1)
	@cp /tmp/models_backup.py src/app/generated/openapi/models.py
```

**Additional targets for libraries:**

```makefile
.PHONY: build
build: ## Build the package
	uv run python -m build

.PHONY: clean-build
clean-build: ## Remove build artifacts
	rm -rf dist/ build/ *.egg-info
```

---

## 7. Pydantic Settings (app configuration)

_Source: template-python, template-fastapi_

```python
# src/app/core/config.py
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    service_name: str = "myapp"
    service_version: str = "0.0.1"
    service_env: str = "development"
    debug: bool = False
    log_level: str = "INFO"

    # OpenTelemetry
    otel_enabled: bool = True
    otel_exporter_otlp_endpoint: str = ""
    otel_metric_export_interval_ms: int = 60000

@lru_cache
def get_settings() -> Settings:
    return Settings()
```

**Web API additions:**

```python
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    api_v1_prefix: str = "/api/v1"

    # CORS
    cors_origins: list[str] = []  # opt in with explicit trusted origins
    cors_allow_credentials: bool = False  # enable only for credentialed cross-origin use
    cors_allow_methods: list[str] = ["GET"]  # add only methods the browser client needs
    cors_allow_headers: list[str] = ["Content-Type", "X-CSRF-Token"]

    # OpenAPI validation
    openapi_validation_enabled: bool = True
    openapi_validate_responses: bool = True
```

---

## 8. Structured logging (structlog)

_Source: template-python, template-fastapi (identical)_

```python
# src/app/core/logging.py
import logging
import sys
import structlog

def configure_logging(level: str = "INFO", *, debug: bool = False) -> None:
    shared_processors: list[structlog.types.Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]

    structlog.configure(
        processors=[
            *shared_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    if debug:
        renderer: structlog.types.Processor = structlog.dev.ConsoleRenderer()
    else:
        renderer = structlog.processors.JSONRenderer()

    formatter = structlog.stdlib.ProcessorFormatter(
        processors=[
            structlog.stdlib.ProcessorFormatter.remove_processors_meta,
            renderer,
        ],
        foreign_pre_chain=shared_processors,
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
```

Key design decisions:

- Routes through stdlib logging (not native structlog sinks) for OTel LoggingHandler compatibility
- `foreign_pre_chain` uses the same shared processors so non-structlog loggers get the same formatting
- Debug mode: colorized console. Production: JSON to stdout.

---

## 9. OpenTelemetry (traces, metrics, logs)

_Source: template-python (standalone), template-fastapi (web variant)_

### Dependencies

```toml
dependencies = [
    "opentelemetry-api",
    "opentelemetry-sdk",
    "opentelemetry-exporter-otlp",
]
```

**For web APIs**, also add:

```toml
    "opentelemetry-instrumentation-fastapi",
    "openapi-core",   # runtime request/response validation against OpenAPI spec
    "pyyaml",
```

### Standalone app telemetry (jobs, workers, scripts)

```python
# src/app/core/telemetry.py
import atexit
import logging
import signal
import sys
from types import FrameType

import structlog
from opentelemetry import _logs, metrics, trace
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from app.core.config import Settings

logger = structlog.get_logger()

_tracer_provider: TracerProvider | None = None
_meter_provider: MeterProvider | None = None
_logger_provider: LoggerProvider | None = None
_shutdown_complete: bool = False


def setup_telemetry(settings: Settings) -> None:
    global _tracer_provider, _meter_provider, _logger_provider

    if not settings.otel_enabled:
        return
    if not settings.otel_exporter_otlp_endpoint:
        logger.warning("otel_no_endpoint",
            msg="OTEL enabled but OTEL_EXPORTER_OTLP_ENDPOINT is not set")
        return

    resource = Resource.create({
        "service.name": settings.service_name,
        "service.version": settings.service_version,
        "deployment.environment": settings.service_env,
    })

    # Traces
    _tracer_provider = TracerProvider(resource=resource)
    _tracer_provider.add_span_processor(
        BatchSpanProcessor(OTLPSpanExporter(endpoint=settings.otel_exporter_otlp_endpoint)))
    trace.set_tracer_provider(_tracer_provider)

    # Metrics
    metric_reader = PeriodicExportingMetricReader(
        OTLPMetricExporter(endpoint=settings.otel_exporter_otlp_endpoint),
        export_interval_millis=settings.otel_metric_export_interval_ms)
    _meter_provider = MeterProvider(resource=resource, metric_readers=[metric_reader])
    metrics.set_meter_provider(_meter_provider)

    # Logs
    _logger_provider = LoggerProvider(resource=resource)
    _logger_provider.add_log_record_processor(
        BatchLogRecordProcessor(OTLPLogExporter(endpoint=settings.otel_exporter_otlp_endpoint)))
    _logs.set_logger_provider(_logger_provider)
    logging.getLogger().addHandler(
        LoggingHandler(level=logging.NOTSET, logger_provider=_logger_provider))

    # Register shutdown for standalone processes
    atexit.register(shutdown_telemetry)
    signal.signal(signal.SIGTERM, _signal_handler)
    signal.signal(signal.SIGINT, _signal_handler)


def _signal_handler(signum: int, _frame: FrameType | None) -> None:
    shutdown_telemetry()
    sys.exit(0)


def shutdown_telemetry() -> None:
    global _shutdown_complete
    if _shutdown_complete:
        return
    for provider in (_logger_provider, _tracer_provider, _meter_provider):
        if provider:
            provider.force_flush()
            provider.shutdown()
    _shutdown_complete = True


def get_tracer(name: str) -> trace.Tracer:
    return trace.get_tracer(name)

def get_meter(name: str) -> metrics.Meter:
    return metrics.get_meter(name)
```

### Web API telemetry (FastAPI variant)

Differences from standalone:

- Split into `setup_telemetry_providers()` (before app creation) and `instrument_app()` (after)
- No atexit/signal handlers — shutdown managed by FastAPI lifespan
- No idempotency guard on shutdown (lifespan calls it exactly once)

```python
# src/app/core/telemetry.py (web API version)
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

def setup_telemetry_providers(settings: Settings) -> None:
    # ... same Resource + TracerProvider + MeterProvider + LoggerProvider setup ...
    # but NO atexit/signal registration

def instrument_app(app: FastAPI, settings: Settings) -> None:
    if not settings.otel_enabled:
        return
    FastAPIInstrumentor.instrument_app(app)

def shutdown_telemetry() -> None:
    # Same flush + shutdown, no idempotency guard needed
    for provider in (_logger_provider, _tracer_provider, _meter_provider):
        if provider:
            provider.force_flush()
            provider.shutdown()
```

### Custom metrics

_Source: template-python_

```python
tracer = get_tracer(__name__)
meter = get_meter(__name__)

job_counter = meter.create_counter(
    name="job.executions", description="Number of job executions", unit="1")
job_duration = meter.create_histogram(
    name="job.duration", description="Duration of job execution", unit="ms")
items_processed = meter.create_counter(
    name="job.items_processed", description="Number of items processed", unit="1")

# Recording:
job_counter.add(1, {"job.status": "success"})
job_duration.record(duration_ms, {"job.status": "success"})
```

### Compose with OTel backend (podman compose)

The all-in-one ClickStack vendor appliance below is a compatibility exception for this local observability setup. Prefer a suitable DHI when the catalog offers an equivalent; otherwise record the vendor dependency and pin its digest under the [container image policy](../references/container-images.md).

```yaml
services:
  app:
    build: .
    environment:
      OTEL_ENABLED: "true"
      OTEL_EXPORTER_OTLP_ENDPOINT: http://clickstack:4317
    depends_on:
      - clickstack

  clickstack:
    image: clickhouse/clickstack-local:<CLICKSTACK_TAG>@sha256:<CLICKSTACK_DIGEST>
    ports:
      - "8080:8080" # Grafana UI
      - "4317:4317" # OTLP gRPC
      - "4318:4318" # OTLP HTTP
```

---

## 10. Asyncio patterns (structured concurrency)

_Source: template-python_

### TaskGroup with timeout and semaphore

```python
import asyncio
from contextlib import nullcontext

async def process_item(
    item_id: int, client: httpx.AsyncClient,
    semaphore: asyncio.Semaphore | None = None,
) -> dict:
    async with semaphore if semaphore else nullcontext():
        # ... do work with client ...
        pass

async def process_batch(
    num_items: int, timeout_seconds: float = 30.0, max_concurrent: int = 10,
) -> list[dict]:
    semaphore = asyncio.Semaphore(max_concurrent)

    async with asyncio.timeout(timeout_seconds):
        async with get_http_client(max_connections=max_concurrent) as client:
            async with asyncio.TaskGroup() as tg:
                tasks = [
                    tg.create_task(process_item(i, client, semaphore))
                    for i in range(num_items)
                ]
            return [task.result() for task in tasks]
```

Key points:

- `TaskGroup` > `asyncio.gather(return_exceptions=True)` — if any task fails, all
  others are cancelled (structured concurrency)
- `asyncio.timeout()` wraps the entire group to prevent hanging
- `Semaphore` limits concurrent operations (prevents resource exhaustion)
- Collect results AFTER the TaskGroup context exits (all tasks guaranteed complete)

### Graceful shutdown with signal handling

```python
import asyncio
import signal
from contextlib import suppress

_shutdown_event: asyncio.Event | None = None

def _get_shutdown_event() -> asyncio.Event:
    global _shutdown_event
    if _shutdown_event is None:
        _shutdown_event = asyncio.Event()
    return _shutdown_event

def _handle_signal(sig: signal.Signals) -> None:
    _get_shutdown_event().set()

async def run_with_graceful_shutdown() -> None:
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, _handle_signal, sig)

    main_task = asyncio.create_task(main())
    shutdown_event = _get_shutdown_event()

    done, pending = await asyncio.wait(
        [main_task, asyncio.create_task(shutdown_event.wait())],
        return_when=asyncio.FIRST_COMPLETED,
    )

    if shutdown_event.is_set() and not main_task.done():
        main_task.cancel()
        with suppress(asyncio.CancelledError):
            await main_task

    for task in pending:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task

if __name__ == "__main__":
    asyncio.run(run_with_graceful_shutdown())
```

### ExceptionGroup handling

```python
try:
    results = await process_batch(...)
except TimeoutError:
    sys.exit(1)
except asyncio.CancelledError:
    raise  # always re-raise
except ExceptionGroup as eg:
    for exc in eg.exceptions:
        logger.error("task_failed", error=str(exc))
    sys.exit(1)
```

---

## 11. HTTP client utilities

_Source: template-python_

This helper is for small, trusted integration responses. Validate the destination
before calling it; this is not an SSRF filter. Use a bounded streaming adapter for
large or untrusted response bodies. Automatic retries are limited to GET/HEAD;
mutations need a separate, explicit idempotency contract.

```python
# src/app/core/http.py
import asyncio
import math
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from random import SystemRandom

import httpx

from app.core.config import get_settings

_jitter = SystemRandom()

@asynccontextmanager
async def get_http_client(
    timeout: float = 30.0, max_connections: int = 100,
) -> AsyncGenerator[httpx.AsyncClient]:
    if not math.isfinite(timeout) or timeout <= 0 or max_connections < 1:
        raise ValueError("HTTP timeout and connection limit must be positive")
    settings = get_settings()
    limits = httpx.Limits(
        max_connections=max_connections,
        max_keepalive_connections=min(20, max_connections),
    )
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(timeout),
        limits=limits,
        follow_redirects=False,
        headers={"User-Agent": f"{settings.service_name}/{settings.service_version}"},
    ) as client:
        yield client


async def retry_with_backoff[T](
    coro_func: Callable[..., Awaitable[T]], *args: object,
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    total_timeout: float = 30.0,
    **kwargs: object,
) -> T:
    # Caller must establish that the operation and its arguments are replay-safe.
    if isinstance(max_retries, bool) or not isinstance(max_retries, int) or max_retries < 0:
        raise ValueError("max_retries must be a nonnegative integer")
    if any(not math.isfinite(value) or value <= 0
           for value in (base_delay, max_delay, total_timeout)):
        raise ValueError("Delays and total timeout must be finite and positive")
    delay = min(base_delay, max_delay)
    async with asyncio.timeout(total_timeout):
        for attempt in range(max_retries + 1):
            try:
                return await coro_func(*args, **kwargs)
            except (httpx.ConnectError, httpx.TimeoutException):
                if attempt == max_retries:
                    raise
                await asyncio.sleep(_jitter.uniform(0, delay))
                delay = min(delay * 2, max_delay)
    raise RuntimeError("Retry loop exited without a result")


async def fetch_with_retry(
    url: str, method: str = "GET", max_retries: int = 3,
    timeout: float = 30.0, total_timeout: float = 30.0,
) -> httpx.Response:
    method = method.upper()
    if method not in {"GET", "HEAD"}:
        raise ValueError("Automatic retries require GET or HEAD")
    async with get_http_client(timeout=timeout) as client:
        response = await retry_with_backoff(
            client.request, method, url,
            max_retries=max_retries, total_timeout=total_timeout,
        )
        response.raise_for_status()
        return response
```

Key design decisions:

- The client is closed on success, failure, or cancellation. For repeated calls,
  reuse a client owned by the application lifespan to obtain connection pooling.
- Full random jitter and capped doubling prevent synchronized retry storms;
  one total deadline covers attempts, body reads, and backoff.
- Only connection/timeout failures are retried. HTTP errors are raised, not
  silently treated as success; retries of 429/503 need a service-specific policy
  with bounded `Retry-After` handling.
- Cancellation propagates naturally because `CancelledError` is not caught.
  This does not establish that the upstream operation stopped.

---

## 12. FastAPI app factory

_Source: template-fastapi_

```python
# src/app/main.py
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app import health
from app.users import routes as users

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    logger.info("starting", service=settings.service_name)
    yield
    logger.info("shutting_down")
    shutdown_telemetry()

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.service_name,
        version=settings.service_version,
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        lifespan=lifespan,
    )

    instrument_app(app, settings)

    app.add_middleware(CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers)

    add_request_logging_middleware(app)

    # Exception handlers (see section 14)
    # ...

    if settings.openapi_validation_enabled:
        add_openapi_validation_middleware(app,
            validate_responses=settings.openapi_validate_responses)

    app.include_router(health.router)
    app.include_router(users.router, prefix=settings.api_v1_prefix)

    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=settings.debug)
```

---

## 13. Capabilities with internal layers (web API)

Group code by what the application does, not by technical layer. A capability
is whatever feature area the app actually has — `users`/`billing` for a SaaS
tool, `matchmaking`/`inventory` for a game backend, `accounts`/`transfers` for
a finance app, `recipes`/`meal-plans` for a foodie app, `wardrobe`/`outfits`
for a fashion app. The pattern is domain-agnostic; the code samples below use
`users`/`billing` only to keep the snippets concrete — swap in whatever
capabilities your app actually has. Keep routes, schemas, domain behavior, and
persistence together inside each capability; add layers only when needed.

```text
src/app/
  main.py                  # assembles the app and capability routers
  health.py                # service health/readiness routes
  <capability_a>/
    routes.py              # HTTP handling
    schemas.py             # request/response validation and serialization
    models.py              # domain data and behavior
    service.py             # coordinates use cases
    repository.py          # persistence
    dependencies.py        # capability-specific dependency wiring
  <capability_b>/
    routes.py
    service.py             # start small; add files as responsibilities grow
  generated/               # shared generated API contract; never edit by hand
    openapi/models.py
  core/                    # shared technical infrastructure only
    config.py
    exceptions.py
    request_logging.py
    openapi_validation.py
    telemetry.py
    logging.py

tests/
  unit/
    <capability_a>/test_models.py
    <capability_b>/test_service.py
  integration/
    <capability_a>/
      conftest.py
      test_routes.py
    <capability_b>/test_routes.py
```

- Within a capability: **Route -> Service -> Repository**. Domain models own
  domain decisions; schemas handle the HTTP boundary.
- A small capability can start in one module. The tree illustrates responsibilities,
  not a mandatory set of files.
- The six files above are a starting point, not a ceiling. Add more files to a
  capability as its own responsibilities grow — split by what the capability
  needs, not to match another capability's file count. Common additions:
  `events.py` (domain events/pub-sub), `tasks.py` (background/async jobs),
  `validators.py` (complex validation logic pulled out of schemas), `client.py`
  (a wrapped external API or third-party SDK), `constants.py` or `enums.py`
  (domain-specific lookup values), or a `service/` package split into multiple
  modules once one `service.py` gets unwieldy. A game backend's `matchmaking/`
  might need `queue.py` and `ranking.py`; a finance app's `transfers/` might
  need `ledger.py` and `fraud_checks.py`. Keep each new file inside the
  capability it belongs to — don't let it migrate into `core/` just because
  it's shared code if it's still capability-specific.
- Cross-capability calls use an explicit public interface; do not reach into another
  capability's repository or tables. Keep capability-specific logic out of `core/`.
- Capability folders can share one application process and database. Separate
  deployments or stores are architectural decisions, not folder requirements.
- For existing projects, adopt a different layout through a scoped migration.

### Domain model (dataclass)

```python
# src/app/users/models.py
from dataclasses import dataclass, field
from datetime import UTC, datetime

@dataclass
class User:
    id: int
    email: str
    name: str
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
```

### Schema override (bridging generated models to dataclasses)

```python
# src/app/users/schemas.py
from pydantic import ConfigDict
from app.generated.openapi.models import User as GeneratedUser
from app.generated.openapi.models import UserCreate, UserUpdate

__all__ = ["UserCreate", "UserResponse", "UserUpdate"]

class UserResponse(GeneratedUser):
    model_config = ConfigDict(from_attributes=True)
```

`from_attributes=True` lets Pydantic serialize dataclass instances as if they were
dicts. Create/Update schemas pass through unchanged from codegen.

### Repository (data access)

In-memory for illustration. For a PostgreSQL-backed repository (SQLAlchemy +
Alembic), see **data-modelling-spec.md** §3.

```python
# src/app/users/repository.py
from datetime import UTC, datetime
from app.users.models import User
from app.users.schemas import UserCreate, UserUpdate

class UserRepository:
    def __init__(self) -> None:
        self._users: dict[int, User] = {}
        self._next_id: int = 1

    async def get_by_id(self, user_id: int) -> User | None:
        return self._users.get(user_id)

    async def create(self, user_data: UserCreate) -> User:
        user = User(id=self._next_id, email=user_data.email, name=user_data.name)
        self._users[user.id] = user
        self._next_id += 1
        return user

    async def update(self, user: User, user_data: UserUpdate) -> User:
        for field, value in user_data.model_dump(exclude_unset=True).items():
            setattr(user, field, value)
        user.updated_at = datetime.now(UTC)
        return user

    async def delete(self, user: User) -> None:
        self._users.pop(user.id, None)
```

### Service (use-case coordination)

```python
# src/app/users/service.py
from app.core.exceptions import ConflictError
from app.users.models import User
from app.users.repository import UserRepository
from app.users.schemas import UserCreate

class UserService:
    def __init__(self, repository: UserRepository) -> None:
        self.repository = repository

    async def create_user(self, user_data: UserCreate) -> User:
        existing = await self.repository.get_by_email(user_data.email)
        if existing:
            raise ConflictError(f"User with email '{user_data.email}' already exists")
        return await self.repository.create(user_data)
```

### Dependency injection

```python
# src/app/users/dependencies.py
from typing import Annotated
from fastapi import Depends
from app.users.repository import UserRepository

_user_repository = UserRepository()

def get_user_repository() -> UserRepository:
    return _user_repository

UserRepositoryDep = Annotated[UserRepository, Depends(get_user_repository)]
```

Test overrides via `app.dependency_overrides[get_user_repository] = lambda: test_repo`.

### Route with error response declarations

```python
# src/app/users/routes.py
from typing import Any
from fastapi import APIRouter, status
from app.users.dependencies import UserRepositoryDep
from app.users.schemas import UserCreate, UserResponse
from app.users.service import UserService

router = APIRouter(prefix="/users", tags=["users"])

_error_responses: dict[int | str, dict[str, Any]] = {
    400: {"model": ErrorResponse, "description": "Invalid input"},
    404: {"model": ErrorResponse, "description": "Resource not found"},
    409: {"model": ErrorResponse, "description": "Resource conflict"},
    422: {"model": ErrorResponse, "description": "Validation error"},
    500: {"model": ErrorResponse, "description": "Internal server error"},
}

def _errors(*codes: int) -> dict[int | str, dict[str, Any]]:
    return {c: _error_responses[c] for c in codes}

@router.get("", response_model=list[UserResponse], responses=_errors(500))
async def list_users(repository: UserRepositoryDep, skip: int = 0, limit: int = 100):
    service = UserService(repository)
    users = await service.get_users(skip=skip, limit=limit)
    return [UserResponse.model_validate(user) for user in users]

@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED,
             responses=_errors(409, 422, 500))
async def create_user(user_data: UserCreate, repository: UserRepositoryDep):
    service = UserService(repository)
    user = await service.create_user(user_data)
    return UserResponse.model_validate(user)
```

---

## 14. Exception handling (web API)

_Source: template-fastapi_

### Exception hierarchy

```python
# src/app/core/exceptions.py
class AppException(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)

class NotFoundError(AppException):
    def __init__(self, resource: str, identifier: str) -> None:
        super().__init__(404, f"{resource} with identifier '{identifier}' not found")

class BadRequestError(AppException):
    def __init__(self, detail: str) -> None:
        super().__init__(400, detail)

class ConflictError(AppException):
    def __init__(self, detail: str) -> None:
        super().__init__(409, detail)
```

### Three exception handlers

```python
@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    # Validator messages, locations, and input/context may contain submitted secrets.
    return JSONResponse(status_code=422, content={"detail": "Invalid request"})

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled_exception", method=request.method, path=str(request.url.path))
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})
```

All errors return `{"detail": "..."}` — consistent shape for clients.
`AppException.detail` must be an application-owned public message, never a raw
exception or submitted value. If field errors are needed, map only known schema
fields/error kinds to fixed public messages. Configure exception-log redaction
before exporting diagnostics; access-controlled logs can still leak secrets.

---

## 15. Middleware (web API)

### Request logging

_Source: template-fastapi_

```python
# src/app/core/request_logging.py
import time
import structlog
from fastapi import FastAPI, Request, Response

logger = structlog.get_logger("app.access")
_SKIP_PATHS = {"/health", "/ready"}

def add_request_logging_middleware(app: FastAPI) -> None:
    @app.middleware("http")
    async def request_logging_middleware(request: Request, call_next) -> Response:
        if request.url.path in _SKIP_PATHS:
            return await call_next(request)

        start = time.perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.exception("http_request", method=request.method,
                path=request.url.path, status_code=500, duration_ms=round(duration_ms, 1))
            raise
        else:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.info("http_request", method=request.method,
                path=request.url.path, status_code=response.status_code,
                duration_ms=round(duration_ms, 1))
            return response
```

### OpenAPI validation

_Source: template-fastapi_

```python
# src/app/core/openapi_validation.py
from pathlib import Path
import yaml
from openapi_core import OpenAPI

_SPEC_PATH = Path(__file__).resolve().parents[3] / "docs" / "openapi.yml"

def _load_spec() -> OpenAPI | None:
    if not _SPEC_PATH.exists():
        return None
    with open(_SPEC_PATH) as f:
        spec_dict = yaml.safe_load(f)
    spec_dict["servers"] = [{"url": "/"}]  # host-agnostic matching
    return OpenAPI.from_dict(spec_dict)

def add_openapi_validation_middleware(app: FastAPI, *, validate_responses: bool = False) -> None:
    openapi = _load_spec()
    if openapi is None:
        return

    @app.middleware("http")
    async def openapi_validation_middleware(request: Request, call_next) -> Response:
        from openapi_core.contrib.starlette import StarletteOpenAPIRequest
        from openapi_core.exceptions import OpenAPIError
        from openapi_core.templating.paths.exceptions import PathNotFound

        try:
            body = await request.body()
            openapi_request = StarletteOpenAPIRequest(request, body=body)
            openapi.validate_request(openapi_request)
        except PathNotFound:
            return await call_next(request)  # skip paths not in spec
        except OpenAPIError as exc:
            return JSONResponse(status_code=422, content={"detail": str(exc)})

        response = await call_next(request)

        if validate_responses:
            # Read full response body for validation
            response_body = b""
            async for chunk in response.body_iterator:
                response_body += chunk.encode() if isinstance(chunk, str) else chunk
            try:
                from openapi_core.contrib.starlette import StarletteOpenAPIResponse
                from starlette.responses import Response as StarletteResponse
                raw = StarletteResponse(content=response_body,
                    status_code=response.status_code, headers=dict(response.headers))
                openapi.validate_response(openapi_request, StarletteOpenAPIResponse(raw))
            except OpenAPIError as exc:
                logger.warning("Response validation failed: %s", exc)
            return Response(content=response_body, status_code=response.status_code,
                headers=dict(response.headers), media_type=response.media_type)

        return response
```

---

## 16. Integration test fixtures (web API)

_Source: template-fastapi_

```python
# tests/conftest.py
def pytest_configure(config):
    config.addinivalue_line("markers", "unit: fast tests with no HTTP")
    config.addinivalue_line("markers", "integration: tests that exercise the HTTP stack")

def pytest_collection_modifyitems(items):
    for item in items:
        if "/unit/" in str(item.fspath):
            item.add_marker("unit")
        elif "/integration/" in str(item.fspath):
            item.add_marker("integration")

# tests/integration/users/conftest.py
import pytest
from httpx import ASGITransport, AsyncClient
from starlette.testclient import TestClient
from app.main import create_app
from app.users.dependencies import get_user_repository
from app.users.repository import UserRepository

@pytest.fixture
def test_repository():
    return UserRepository()

@pytest.fixture
def app(test_repository):
    app = create_app()
    app.dependency_overrides[get_user_repository] = lambda: test_repository
    return app

@pytest.fixture
def client(app):
    return TestClient(app)

@pytest.fixture
async def async_client(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
```

Each test gets a fresh repository via fixture — no test interference.

---

## 17. Container image (multi-stage build)

_Source: template-python, template-fastapi_

Default to [Docker Hardened Images](../references/container-images.md). Build with Docker or Podman; this `Containerfile` uses standard Dockerfile syntax. Authenticate to `dhi.io` before pulling. Replace the placeholders with verified tags/digests for matching Python versions and OS families; use the project's Python version (3.14 here) when available, or document a compatibility exception.

```dockerfile
FROM dhi.io/python:<PYTHON_DEV_TAG>@sha256:<PYTHON_DEV_DIGEST> AS deps
USER root
WORKDIR /app
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy
RUN python -m pip install --no-cache-dir "uv==<UV_VERSION>"
COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

FROM dhi.io/python:<PYTHON_RUNTIME_TAG>@sha256:<PYTHON_RUNTIME_DIGEST> AS runner
WORKDIR /app
COPY --from=deps --chown=65532:65532 /app/.venv /app/.venv
COPY --chown=65532:65532 src/ ./src/
USER 65532:65532
ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
ARG SERVICE_VERSION
ENV SERVICE_VERSION=${SERVICE_VERSION}
# Clear inherited entrypoints so the explicit commands below run directly.
ENTRYPOINT []
```

**For batch jobs:**

```dockerfile
CMD ["python", "-m", "app.main"]
```

**For web servers:**

```dockerfile
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Key decisions:

- DHI dev stage installs dependencies; the final DHI runtime contains no uv, compiler, or build-stage package manager.
- The virtual environment uses the image's Python (`UV_PYTHON_DOWNLOADS=never`). Match builder/runtime interpreter paths and shared libraries before copying it.
- `uv sync --frozen --no-dev --no-install-project` installs locked dependencies. This `src/` example loads application code through `PYTHONPATH`; packages requiring installation or generated entry points must build/install their wheel in the builder.
- Numeric UID/GID 65532 avoids depending on a named account; copied files have matching ownership. Provide explicitly writable directories only when the application needs them.
- Runtime commands are exec-form and require no shell. Smoke-test imports, startup, health checks, and file permissions with the chosen image pair.

---

## 18. Library packaging

_Source: template-python-lib_

### PEP 561 type marker

```
src/mylib/py.typed
```

Empty file (or single comment). Tells type checkers this package ships inline type
annotations.

### **version** in **init**.py

```python
# src/mylib/__init__.py
__version__ = "0.1.1"

def greet(name: str = "World") -> str:
    return f"Hello, {name}!"

__all__ = ["greet"]
```

Semantic release updates both `pyproject.toml` and `__init__.py.__version__`.

### examples/ directory

```
examples/
  basic_usage.py
  README.md
```

### .editorconfig

```ini
root = true

[*]
indent_style = space
indent_size = 2
end_of_line = lf
charset = utf-8
trim_trailing_whitespace = true
insert_final_newline = true
```

---

## 19. Semantic release

_Source: all three_

### Base config (apps)

```yaml
# .releaserc.yml
branches:
  - main
  - "+([0-9])?(.{+([0-9]),x}).x"
  - master
  - next

plugins:
  - "@semantic-release/commit-analyzer"
  - "@semantic-release/release-notes-generator"
  - "@semantic-release/gitlab"
  - - "@semantic-release/exec"
    - prepareCmd: >-
        sed -i 's/^version = .*/version = "${nextRelease.version}"/' pyproject.toml
  - - "@semantic-release/git"
    - assets:
        - pyproject.toml
      message: "chore(release): ${nextRelease.version} [skip ci]\n\n${nextRelease.notes}"
```

### Library additions

Libraries add pre-release branches and a publish step:

```yaml
branches:
  # ... same as above, plus:
  - name: beta
    prerelease: true
  - name: alpha
    prerelease: true
  - name: feat/*
    prerelease: '${name.replace(/^feat\//g, "feat-")}'

plugins:
  # ... same, but exec includes __init__.py update and publishing:
  - - "@semantic-release/exec"
    - prepareCmd: >-
        sed -i 's/^version = .*/version = "${nextRelease.version}"/' pyproject.toml &&
        sed -i 's/^__version__ = .*/__version__ = "${nextRelease.version}"/'
        src/mylib/__init__.py
      publishCmd: "uv run python -m build && uv run twine upload --repository gitlab dist/*"
  - - "@semantic-release/git"
    - assets:
        - pyproject.toml
        - src/mylib/__init__.py
```

---

## 20. Renovate (dependency updates)

_Source: all three (identical)_

```jsonc
// renovate.json5
{
  "$schema": "https://docs.renovatebot.com/renovate-schema.json",
  "extends": ["local>innersource/renovate-config"],
  "packageRules": [
    {
      "matchManagers": ["pip_requirements", "pep621"],
      "rangeStrategy": "update-lockfile",
      "matchDatasources": ["pypi"],
      "minimumReleaseAge": "7 days",
    },
  ],
  "lockFileMaintenance": {
    "enabled": true,
    "schedule": ["before 9am on monday"],
    "automerge": true,
  },
}
```

Renovate delays updates; uv limits resolution by release age. Neither setting
covers every installation path or automatically refreshes locked versions.

---

## 21. DevContainer

_Source: template-python, template-fastapi_

Use a compatible Debian-based DHI **dev** variant and authenticate before the editor pulls it. The common-utils feature provisions `vscode`; do not assume the base image already has that user. Verify feature installation and editor startup against the selected tag. If features are incompatible, build a DHI-dev-based development image or document an exception under the [container image policy](../references/container-images.md).

```jsonc
// .devcontainer/devcontainer.json
{
  "name": "myproject",
  "image": "dhi.io/python:<PYTHON_DEV_TAG>@sha256:<PYTHON_DEV_DIGEST>",
  "remoteUser": "vscode",
  "features": {
    "ghcr.io/devcontainers/features/common-utils:2": { "username": "vscode" },
    "ghcr.io/devcontainers-contrib/features/podman-in-docker:<FEATURE_VERSION>": {},
    "ghcr.io/va-h/devcontainers-features/uv:<FEATURE_VERSION>": {},
  },
  "postCreateCommand": "uv sync",
  "customizations": {
    "vscode": {
      "extensions": ["ms-python.python", "ms-python.vscode-pylance", "astral-sh.ruff", "ms-python.mypy-type-checker"],
      "settings": {
        "python.defaultInterpreterPath": "${workspaceFolder}/.venv/bin/python",
        "python.testing.pytestEnabled": true,
        "[python]": {
          "editor.defaultFormatter": "astral-sh.ruff",
          "editor.formatOnSave": true,
          "editor.codeActionsOnSave": {
            "source.fixAll": "explicit",
            "source.organizeImports": "explicit",
          },
        },
        "ruff.lint.run": "onSave",
        "mypy-type-checker.args": ["--config-file=${workspaceFolder}/pyproject.toml"],
      },
    },
  },
}
```

### Git SSH signing setup

```bash
#!/usr/bin/env bash
# .devcontainer/scripts/setup-git-ssh-signing.sh
if ! git config --global gpg.format >/dev/null 2>&1; then
    git config --global gpg.format ssh
    git config --global gpg.ssh.defaultKeyCommand 'ssh-add -L'
fi
```

Auto-discovers keys from the forwarded SSH agent for commit signing.

---

## 22. Session-based authentication (OAuth2 + PKCE)

_Source: template-fastapi, hardened against `kitted-guardrail-checks` baseline-auth_

Canonical shape for login via an external OAuth2/OIDC provider (GitHub,
Google, an internal IdP) with server-side sessions — not a JWT the client
holds. Satisfies AUTH-001/002/004/005/006/007/009/010/011; re-derive nothing
from this list per project, pull this section in instead.

```python
# src/app/core/models.py
from datetime import datetime
from uuid import UUID, uuid4
from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

class Identity(Base):
    __tablename__ = "identities"
    __table_args__ = (UniqueConstraint("provider", "provider_id"),)
    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    provider: Mapped[str] = mapped_column(String(32))
    provider_id: Mapped[str] = mapped_column(String(128))

class Session(Base):
    __tablename__ = "sessions"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # sha256(token)
    identity_id: Mapped[UUID] = mapped_column(ForeignKey("identities.id", ondelete="CASCADE"))
    csrf: Mapped[str] = mapped_column(String(128))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

class OAuthAttempt(Base):  # one row per in-flight login; deleted on first use
    __tablename__ = "oauth_attempts"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # sha256(state)
    browser_hash: Mapped[str] = mapped_column(String(64))
    verifier: Mapped[str] = mapped_column(String(128))  # PKCE code_verifier
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

class OAuthCode(Base):  # unique constraint on id blocks authorization-code replay
    __tablename__ = "oauth_codes"
    id: Mapped[str] = mapped_column(String(64), primary_key=True)  # sha256(code)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
```

```python
# src/app/core/identity.py
import hashlib, secrets
from datetime import UTC, datetime, timedelta
from uuid import uuid4
from authlib.integrations.httpx_client import AsyncOAuth2Client
from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse, Response
from itsdangerous import BadSignature, URLSafeTimedSerializer
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert

router = APIRouter()

def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()

def signer(settings: Settings) -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(settings.secret_key, salt="app-browser-v1")

def set_cookie(response: Response, settings: Settings, name: str, value: str, seconds: int) -> None:
    response.set_cookie(name, signer(settings).dumps(value), max_age=seconds,
        secure=settings.environment == "production", httponly=True, samesite="lax", path="/")

def read_cookie(request: Request, name: str, seconds: int) -> str | None:
    try:
        value = signer(request.app.state.settings).loads(request.cookies.get(name, ""), max_age=seconds)
        return value if isinstance(value, str) else None
    except BadSignature:
        return None

async def current_session(request: Request) -> Session | None:
    settings: Settings = request.app.state.settings
    token = read_cookie(request, "app_session", settings.session_seconds)
    if token is None:
        return None
    async with request.app.state.database.sessions() as session:
        return await session.scalar(select(Session).where(
            Session.id == digest(token), Session.expires_at > datetime.now(UTC)))

def oauth_client(request: Request) -> AsyncOAuth2Client:
    settings: Settings = request.app.state.settings
    return AsyncOAuth2Client(settings.oauth_client_id, settings.oauth_client_secret,
        redirect_uri=settings.base_url + "/auth/callback", scope="read:user",
        code_challenge_method="S256", timeout=settings.oauth_timeout)

@router.post("/auth/login")
async def login_start(request: Request) -> Response:
    settings: Settings = request.app.state.settings
    browser, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
    async with oauth_client(request) as client:
        url, state = client.create_authorization_url(settings.oauth_authorize_url, code_verifier=verifier)
    async with request.app.state.database.sessions.begin() as session:
        session.add(OAuthAttempt(id=digest(state), browser_hash=digest(browser), verifier=verifier,
            expires_at=datetime.now(UTC) + timedelta(seconds=settings.oauth_seconds)))
    response = RedirectResponse(url, status_code=303)
    set_cookie(response, settings, "app_oauth", browser, settings.oauth_seconds)
    return response

@router.get("/auth/callback")
async def login_callback(request: Request) -> Response:
    settings: Settings = request.app.state.settings
    database = request.app.state.database
    state = request.query_params.get("state", "")
    browser = read_cookie(request, "app_oauth", settings.oauth_seconds)
    async with database.sessions.begin() as session:
        attempt = await session.scalar(
            delete(OAuthAttempt).where(OAuthAttempt.id == digest(state)).returning(OAuthAttempt))
    if (attempt is None or browser is None or attempt.browser_hash != digest(browser)
            or attempt.expires_at <= datetime.now(UTC) or request.query_params.get("error")
            or not request.query_params.get("code")):
        return RedirectResponse("/login?error=oauth_failed", status_code=303)
    async with database.sessions.begin() as session:
        accepted = await session.scalar(insert(OAuthCode).values(id=digest(request.query_params["code"]),
            expires_at=datetime.now(UTC) + timedelta(seconds=settings.oauth_seconds))
            .on_conflict_do_nothing().returning(OAuthCode.id))
    if accepted is None:
        return RedirectResponse("/login?error=invalid_oauth_state", status_code=303)
    try:
        async with oauth_client(request) as client:
            token = await client.fetch_token(settings.oauth_token_url, code=request.query_params["code"],
                code_verifier=attempt.verifier)
            client.token = token
            profile = (await client.get(settings.oauth_profile_url)).json()
        provider_id = str(profile["id"])
    except Exception:
        return RedirectResponse("/login?error=oauth_failed", status_code=303)
    session_token = secrets.token_urlsafe(48)
    previous = read_cookie(request, "app_session", settings.session_seconds)
    async with database.sessions.begin() as session:
        await session.execute(insert(Identity).values(id=uuid4(), provider="default", provider_id=provider_id)
            .on_conflict_do_nothing(index_elements=["provider", "provider_id"]))
        identity = await session.scalar(select(Identity).where(
            Identity.provider == "default", Identity.provider_id == provider_id))
        if previous:  # single active session per identity: a new login ends the old one
            await session.execute(delete(Session).where(Session.id == digest(previous)))
        session.add(Session(id=digest(session_token), identity_id=identity.id,
            csrf=secrets.token_urlsafe(32), expires_at=datetime.now(UTC) + timedelta(seconds=settings.session_seconds)))
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie("app_oauth")
    set_cookie(response, settings, "app_session", session_token, settings.session_seconds)
    return response

@router.post("/auth/logout")
async def logout(request: Request) -> Response:
    current: Session = request.state.session  # set by the access middleware below
    async with request.app.state.database.sessions.begin() as session:
        await session.execute(delete(Session).where(Session.id == current.id))
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie("app_session", path="/")
    return response
```

```python
# src/app/core/access.py — fail-closed middleware (AUTH-004/005/006/009)
PUBLIC = {("GET", "/login"), ("POST", "/auth/login"), ("GET", "/auth/callback")}

class AccessMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        public = (request.method, request.url.path) in PUBLIC
        session = None
        if not public:
            try:
                session = await current_session(request)
            except SQLAlchemyError:
                return error("auth_unavailable", "Sign in temporarily unavailable", 503)
            if session is None:
                return (error("authentication_required", "Sign in required", 401)
                    if request.url.path.startswith("/api/") else RedirectResponse("/login", status_code=302))
            request.state.session = session
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            token = request.headers.get("x-csrf-token") or (await request.form()).get("csrf")
            if not session or not token or not secrets.compare_digest(str(token), session.csrf):
                return error("csrf_failed", "Refresh the page and try again", 403)
        return await call_next(request)
```

Key decisions:

- Server-side session, random token hashed before storage (`digest()`) — a
  stolen database row cannot be replayed as a cookie, and vice versa.
- PKCE S256 + `state` bound to a separate signed browser cookie — a leaked
  `state` alone (e.g. via a referrer header) cannot complete someone else's
  login [AUTH-002].
- The authorization code and the state are each single-use: `OAuthAttempt`
  is deleted on first read, `OAuthCode` has a unique constraint with
  `on_conflict_do_nothing` — closes the code-replay window libraries don't
  close for you.
- Single active session per identity by default (a new login deletes the
  old session) — state this explicitly either way in the plan, don't let it
  fall out of whichever code happens to run first [AUTH-011].
- `/auth/logout` deletes the session row (not just the cookie) and is left
  out of `PUBLIC`, so the existing fail-closed middleware already guards it
  — no separate auth check needed on the route itself [AUTH-011].
- CSRF token lives on the session row, not just the cookie (double-submit
  via a hidden form field or header) — `SameSite=Lax` alone is not enough
  for state-changing POSTs [AUTH-006].
- Auth-dependency failure (DB down) returns 503, never silently allows the
  request through [AUTH-009].
- Use a real local/ephemeral OIDC provider for development and CI [AUTH-010];
  follow the SSO development and testing requirements above. Keep mocked principals
  and fault-injection transports in the test harness, outside production handlers.

---

## Quick-start recipes

Copy the full specification for every recipe. The lists below identify what to
implement initially; they do not limit what is transferred to the project.

### New async job/worker

Apply initially: 1-6, 7-11, 17, 19-21

### New FastAPI web API

Apply initially: 1-6, 7-9, 12-17, 19-21. Add 22 for session-based login. With
a database, add **data-modelling-spec.md**.

### New distributable library

Apply initially: 1-6, 18-19
