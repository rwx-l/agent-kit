# Next.js Frontend Spec

Consolidated reference for Next.js frontend patterns — UI, routing, styling,
middleware, testing, and project tooling. Each section is self-contained.
This project's backend lives outside Next.js; see **python-backend-spec.md**.

For responsive application UI, also read the [UI/UX spec](ui-ux-spec.md) and
only the sections relevant to the task. This stack spec covers framework and
tooling patterns; the UI/UX spec covers interaction, layout and accessibility
outcomes. Use the project's adopted design system and installed dependency
versions. Treat both documents' code examples as patterns to adapt rather than
reasons to replace existing components or upgrade the stack. Verify UI changes
with the [UI/UX validation checklist](ui-ux-spec.md#11-validation-checklist).

**Source:** template-nextjs.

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

### Node.js / TypeScript requirements

These rules cover Node.js scripts/server code and Next.js Route Handlers, Server
Actions, and components.

- Enable TypeScript `strict`, `noUncheckedIndexedAccess`, and
  `exactOptionalPropertyTypes`. Treat external values as `unknown` and validate
  with runtime schemas; type assertions and non-null assertions are not checks.
  Check finite/safe integers where required, using decimal or integer minor units
  for exact amounts. Define coercion explicitly; use `??` when falsy values are valid.
- Keep privileged modules server-only, with `import "server-only"` in Next.js
  modules that must not enter a client bundle. Never put secrets in `NEXT_PUBLIC_*`,
  client props, or rendered HTML. All protected Route Handlers and Server Actions
  must reach shared authentication and object-level authorization before data
  access/effects; public entry points must be explicit in the shared policy.
- Protected responses default to `Cache-Control: private, no-store`; configure
  framework data caches separately. If caching is needed, scope keys to tenant,
  identity, and permission state, authorize before cache access, and define expiry
  and invalidation. Test isolation through the actual framework/CDN caching path.
- Keep React escaping; sanitize data before `dangerouslySetInnerHTML`. Validate
  redirect/navigation URLs against intended origins and schemes. Use own-property
  lookups or `Map` for untrusted dictionary keys; reject prototype-pollution keys
  when constructing/merging objects. Do not use `eval` or `new Function` on input.
- Await or supervise every promise; `void` does not handle rejection. On parallel
  failure, cancel and drain siblings where needed: `Promise.all` does not do so.
  Use `AbortSignal` deadlines with APIs that honor them; `Promise.race` only stops
  waiting. Bound fan-out, move heavy CPU work to workers, and keep blocking I/O out
  of request handlers. Use `finally` for owned-resource cleanup.
- Use `node:crypto`/Web Crypto for security tokens. Prefer `execFile`/`spawn` with
  `shell: false`, validated arguments, output limits, and termination/cleanup on
  timeout. Retain runtime validation even when TypeScript compilation succeeds.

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

Run lint/format checks, strict TypeScript checks, and relevant unit/integration
tests locally and in CI; add browser checks for changed browser boundaries.
Run secret detection, dependency vulnerability scanning, and SAST in CI, following the project's security thresholds (agent-kit baseline: high/critical
dependency findings block; new SAST findings above the project threshold block).
Use maintained dependencies and frozen lockfile installs. Review scanner results
and narrow, expiring suppressions; missing/failed scans are not a pass. Static
checks complement the behavioral evidence above.

---

## 1. Project skeleton

### Directory layout (frontend view)

```
myproject/
  package.json
  pnpm-lock.yaml
  pnpm-workspace.yaml
  tsconfig.json
  next.config.js
  biome.jsonc
  tailwind.config.ts
  postcss.config.mjs
  vitest.config.ts
  vitest.setup.ts
  playwright.config.ts
  commitlint.config.js
  .env.example
  .nvmrc                      # e.g. "24"
  .editorconfig
  .releaserc.yml
  .gitignore
  .husky/
    install.mjs
    pre-commit
    commit-msg
  public/
    img/
  src/
    env.js                     # t3-env schema
    proxy.ts                   # Edge middleware entrypoint
    app/
      layout.tsx
      page.tsx
      global-error.tsx
      not-found.tsx
      robots.ts
      sitemap.ts
      error/page.tsx
    components/
      molecules/
      organisms/
    middlewares/
      chain.ts
      types.ts
      with-csp.ts
      with-logging.ts
    styles/
      globals.css
    utils/
      helpers.ts
      logger.ts
  tests/
    e2e/
```

