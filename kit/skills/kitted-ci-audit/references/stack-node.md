# Node/TypeScript CI Quality Gates

Applies to: NestJS, Next.js, TanStack Start, Node lib, Starlight

**Package manager:** pnpm

---

## Quality Gate Commands

| Gate | Command | Notes |
|---|---|---|
| Typecheck | `pnpm tsc` | TypeScript compiler in check mode |
| Lint | `pnpm lint` | ESLint via project script |
| Format | Combined with lint | Prettier integrated into ESLint config |
| Test | `pnpm test` | Vitest or Jest depending on template |
| Coverage | JUnit XML + Cobertura | Configured as test artifacts |

For Starlight (docs sites): lint and build only, no typecheck or test jobs.

---

## CI Job Pattern

```yaml
test:
  stage: test
  image: ${CI_DEPENDENCY_PROXY_DIRECT_GROUP_IMAGE_PREFIX}/node:22-alpine
  needs: []
  before_script:
    - corepack enable
    - pnpm install --frozen-lockfile
  script:
    - pnpm tsc
    - pnpm lint
    - pnpm test
  coverage: '/All files[^|]*\|[^|]*\s+([\d\.]+)/'
  artifacts:
    when: always
    reports:
      junit: junit.xml
      coverage_report:
        coverage_format: cobertura
        path: coverage/cobertura-coverage.xml
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
      when: never
    - if: $CI_COMMIT_BRANCH
```

---

## Integration/e2e Job Pattern

Separate from the `test` job above: brings up real services (Compose, migrated DB)
and runs Playwright against them. Slow, so it does not run on every MR — only on
push to `main` (or a release tag), after the fast gate has already passed.

```yaml
integration:
  stage: integration
  image: ${CI_DEPENDENCY_PROXY_DIRECT_GROUP_IMAGE_PREFIX}/node:22-alpine
  services:
    - docker:dind
  before_script:
    - corepack enable
    - pnpm install --frozen-lockfile
    - docker compose -f docker-compose.yml up -d --wait
  script:
    - pnpm exec playwright install --with-deps chromium firefox
    - pnpm exec playwright test
  after_script:
    - docker compose -f docker-compose.yml down
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
    - if: $CI_COMMIT_TAG =~ /^v\d+\.\d+\.\d+$/
```

Do not add `if: $CI_PIPELINE_SOURCE == "merge_request_event"` here — that's what
keeps it off the PR critical path. If a change needs integration coverage before
merge, run it manually (`when: manual` on an MR rule) rather than making it a
required gate for every push.

---

## Library Publishing (Node lib)

Libraries skip container scanning and Docker build. Semantic-release publishes via `@semantic-release/npm`.
