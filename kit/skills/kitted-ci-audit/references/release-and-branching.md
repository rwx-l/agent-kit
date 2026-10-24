# Release and Branching Practices

**Image default:** Set `DHI_NODE_DEV_IMAGE` to a verified, digest-pinned `dhi.io/node:<compatible-dev-tag>@sha256:<digest>` (or your DHI mirror), matched to the project's language version. Follow the [container image policy](../../kitted-project-resources/references/container-images.md). These shell-based jobs require dev/SDK variants and runner-level pull authentication; a `before_script` login cannot authenticate the job image's initial pull. Provision the tools used below in a DHI-dev-based CI image when the selected variant does not include them.


Semantic release configuration and trunk-based development patterns.

---

## Trunk-Based Development

All templates follow trunk-based development:

- `main` is the single integration branch and release branch
- Feature branches are short-lived (merge within days, not weeks)
- No long-lived release branches, develop branches, or gitflow
- PR/MR pipelines run quality gates before merge
- Production deploys trigger from semver tags on `main`

### Pipeline Rules Pattern

Avoid duplicate pipelines when both a branch push and PR/MR event fire.

**GitLab CI:**
```yaml
rules:
  - if: $CI_PIPELINE_SOURCE == "merge_request_event"
  - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
    when: never
  - if: $CI_COMMIT_BRANCH
```

**GitHub Actions:** use `on: pull_request` with `branches` filter; separate workflows for push to `main`.

### Production Deploy Trigger

Tag-based production deploys:

```yaml
deploy:prd:
  stage: deploy
  rules:
    - if: $CI_COMMIT_TAG =~ /^v\d+\.\d+\.\d+$/
```

---

## Semantic Release

Use semantic-release for automated versioning and changelog.

### Configuration (.releaserc.yml)

```yaml
branches:
  - main
  - master
  - next
  - "+([0-9])?(.{+([0-9]),x}).x"

plugins:
  - "@semantic-release/commit-analyzer"
  - "@semantic-release/release-notes-generator"
  - "@semantic-release/github"  # or "@semantic-release/gitlab" for GitLab
```

### CI Job

Requires a token CI variable: `GITHUB_TOKEN` (GitHub, automatic in Actions) or `GITLAB_TOKEN`/`GL_TOKEN` (GitLab, set in CI/CD settings with `api` scope). Semantic-release uses it to create releases.

```yaml
release:
  stage: release
  image: $DHI_NODE_DEV_IMAGE
  before_script:
    - corepack enable
    - pnpm install --frozen-lockfile
  script:
    - npx semantic-release
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
```

### Conventional Commits

Semantic-release requires conventional commit messages:

| Prefix | Version bump | Example |
|---|---|---|
| `fix:` | Patch (0.0.X) | `fix: resolve null pointer in auth` |
| `feat:` | Minor (0.X.0) | `feat: add user login` |
| `feat!:` or `BREAKING CHANGE:` | Major (X.0.0) | `feat!: remove v1 API` |
| `chore:`, `docs:`, `style:`, `refactor:`, `perf:`, `test:`, `build:`, `ci:` | No release | `chore: update dependencies` |

---

## Library Publishing

Libraries publish to package registries instead of deploying containers.

### Node Library (npm)

```yaml
release:
  stage: release
  image: $DHI_NODE_DEV_IMAGE
  before_script:
    - corepack enable
    - pnpm install --frozen-lockfile
  script:
    - npx semantic-release
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
```

Semantic-release handles npm publish via `@semantic-release/npm`.

### Python Library (PyPI)

```yaml
release:
  stage: release
  image: $DHI_NODE_DEV_IMAGE
  before_script:
    - corepack enable
    - pnpm install --frozen-lockfile
  script:
    - npx semantic-release
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
```

Uses `@semantic-release/exec` to run `uv build` and `uv publish` to the package registry. The Node image is needed because semantic-release runs via npx.

---

## Docker Build and Push

Containerized apps need Docker build and push jobs. Scope the build (and any
integration/e2e job that runs against it) to the default branch or a release
tag — not to PR/MR pipelines. The fast gate (typecheck/lint/test) is what runs
on every PR; building and pushing an image for a branch that may not merge
wastes registry space and CI minutes, and an integration suite with real
services is too slow to be a required PR check.

```yaml
build:
  stage: build
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
    - if: $CI_COMMIT_TAG =~ /^v\d+\.\d+\.\d+$/
```

**GitLab CI:** Use DinD + BuildKit to produce a tar artifact. Crane or Kaniko pushes to the registry. The tar archive can also be used for container scanning (`CS_IMAGE: "archive://output.tar"`).

**GitHub Actions:** Use `docker/build-push-action` with `docker/login-action` for registry auth, gated by `on: push: branches: [main]` and `on: push: tags: ['v*']` — not `on: pull_request`.