### package.json — foundation

```json
{
  "name": "myproject",
  "version": "0.1.1",
  "private": true,
  "type": "module",
  "scripts": {
    "build": "next build --webpack",
    "dev": "next dev",
    "preview": "next build && cp -r public .next/standalone/ && cp -r .next/static .next/standalone/.next/ && node .next/standalone/server.js",
    "start": "cp -r public .next/standalone/ && cp -r .next/static .next/standalone/.next/ && node .next/standalone/server.js",
    "check": "tsc --noEmit",
    "lint": "biome check ./src",
    "lint:fix": "biome check --write ./src",
    "lint:fix-unsafe": "biome check --fix --unsafe ./src",
    "typecheck": "tsc --noEmit",
    "test": "vitest run",
    "test:watch": "vitest",
    "test:e2e": "playwright test",
    "prepare": "node .husky/install.mjs"
  },
  "packageManager": "pnpm@12.11.2",
  "lint-staged": {
    "*.{js,ts,cjs,mjs,d.cts,d.mts,jsx,tsx,json,jsonc}": ["biome check --write --no-errors-on-unmatched"]
  }
}
```

### Key dependencies (frontend)

**Runtime:**

```
next, react, react-dom
@t3-oss/env-nextjs, zod          # env validation
@radix-ui/themes, @radix-ui/react-tooltip  # UI primitives
tailwind-merge, class-variance-authority    # styling utilities
geist                             # font
pino, pino-pretty, next-logger    # structured logging
server-only                       # server boundary enforcement
```

**Dev:**

```
typescript, @types/node, @types/react, @types/react-dom
@biomejs/biome                    # lint + format
tailwindcss, @tailwindcss/postcss, postcss
vitest, @vitejs/plugin-react, @vitest/coverage-v8, jsdom
@testing-library/react, @testing-library/dom, @testing-library/jest-dom
@playwright/test
husky, lint-staged
@commitlint/cli, @commitlint/config-conventional
semantic-release, @semantic-release/exec, @semantic-release/git, @semantic-release/gitlab
```

### pnpm-workspace.yaml

```yaml
allowBuilds:
  esbuild: true
  sharp: true
enableGlobalVirtualStore: true
minimumReleaseAge: 4320
nodeLinker: hoisted
trustPolicy: no-downgrade
```

Key decisions:

- `minimumReleaseAge: 4320` (3 days) — prevents installing packages newer than 3
  days
- `trustPolicy: no-downgrade` — pnpm integrity enforcement
- `allowBuilds` — explicit allowlist for packages needing postinstall scripts

---

## 2. TypeScript configuration

```json
{
  "compilerOptions": {
    "esModuleInterop": true,
    "skipLibCheck": true,
    "target": "es2022",
    "allowJs": true,
    "resolveJsonModule": true,
    "moduleDetection": "force",
    "isolatedModules": true,
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "exactOptionalPropertyTypes": true,
    "checkJs": true,
    "lib": ["dom", "ES2022"],
    "noEmit": true,
    "module": "ESNext",
    "moduleResolution": "Bundler",
    "jsx": "react-jsx",
    "types": ["node", "vitest/globals"],
    "plugins": [{ "name": "next" }],
    "incremental": true,
    "paths": {
      "~/*": ["./src/*"]
    }
  },
  "include": [
    ".eslintrc.cjs",
    "next-env.d.ts",
    "**/*.ts",
    "**/*.tsx",
    "**/*.cjs",
    "**/*.js",
    ".next/types/**/*.ts",
    ".next/dev/types/**/*.ts"
  ],
  "exclude": ["node_modules", "coverage", "test-results", ".next"]
}
```

