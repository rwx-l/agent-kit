# Node/TypeScript CI Quality Gates

**Image default:** Set `DHI_NODE_DEV_IMAGE` to a verified, digest-pinned `dhi.io/node:<compatible-dev-tag>@sha256:<digest>` (or your DHI mirror), matched to the project's language version. Follow the [container image policy](../../kitted-project-resources/references/container-images.md). These shell-based jobs require dev/SDK variants and runner-level pull authentication; a `before_script` login cannot authenticate the job image's initial pull. Provision the tools used below in a DHI-dev-based CI image when the selected variant does not include them.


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
  image: $DHI_NODE_DEV_IMAGE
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

Set `DIND_IMAGE` to a verified, digest-pinned DHI DinD variant if available, or document the maintained vendor image as a tooling exception. Provision Docker CLI and Compose in the job image and configure the runner's DinD/TLS settings. For Playwright, choose a compatible Debian-based dev image and verify browser/system-library support.

Separate from the `test` job above: brings up real services (Compose, migrated DB)
and runs Playwright against them. Slow, so it does not run on every MR — only on
push to `main` (or a release tag), after the fast gate has already passed.

```yaml
integration:
  stage: integration
  image: $DHI_NODE_DEV_IMAGE
  services:
    - name: $DIND_IMAGE
      alias: docker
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
