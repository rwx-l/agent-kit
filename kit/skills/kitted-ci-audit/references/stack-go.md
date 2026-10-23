# Go CI Quality Gates

Applies to: Go web services, Go libraries

---

## Quality Gate Commands

| Gate | Command | Notes |
|---|---|---|
| Typecheck | Included in `go build` | Go compiler checks types at build time |
| Lint (Go) | `golangci-lint run` | golangci-lint v2 |
| Lint (OpenAPI) | `vacuum lint openapi.yml` | Only for API projects with OpenAPI spec |
| Test | `go test -v -race -cover -short ./...` | Race detector enabled |
| Vuln check | `govulncheck ./...` | Go vulnerability database check |
| Dep graph | `go mod graph > go.graph` | Generates dependency graph for dependency scanning |
| Coverage | Cobertura via gocover-cobertura | Convert go cover output |

---

## CI Job Patterns

### Lint

```yaml
lint:go:
  stage: lint
  image: ${CI_DEPENDENCY_PROXY_DIRECT_GROUP_IMAGE_PREFIX}/golangci/golangci-lint:v2.13.1
  needs: []
  script:
    - golangci-lint run
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
      when: never
    - if: $CI_COMMIT_BRANCH
```

### Test

```yaml
test:
  stage: test
  image: ${CI_DEPENDENCY_PROXY_DIRECT_GROUP_IMAGE_PREFIX}/golang:1.24
  needs: []
  script:
    - go test -v -race -cover -short -coverprofile=coverage.out ./...
    - go install github.com/boumenot/gocover-cobertura@v1.2.0
    - gocover-cobertura < coverage.out > coverage.xml
  coverage: '/coverage: \d+\.\d+% of statements/'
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

### Vulnerability Check

```yaml
govulncheck:
  stage: test
  image: ${CI_DEPENDENCY_PROXY_DIRECT_GROUP_IMAGE_PREFIX}/golang:1.24
  needs: []
  script:
    - go install golang.org/x/vuln/cmd/govulncheck@v1.1.4
    - govulncheck ./...
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
      when: never
    - if: $CI_COMMIT_BRANCH
```

### Build (for dependency scanning)

```yaml
go:build:
  stage: build
  image: ${CI_DEPENDENCY_PROXY_DIRECT_GROUP_IMAGE_PREFIX}/golang:1.24
  needs: []
  script:
    - go build ./...
    - go mod graph > go.graph
  artifacts:
    paths:
      - go.graph
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
    - if: $CI_COMMIT_BRANCH && $CI_OPEN_MERGE_REQUESTS
      when: never
    - if: $CI_COMMIT_BRANCH
```

The `go.graph` artifact is consumed by dependency scanning to analyze Go module dependencies.