Key decisions:

- `strict: true` with `noUncheckedIndexedAccess` — strictest practical config
- Path alias `~/` maps to `./src/` — avoids `../../../` imports
- `vitest/globals` in types — enables global `describe`/`it` without imports
- `"module": "ESNext"` + `"moduleResolution": "Bundler"` — matches Next.js
  bundler

---

## 3. Biome (linting + formatting)

```jsonc
{
  "$schema": "https://biomejs.dev/schemas/2.5.15/schema.json",
  "vcs": {
    "enabled": true,
    "clientKind": "git",
    "useIgnoreFile": true,
    "defaultBranch": "main",
  },
  "files": {
    "ignoreUnknown": false,
    "includes": ["**", "!**/src/generated"],
  },
  "formatter": {
    "enabled": true,
    "useEditorconfig": true,
  },
  "linter": {
    "enabled": true,
    "rules": {
      "recommended": true,
      "style": {
        "useThrowNewError": "on",
        "useThrowOnlyError": "on",
      },
    },
  },
  "javascript": {
    "formatter": {
      "quoteStyle": "double",
    },
  },
  "assist": {
    "enabled": true,
    "actions": {
      "source": {
        "organizeImports": "on",
      },
    },
  },
  "overrides": [
    {
      "includes": [".vscode/**/*.json"],
      "json": {
        "formatter": { "trailingCommas": "none" },
        "parser": { "allowComments": true, "allowTrailingCommas": true },
      },
    },
    {
      "includes": ["src/types/**/*.ts"],
      "linter": {
        "rules": {
          "style": { "useImportType": "off" },
        },
      },
    },
  ],
}
```

Key decisions:

- Biome replaces ESLint + Prettier — single tool for lint + format
- Generated code (`src/generated`) excluded from linting
- Double quotes (project convention)
- Auto-organize imports via assist
- `.d.ts` files exempt from `useImportType` rule

---

## 4. Next.js configuration

```js
import "./src/env.js";

/** @type {import("next").NextConfig} */
const config = {
  output: "standalone",
  serverExternalPackages: ["next-logger", "pino", "pino-pretty"],
  typedRoutes: true,
};

export default config;
```

Key decisions:

- `output: "standalone"` — produces a self-contained `server.js` for the
  container image
- `serverExternalPackages` — prevents webpack from bundling pino (binary addons)
- `typedRoutes: true` — type-safe `<Link href>` and `redirect()`
- Env validation (`src/env.js`) imported at config load time — fails build on
  missing vars

---

## 5. Environment validation (t3-env)

```js
// src/env.js
import { createEnv } from "@t3-oss/env-nextjs";
import { z } from "zod";

export const env = createEnv({
  server: {
    SERVICE_NAME: z.string(),
    SERVICE_VERSION: z.string(),
    NODE_ENV: z.enum(["development", "test", "production"]).default("development"),
    SERVICE_ENV: z.enum(["local", "preview", "development", "staging", "production"]).default("local"),
  },
  client: {
    NEXT_PUBLIC_APP_URL: z.string().optional(),
  },
  runtimeEnv: {
    SERVICE_NAME: process.env.SERVICE_NAME,
    SERVICE_VERSION: process.env.SERVICE_VERSION,
    NODE_ENV: process.env.NODE_ENV,
    SERVICE_ENV: process.env.SERVICE_ENV,
    NEXT_PUBLIC_APP_URL: process.env.NEXT_PUBLIC_APP_URL,
  },
  skipValidation: !!process.env.SKIP_ENV_VALIDATION,
  emptyStringAsUndefined: true,
});
```

Key decisions:

- Zod schemas validate at build time and server startup — catches missing vars
  early
- `SKIP_ENV_VALIDATION` flag for container builds (secrets unavailable during
  `next build`)
