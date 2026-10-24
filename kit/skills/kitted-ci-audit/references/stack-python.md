# Python CI Quality Gates

**Image default:** Set `DHI_PYTHON_DEV_IMAGE` to a verified, digest-pinned `dhi.io/python:<compatible-dev-tag>@sha256:<digest>` (or your DHI mirror), matched to the project's language version. Follow the [container image policy](../../kitted-project-resources/references/container-images.md). These shell-based jobs require dev/SDK variants and runner-level pull authentication; a `before_script` login cannot authenticate the job image's initial pull. Provision the tools used below in a DHI-dev-based CI image when the selected variant does not include them.


Applies to: FastAPI, Python lib

**Package manager:** uv

---

## Quality Gate Commands

| Gate       | Command                        | Notes                               |
| ---------- | ------------------------------ | ----------------------------------- |
| Typecheck  | `uv run mypy src/app`          | MyPy strict mode                    |
| Lint       | `uv run ruff check .`          | Ruff linter                         |
| Format     | `uv run ruff format --check .` | Ruff formatter in check mode        |
| Test       | `uv run pytest`                | Pytest with coverage                |
| Spec drift | `make spec-diff`               | OpenAPI spec vs code (FastAPI only) |
| Coverage   | Cobertura XML                  | Via pytest-cov                      |

---

## CI Job Pattern

```yaml
test:
  stage: test
  image: $DHI_PYTHON_DEV_IMAGE
  needs: []
  before_script:
    - pip install uv
    - uv sync --frozen
  script:
    - uv run ruff check .
    - uv run ruff format --check .
    - uv run mypy src/app
    - uv run pytest --cov --cov-report=xml:coverage.xml --cov-report=term
  coverage: '/(?i)total.*? (100(?:\.0+)?\%|[1-9]?\d(?:\.\d+)?\%)$/'
  artifacts:
    when: always
    reports:
      coverage_report:
        coverage_format: cobertura
        path: coverage.xml
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
      when: never
    - if: $CI_COMMIT_BRANCH
```

---

## Integration Job Pattern

Set `DIND_IMAGE` to a verified, digest-pinned DHI DinD variant if available, or document the maintained vendor image as a tooling exception. Provision Docker CLI and Compose in the job image and configure the runner's DinD/TLS settings. For Playwright, choose a compatible Debian-based dev image and verify browser/system-library support.

Separate from the `test` job above: brings up real services (Compose, migrated DB)
and runs tests against them instead of mocks/fixtures. Slow, so it does not run
on every MR — only on push to `main` (or a release tag), after the fast gate has
already passed.

```yaml
integration:
  stage: integration
  image: $DHI_PYTHON_DEV_IMAGE
  services:
    - name: $DIND_IMAGE
      alias: docker
  before_script:
    - pip install uv
    - uv sync --frozen
    - docker compose -f docker-compose.yml up -d --wait
  script:
    - uv run pytest -m integration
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

## Library Publishing (Python lib)

Libraries skip container scanning and Docker build. Semantic-release uses `@semantic-release/exec` to run `uv build` and `uv publish` to the package registry.
