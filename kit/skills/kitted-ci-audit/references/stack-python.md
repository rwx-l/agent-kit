# Python CI Quality Gates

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
  image: ${CI_DEPENDENCY_PROXY_DIRECT_GROUP_IMAGE_PREFIX}/python:3.14-slim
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

Separate from the `test` job above: brings up real services (Compose, migrated DB)
and runs tests against them instead of mocks/fixtures. Slow, so it does not run
on every MR — only on push to `main` (or a release tag), after the fast gate has
already passed.

```yaml
integration:
  stage: integration
  image: ${CI_DEPENDENCY_PROXY_DIRECT_GROUP_IMAGE_PREFIX}/python:3.14-slim
  services:
    - docker:dind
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