- `emptyStringAsUndefined: true` — empty strings treated as missing
- Client vars require `NEXT_PUBLIC_` prefix (Next.js convention)
- Every env var must appear in both `server`/`client` AND `runtimeEnv` (Next.js
  edge runtime limitation — can't destructure `process.env`)

---

## 6. Tailwind CSS (v4)

### postcss.config.mjs

```js
const config = {
  plugins: ["@tailwindcss/postcss"],
};

export default config;
```

### tailwind.config.ts

```ts
import type { Config } from "tailwindcss";
import defaultTheme from "tailwindcss/defaultTheme";

export default {
  content: ["./src/**/*.tsx"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-geist-sans)", ...defaultTheme.fontFamily.sans],
      },
    },
  },
  plugins: [],
} satisfies Config;
```

### globals.css

```css
@import "tailwindcss";
```

Key decisions:

- Tailwind v4 with `@tailwindcss/postcss` plugin
- Content scoped to `src/**/*.tsx` only — no scanning of `node_modules` or
  config files
- Geist Sans as primary font via CSS custom property
- Minimal config — extend as needed per project

---

## 7. Structured logging (pino)

### Application logger

```ts
// src/utils/logger.ts
import pino from "pino";

const level = process.env.LOG_LEVEL || "info";
const prettyPrint = process.env.SERVICE_ENV === "local";

export const logger = pino({
  level,
  base: {
    "service.name": process.env.SERVICE_NAME || "unknown-service",
    "service.version": process.env.SERVICE_VERSION || "0.0.0",
    "service.namespace": process.env.SERVICE_NAMESPACE || "unknown-namespace",
    "deployment.environment.name": process.env.SERVICE_ENV || "development",
  },
  ...(prettyPrint && {
    transport: {
      target: "pino-pretty",
      options: { colorize: true },
    },
  }),
});
```

### Next.js internal logger (next-logger)

```js
// next-logger.config.cjs — must be CJS (next-logger loads with require())
const pino = require("pino");

const level = process.env.LOG_LEVEL || "info";
const prettyPrint = process.env.SERVICE_ENV === "local";

const logger = (defaultConfig) => {
  return pino({
    ...defaultConfig,
    level,
    base: {
      "service.name": process.env.SERVICE_NAME || "unknown-service",
      "service.version": process.env.SERVICE_VERSION || "0.0.0",
      "service.namespace": process.env.SERVICE_NAMESPACE || "unknown-namespace",
      "deployment.environment.name": process.env.SERVICE_ENV || "development",
    },
    ...(prettyPrint && {
      transport: {
        target: "pino-pretty",
        options: { colorize: true },
      },
    }),
  });
};

module.exports = { logger };
```

Key decisions:

- Two logger instances: one for app code (`logger.ts`), one for Next.js
  internals (`next-logger.config.cjs`) — both produce identical structured output
- `base` fields follow OTel semantic conventions for service identification
- Local dev: colorized pretty-print. Production: JSON to stdout.
- `next-logger` must be CJS and listed in `serverExternalPackages`

---

## 8. Edge middleware (chainable)

### Types

```ts
// src/middlewares/types.ts
import type { NextFetchEvent, NextRequest, NextResponse } from "next/server";

export type ChainableMiddleware = (request: NextRequest, event: NextFetchEvent) => Promise<NextResponse>;

export type MiddlewareFactory = (middleware: ChainableMiddleware) => ChainableMiddleware;
```

### Chain helper

```ts
// src/middlewares/chain.ts
import { NextResponse } from "next/server";
import type { ChainableMiddleware, MiddlewareFactory } from "./types";

export function chainMiddleware(functions: MiddlewareFactory[] = [], index = 0): ChainableMiddleware {
  const current = functions[index];
  if (current) {
    const next = chainMiddleware(functions, index + 1);
    return current(next);
  }
  return async (request) => NextResponse.next({ request });
}
```

### CSP middleware

```ts
// src/middlewares/with-csp.ts
import type { NextFetchEvent, NextRequest } from "next/server";
import { env } from "~/env";
import type { MiddlewareFactory } from "./types";

export const withCSP: MiddlewareFactory = (next) => {
  return async (request: NextRequest, event: NextFetchEvent) => {
    if (env.NODE_ENV === "development") return next(request, event);
    if (request.nextUrl.pathname.startsWith("/api/auth/")) return next(request, event);

    const nonce = Buffer.from(crypto.randomUUID()).toString("base64");
    const cspHeader = `
      default-src 'self';
      script-src 'self' 'nonce-${nonce}' 'strict-dynamic';
      style-src 'self' 'nonce-${nonce}';
      img-src 'self' blob: data:;
      font-src 'self';
      object-src 'none';
      base-uri 'self';
      form-action 'self';
      frame-ancestors 'none';
      upgrade-insecure-requests;
    `
      .replace(/\s{2,}/g, " ")
      .trim();

    request.headers.set("Content-Security-Policy", cspHeader);
    request.headers.set("x-nonce", nonce);

    const response = await next(request, event);
    response.headers.set("Content-Security-Policy", cspHeader);
    return response;
  };
};
```

### Logging middleware

```ts
// src/middlewares/with-logging.ts
import type { NextFetchEvent, NextRequest } from "next/server";
import { logger } from "~/utils/logger";
import type { MiddlewareFactory } from "./types";

export const withLogging: MiddlewareFactory = (next) => {
  return async (request: NextRequest, event: NextFetchEvent) => {
    const startTime = performance.now();
    const { method, url } = request;
    const parsedUrl = new URL(url);

    logger.info({ method, path: parsedUrl.pathname }, "incoming request");

    try {
      const response = await next(request, event);
      const duration = performance.now() - startTime;
      logger.info(
        { method, path: parsedUrl.pathname, status: response.status, duration: `${duration.toFixed(2)}ms` },
        "request completed",
      );
      return response;
    } catch (error) {
      const duration = performance.now() - startTime;
      logger.error(
        { err: error, method, path: parsedUrl.pathname, duration: `${duration.toFixed(2)}ms` },
        "request errored",
      );
      throw error;
    }
  };
};
```

### Middleware entrypoint

```ts
// src/proxy.ts
import { chainMiddleware } from "./middlewares/chain";
import { withCSP } from "./middlewares/with-csp";
import { withLogging } from "./middlewares/with-logging";

export const proxy = chainMiddleware([withCSP, withLogging]);

export const config = {
  matcher: [
    {
      source: "/((?!_next/static|_next/image|favicon.ico).*)",
    },
  ],
};
```

Key decisions:

- Chainable middleware pattern — each layer receives and returns `NextResponse`,
  enabling cookie/header composition
- Layers must construct `NextResponse` by passing the (mutated) request object
  so headers/cookies propagate to Next.js handlers
- CSP disabled in development (blocks HMR scripts)
- CSP skipped for `/api/auth/` routes (auth built-in pages lack CSP handling)
- Per-request nonce for `script-src` and `style-src`
- Matcher excludes static assets and image optimization

---

## 9. App Router patterns

### Root layout

```tsx
// src/app/layout.tsx
import "~/styles/globals.css";
import "@radix-ui/themes/styles.css";

import { Theme } from "@radix-ui/themes";
import { GeistSans } from "geist/font/sans";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "My App",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" className={`${GeistSans.variable}`}>
      <body>
        <Theme>{children}</Theme>
      </body>
    </html>
  );
}
```

### Route groups

```
(auth)/          # Public auth pages (login, register)
  login/page.tsx
(protected)/     # Pages requiring authentication
  layout.tsx     # WARNING: do NOT rely on layout for auth checks
  dashboard/page.tsx
```

### Protected layout warning

```tsx
// src/app/(protected)/layout.tsx
export default async function ProtectedLayout({ children }: { children: ReactNode }) {
  // WARNING: do not rely on layouts to perform authentication checks!
  // Page RSC payloads can be requested and rendered directly without
  // running code in this layout.
  return <>{children}</>;
}
```

### SEO (robots.ts, sitemap.ts)

```ts
// src/app/robots.ts
import type { MetadataRoute } from "next";
import { getBaseUrl } from "~/utils/helpers";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      {
        userAgent: "*",
        allow: ["/", "/about", "/blog", "/products"],
        disallow: ["/api/", "/auth/", "/admin/", "/private/", "/dashboard/", "/*.json$", "/*.js$"],
      },
    ],
    sitemap: `${getBaseUrl()}/sitemap.xml`,
  };
}
```

```ts
// src/app/sitemap.ts
import type { MetadataRoute } from "next";
import { getBaseUrl } from "~/utils/helpers";

export default function sitemap(): MetadataRoute.Sitemap {
  return [
    {
      url: `${getBaseUrl()}/`,
      lastModified: new Date(),
      changeFrequency: "daily",
      priority: 0.7,
    },
  ];
}
```

### Error handling

**global-error.tsx** — root error boundary (client component):

```tsx
"use client";

import NextError from "next/error";
import { useEffect } from "react";

export default function GlobalError({ error }: { error: Error & { digest?: string } }) {
  useEffect(() => {
    console.error("Global error", { digest: error.digest });
  }, [error]);

  return (
    <html lang="en">
      <body>
        <NextError statusCode={0} />
      </body>
    </html>
  );
}
```

**not-found.tsx** — custom 404 page:

```tsx
import { Button, Container, Flex, Heading, Text } from "@radix-ui/themes";
import Link from "next/link";

export default function NotFound() {
  return (
    <Container>
      <Flex direction="column" gap="4" align="center" justify="center" className="min-h-[60vh]">
        <Heading size="8">404</Heading>
        <Heading size="6">Page Not Found</Heading>
        <Text size="4" color="gray">
          The page you're looking for doesn't exist.
        </Text>
        <Button asChild>
          <Link href="/">Return Home</Link>
        </Button>
      </Flex>
    </Container>
  );
}
```

**error/page.tsx** — auth error page with typed error codes:

```tsx
"use client";

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";

enum ErrorTypes {
  Configuration = "Configuration",
  AccessDenied = "AccessDenied",
  Default = "Default",
}

const errorMap = {
  [ErrorTypes.Configuration]: (
    <p>
      Authentication problem. Contact us. Code: <code>Configuration</code>
    </p>
  ),
  [ErrorTypes.AccessDenied]: (
    <p>
      Access denied. Sign in or contact us. Code: <code>AccessDenied</code>
    </p>
  ),
  [ErrorTypes.Default]: (
    <p>
      Something went wrong. Contact us. Code: <code>Default</code>
    </p>
  ),
};

function AuthErrorContainer() {
  const search = useSearchParams();
  const value = search.get("error");
  const error = value === ErrorTypes.Configuration || value === ErrorTypes.AccessDenied
    ? value
    : ErrorTypes.Default;
  return (
    <Suspense>
      <div>{errorMap[error]}</div>
    </Suspense>
  );
}

export default function AuthErrorPage() {
  return (
    <Suspense>
      <AuthErrorContainer />
    </Suspense>
  );
}
```

### Base URL helper

```ts
// src/utils/helpers.ts
import { env } from "~/env";

export const getBaseUrl = () => {
  if (typeof window !== "undefined") return window.location.origin;
  if (env.NEXT_PUBLIC_APP_URL) return `${env.NEXT_PUBLIC_APP_URL}`;
  return `http://localhost:${process.env.PORT ?? 3000}`;
};
```

Key decisions:

- Auth checks on EVERY page, not in layouts (Next.js layouts don't re-render on
  navigation, and RSC payloads can bypass them)
- Route groups `(auth)` and `(protected)` for URL-free organization
- Radix UI Theme wraps all content in root layout
- `global-error.tsx` logs only the error digest in the browser. Browser logs need
  an explicit, sanitized client telemetry integration; server pino does not
  automatically capture them.

---

## 10. Component architecture

### Component hierarchy

```
components/
  molecules/    # Small composable UI pieces (buttons, cards, headers)
  organisms/    # Composed components with business logic
