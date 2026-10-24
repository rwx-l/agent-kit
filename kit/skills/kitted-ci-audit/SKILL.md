---
name: kitted-ci-audit
version: "0.1.2"
description: "Use when auditing a CI pipeline (GitHub Actions or GitLab CI) for quality gates, adding security scanning stages, improving CI configuration, or asking 'what CI checks are missing', 'is the pipeline complete', 'add SAST to the pipeline', or 'set up container scanning'. Covers typechecks, linting, formatting, tests, SAST, DAST, container scanning, secret detection, dependency scanning, IaC scanning, release practices, and trunk-based development."
source:
  type: gt
---

# CI Audit

Audit and improve CI pipelines against quality gate best practices. Works with both GitHub Actions and GitLab CI.

**Platform detection:** Read [platform detection](../kitted-project-resources/references/platform.md) to detect GitHub or GitLab. Adapt CI config paths, scanning templates, and pipeline terminology to the platform.

| Aspect        | GitHub Actions            | GitLab CI                                      |
| ------------- | ------------------------- | ---------------------------------------------- |
| Config        | `.github/workflows/*.yml` | `.gitlab-ci.yml`                               |
| CI unit       | workflow → jobs           | pipeline → stages → jobs                       |
| PR/MR trigger | `on: pull_request`        | `$CI_PIPELINE_SOURCE == "merge_request_event"` |

**Container images:** Default to [Docker Hardened Images](../kitted-project-resources/references/container-images.md) for job images, build stages, and services. Use dev variants for shell-based jobs, resolve image variables to verified digest-pinned references, and configure pull credentials before the runner starts the job. Record compatibility exceptions for specialized tooling.

## References

- `references/stack-node.md` — Node/TypeScript quality gate commands and CI job patterns (NestJS, Next.js, TanStack, Node lib)
- `references/stack-python.md` — Python quality gate commands and CI job patterns (FastAPI, Python lib)
- `references/stack-go.md` — Go quality gate commands and CI job patterns (includes govulncheck)
- `references/release-and-branching.md` — semantic release configuration and trunk-based development patterns

## When to Use

- Auditing a project's CI pipeline for completeness
- Adding security scanning stages (SAST, DAST, container scanning, secret detection, dependency scanning, IaC scanning)
- Setting up quality gates (typecheck, lint, format, test) in CI
- Checking if a pipeline follows best practices
- Configuring semantic release or trunk-based development
- Preparing a project for compliance review

## Prerequisites

1. A CI config file (`.github/workflows/*.yml` or `.gitlab-ci.yml`) in the project, or the intent to create one
2. Access to the platform for pulling scanning templates or marketplace actions

---

## 1. Gather Context

1. Read the project's CI config. If none exists, skip to section 7 (Remediate) and recommend a complete pipeline for the detected stack.

2. Identify the project stack. Check in this order (first match wins):
   - `package.json` with `@astrojs/starlight` dependency → Docs/Starlight stack (lint and build only, no typecheck or tests)
   - `package.json` with TypeScript → Node/TypeScript stack
   - `pyproject.toml` or `setup.py` → Python stack
   - `go.mod` → Go stack
   - `*.tf` files → IaC/Terraform stack (skip application-level quality gates, focus on IaC scanning)
   - `Dockerfile` → containerized app (vs library)

3. List all jobs/stages in the current pipeline. For GitLab, also list `include:` directives.

---

## 2. Audit Quality Gates

4. Check each generic quality gate against the current pipeline:

| Gate               | What to check                        | Pass criteria                          |
| ------------------ | ------------------------------------ | -------------------------------------- |
| Typecheck          | Job runs a static type checker       | Job exists and runs on PR/MR pipelines |
| Lint               | Job runs a linter                    | Job exists and runs on PR/MR pipelines |
| Format             | Job runs a formatter in check mode   | Job exists or combined with lint       |
| Unit tests         | Job runs the test suite              | Job exists with coverage reporting     |
| Coverage reporting | Test job produces coverage artifacts | Coverage report declared               |
| Build              | Job compiles/typechecks the app      | Job exists and runs on PR/MR pipelines |
| Container build    | Job builds the deployable image      | Job exists; see trigger rule below     |
| Integration/e2e     | Job runs against real services (Compose, migrated DB) | Job exists; see trigger rule below |

**Container build and integration/e2e are not PR/MR gates.** They're slow (image
build, `docker compose up`, migrations) and exist to catch what unit tests can't —
wrong wiring, bad migrations, broken image. Running them on every PR means every
push pays that cost even for a one-line change that the fast gate already covers.
Trigger them on push to the default branch (post-merge) or on a release tag, so
the PR loop stays lint + typecheck + unit tests only. If `main` must stay green,
treat a post-merge integration failure as a stop-the-line revert/fix, same as a
broken build. FAIL this gate if container build or integration/e2e jobs run with
`$CI_PIPELINE_SOURCE == "merge_request_event"` (GitLab) or `on: pull_request`
(GitHub) rather than being scoped to the default branch or a tag.

5. Read the stack-specific reference for concrete commands and CI job patterns:
   - Node/TypeScript → `references/stack-node.md`
   - Python → `references/stack-python.md`
   - Go → `references/stack-go.md`
   - IaC/Terraform → skip quality gates audit (no application code), proceed directly to section 3 (Security Scanning) with focus on IaC scanning

6. Compare the project's jobs against the stack reference. Report each gate as PASS, FAIL, or PARTIAL (exists but misconfigured).

---

## 3. Audit Security Scanning