```

### Server component (async, data-fetching)

```tsx
// src/components/molecules/Header.tsx
const Header = async () => {
  // Server components can fetch data directly — no useEffect needed
  return (
    <header className="flex justify-between items-center p-4 bg-gray-100">
      <Link href="/" className="text-xl font-bold">
        My Application
      </Link>
      <nav>
        <Button variant="ghost" asChild>
          <Link href="/dashboard">Dashboard</Link>
        </Button>
      </nav>
    </header>
  );
};
```

### Client component (interactive)

```tsx
"use client";

import { Button } from "@radix-ui/themes";
import type { FC } from "react";

interface Props {
  onClick: () => void;
  children?: React.ReactNode;
}

const ActionButton: FC<Props> = ({ onClick, children }) => {
  return <Button onClick={onClick}>{children}</Button>;
};
```

Key decisions:

- Atomic design: molecules (UI primitives) -> organisms (composed with logic)
- Server components by default — `"use client"` only for interactive components
- `server-only` package available to enforce server-only imports at build time
- Radix UI for accessible primitives, Tailwind for custom styling

---

## 11. Testing

### Unit tests (Vitest + React Testing Library)

```ts
// vitest.config.ts
import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: { "~": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./vitest.setup.ts"],
    include: ["{src,prisma}/**/*.{test,spec}.{ts,tsx}"],
    coverage: {
      provider: "v8",
      reportsDirectory: "coverage",
      exclude: ["node_modules/", ".next/", "tests/"],
    },
    exclude: ["node_modules", ".next", "tests/e2e", ".claude"],
  },
});
```

```ts
// vitest.setup.ts
import "@testing-library/jest-dom/vitest";
```

### Example unit test

```tsx
import { render, screen } from "@testing-library/react";
import HomePage from "./page";

describe("HomePage", () => {
  it("renders a heading", () => {
    render(<HomePage />);
    expect(screen.getByRole("heading", { level: 1, name: "My App" })).toBeDefined();
  });
});
```

### E2E tests (Playwright)

```ts
// playwright.config.ts
import { defineConfig, devices } from "@playwright/test";

const PORT = process.env.PORT || 3000;
const baseURL = `http://localhost:${PORT}`;

export default defineConfig({
  testDir: "./tests",
  testMatch: "*.@(spec|e2e).?(c|m)[jt]s?(x)",
  timeout: 30 * 1000,
  forbidOnly: !!process.env.CI,
  reporter: "list",
  expect: { timeout: 10 * 1000 },
  webServer: {
    command: process.env.CI ? "pnpm run start" : "pnpm run dev",
    env: { HOSTNAME: "0.0.0.0" },
    stdout: "pipe",
    url: baseURL,
    timeout: 2 * 60 * 1000,
    reuseExistingServer: !process.env.CI,
  },
  use: {
    baseURL,
    trace: process.env.CI ? "retain-on-failure" : undefined,
    video: process.env.CI ? "retain-on-failure" : undefined,
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } },
    ...(process.env.CI ? [{ name: "firefox", use: { ...devices["Desktop Firefox"] } }] : []),
  ],
});
```

### Example E2E test

```ts
import { expect, test } from "@playwright/test";