8. Check each security scan against the current pipeline:

**GitLab CI** — built-in templates:

| Scan                | Template                                        | Engine   | Required for                |
| ------------------- | ----------------------------------------------- | -------- | --------------------------- |
| SAST                | `Jobs/SAST.latest.gitlab-ci.yml`                | Semgrep  | All projects                |
| Secret Detection    | `Jobs/Secret-Detection.latest.gitlab-ci.yml`    | Gitleaks | All projects                |
| Dependency Scanning | `Jobs/Dependency-Scanning.latest.gitlab-ci.yml` | SBOM     | All projects                |
| Container Scanning  | `Jobs/Container-Scanning.latest.gitlab-ci.yml`  | Trivy    | Containerized apps          |
| DAST                | `Jobs/DAST.latest.gitlab-ci.yml`                | —        | Apps with HTTP endpoints    |
| IaC Scanning        | `Jobs/SAST-IaC.gitlab-ci.yml`                   | KICS     | Projects with Terraform/K8s |

**GitHub Actions** — marketplace actions:

| Scan                | Action                                                 | Engine                | Required for                |
| ------------------- | ------------------------------------------------------ | --------------------- | --------------------------- |
| SAST                | `github/codeql-action/analyze`                         | CodeQL                | All projects                |
| Secret Detection    | `trufflesecurity/trufflehog` or GitHub push protection | TruffleHog / built-in | All projects                |
| Dependency Scanning | `actions/dependency-review-action`                     | —                     | All projects                |
| Container Scanning  | `aquasecurity/trivy-action`                            | Trivy                 | Containerized apps          |
| DAST                | `zaproxy/action-full-scan`                             | ZAP                   | Apps with HTTP endpoints    |
| IaC Scanning        | `bridgecrewio/checkov-action`                          | Checkov               | Projects with Terraform/K8s |

9. For each scan, determine:
   - Is it included?
   - Is it configured correctly?
   - Does it run on the right pipeline types? (PR/MR vs default branch)

Report each as PRESENT, MISSING, or MISCONFIGURED.

---

## 4. Audit Release Practices

10. Read `references/release-and-branching.md`.

11. Check release configuration:

| Practice             | What to check                                                   | Pass criteria                                                                                        |
| -------------------- | --------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- |
| Semantic release     | `.releaserc.yml` or `release` config in `package.json`          | Config exists with commit-analyzer                                                                   |
| Conventional commits | commit-analyzer plugin present                                  | Plugin in semantic-release config                                                                    |
| Semver tagging       | Tag pattern `v\d+\.\d+\.\d+` triggers production                | Pipeline rules reference tag pattern                                                                 |
| Trunk-based dev      | Main branch is the release branch, short-lived feature branches | No long-lived release branches                                                                       |
| PR/MR pipelines      | Pipeline runs on PR/MR events                                   | Trigger rules configured                                                                             |
| Deduplication        | No duplicate pipelines for PR/MR + branch push                  | Guard present (GitLab: `$CI_OPEN_MERGE_REQUESTS`; GitHub: `on: pull_request` with `branches` filter) |

---

## 5. Audit Pipeline Patterns

12. Check structural best practices:

| Pattern                  | What to check                                               | Pass criteria                                      |
| ------------------------ | ----------------------------------------------------------- | -------------------------------------------------- |
| Stage ordering           | Stages follow build → test → scan → deploy                  | Stages/jobs declared in logical order              |
| Test parallelism         | Test jobs can run without waiting for build                 | GitLab: `needs: []`; GitHub: no `needs` dependency |
| Build/integration timing | Container build and integration/e2e jobs are scoped to the default branch or a release tag, not PR/MR | Rule excludes `merge_request_event`/`pull_request`; fast gate (lint/typecheck/unit) is the only thing required on a PR |
| Image pinning            | Docker images use pinned versions                           | No `latest` tags                                   |
| Template version pinning | Includes use tagged refs, not `main`                        | Ref uses `v*` tag pattern                          |
| Artifact reports         | Security scans produce platform-compatible report artifacts | GitLab: `artifacts.reports`; GitHub: SARIF uploads |

---

## 6. Present Findings

13. Output a structured report:

```
## CI Best Practices Audit: {project-name}

### Summary
- Quality gates: X/Y pass
- Security scans: X/Y present
- Release practices: X/Y configured
- Pipeline patterns: X/Y followed

### Missing (action required)

| # | Category | Item | Current | Recommended | Priority |
|---|---|---|---|---|---|
| 1 | Security | SAST | Not included | Add SAST scanning | P0 |

### Misconfigured

| # | Category | Item | Issue | Fix |
|---|---|---|---|---|
| 1 | Quality | Tests | No coverage artifacts | Add coverage report |

### Passed

| # | Category | Item |
|---|---|---|
| 1 | Quality | Typecheck |
```

---

## 7. Remediate

14. For each finding, offer to fix it. Group by effort:

**Quick fixes (add config/includes):**

- Add missing security scan jobs or includes
- Add missing artifact/report declarations
- Add test parallelism configuration
- Add pipeline deduplication rules

**Medium fixes (add jobs):**

- Add typecheck/lint/format/test jobs for the detected stack
- Add coverage reporting
- Configure semantic release

**Larger changes (new infrastructure):**

- Set up DAST (requires running application endpoint)
- Set up IaC scanning (requires Checkov/KICS config)

15. Before making changes, show the user the proposed diff and confirm.

16. After applying changes, recommend the user run the pipeline's runnable jobs locally to verify them before pushing.