test("home page has title", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/My App/);
});
```

Key decisions:

- Vitest for unit tests — faster than Jest, native ESM, Vite-based
- jsdom environment for component rendering
- `@testing-library/jest-dom/vitest` provides `.toBeInTheDocument()` etc.
- Test files colocated with source (`src/**/*.test.tsx`)
- Playwright for E2E — tests in `tests/e2e/`
- CI runs both Chromium and Firefox; local runs Chromium only
- CI uses `pnpm run start` (production build); local uses `pnpm run dev`
- Trace + video retained on failure in CI for debugging

---

## 12. Git hooks (Husky + lint-staged + commitlint)

### Husky install (skip in CI/production)

```js
// .husky/install.mjs
if (process.env.NODE_ENV === "production" || process.env.CI === "true") {
  process.exit(0);
}
const husky = (await import("husky")).default;
console.log(husky());
```

### Pre-commit hook

```bash
# .husky/pre-commit
lint-staged && pnpm run typecheck
```

**When using Prisma**, prepend schema-change detection:

```bash
if git diff --cached --name-only | grep -q "prisma/schema.prisma"; then
  pnpm db:generate
  git add src/generated/prisma
fi

lint-staged && pnpm run typecheck
```

### Commit message hook

```bash
# .husky/commit-msg
pnpm exec commitlint --edit $1
```

### Commitlint config

```js
// commitlint.config.js
export default { extends: ["@commitlint/config-conventional"] };
```

Key decisions:

- Pre-commit: runs lint-staged + typecheck
- Commit-msg: enforces conventional commits (feat:, fix:, chore:, etc.)
- Husky skipped in CI and production (installed via `prepare` script)
- lint-staged runs Biome on staged files only — fast feedback loop

---

## 13. Semantic release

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
        sed -i 's/^\(\s*version:\s*\).*/\1${nextRelease.version}/'
        .template.yml &&
        sed -i 's/^\(\s*commit:\s*\).*/\1${nextRelease.gitHead}/'
        .template.yml
  - - "@semantic-release/git"
    - assets:
        - package.json
        - .template.yml
      message: "chore(release): ${nextRelease.version} [skip ci]\n\n${nextRelease.notes}"
```

---

## 14. Renovate (dependency updates)

```json
{
  "$schema": "https://docs.renovatebot.com/renovate-schema.json",
  "extends": [
    "local>innersource/projects/incubating/renovate-config",
    "local>innersource/projects/incubating/renovate-config:workaroundInnersourceNpm",
    "local>innersource/projects/incubating/renovate-config:groupAllStableNonMajor",
    ":automergeStableNonMajor",
    "local>innersource/projects/incubating/renovate-config:groupInnersourceNpm"
  ],
  "minimumReleaseAge": "3 days",
  "lockFileMaintenance": {
    "enabled": true,
    "automerge": true
  }
}
```

`minimumReleaseAge: "3 days"` mirrors `minimumReleaseAge: 4320` (minutes) in
`pnpm-workspace.yaml`.

---

## 15. DevContainer + editor config

### DevContainer

Default to a compatible Debian-based DHI Node **dev** variant, with a verified tag and digest for the project's Node version. Authenticate to `dhi.io` before the editor pulls it. Follow the [container image policy](../references/container-images.md); verify feature installation and editor startup. The common-utils feature creates `vscode`. Use a minimal matching DHI runtime for production builds, not this development image.

```jsonc
{
  "image": "dhi.io/node:<NODE_DEV_TAG>@sha256:<NODE_DEV_DIGEST>",
  "remoteUser": "vscode",
  "features": {
    "ghcr.io/devcontainers/features/common-utils:2": { "username": "vscode" },
    "ghcr.io/bdsoha/devcontainers/custom-root-ca:1": {
      "name": "Cloudflare_CA",
      "source": "https://...",
    },
    "ghcr.io/devcontainers-contrib/features/podman-in-docker:2": {},
    "gitlab.com/.../git-ssh-signing:1": {},
  },
  "forwardPorts": [3000],
  "customizations": {
    "vscode": {
      "extensions": [
        "biomejs.biome",
        "yoavbls.pretty-ts-errors",
        "bradlc.vscode-tailwindcss",
        "prisma.prisma",
        "vitest.explorer",
        "ms-playwright.playwright",
        "ms-azuretools.vscode-containers",
        "yzhang.markdown-all-in-one",
        "anthropic.claude-code",
      ],
    },
  },
}
```

### VS Code settings

```json
{
  "editor.defaultFormatter": "biomejs.biome",
  "editor.codeActionsOnSave": {
    "quickfix.biome": "explicit",
    "source.organizeImports.biome": "explicit"
  },
  "editor.formatOnSave": true,
  "editor.formatOnPaste": true,
  "biome.lspBin": "./node_modules/@biomejs/biome/bin/biome"
}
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
