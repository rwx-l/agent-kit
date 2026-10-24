# Container image defaults

Use **Docker Hardened Images (DHI)** from `dhi.io` by default when creating or changing application images, build stages, containerized CI jobs, Dev Containers, and Compose/test services. An organization's mirror of the same DHI is also acceptable. This policy does not require turning a host-based workflow into a containerized one.

## Select and pin images

- Select the repository, supported language/service version, OS family, and architecture from the [DHI catalog](https://hub.docker.com/hardened-images/catalog). Verify the tag exists and resolve its digest. Commit an explicit tag plus `@sha256:<verified-digest>`; do not invent a digest or use `latest`.
- Use a `-dev` or documented SDK variant for builds, CI scripts, and Dev Containers that need a shell or package manager. Use a matching non-dev runtime variant for the final application stage. Match Python/Node versions, libc, OS family, architecture, and required shared libraries when copying artifacts between stages.
- Install compilers, package managers, and development tools only in build/dev stages. Final runtime images must run as a non-root user and contain only runtime dependencies. Inspect the selected image's user and entrypoint; do not assume a username, binary path, or shell exists.
- Use exec-form entrypoints, commands, and health checks in shell-less runtime images. Do not add a shell solely for a health check. Preserve service-specific initialization and storage permissions when selecting a database image.
- Resolve image placeholders in these templates before using them. Pin CI image variables to a verified DHI reference (or its mirror); a variable name alone does not establish that an image is hardened. A digest pin needs a regular update process to receive security fixes.

## Authentication and CI

Authenticate before pulling: `docker login dhi.io` or `podman login dhi.io`. Reuse existing credentials. For automation, supply an organization or personal access token through the CI secret store and `--password-stdin`; never commit credentials or put them in Dockerfile arguments/layers.

Container job and service images are pulled before job scripts execute. Configure the runner's registry credentials (for example, GitLab `DOCKER_AUTH_CONFIG` or GitHub Actions container credentials) for `dhi.io` before the job starts. A login in `before_script` is too late for that job's image. Log in separately before Docker/Podman build steps if their builder needs registry access.

The GitLab Docker Hub dependency-proxy prefix is not a proxy for `dhi.io`; use the DHI reference directly or configure an actual DHI mirror. For Kubernetes, provision the matching registry pull secret through the deployment's secret management.

## Compatibility and exceptions

If the catalog does not offer a compatible service, architecture, or required development toolchain, record the constraint and chosen alternative in the project's setup documentation or decision record. Use a maintained, digest-pinned minimal image as the exception. Missing registry credentials are a setup prerequisite, not a reason to silently fall back to an unhardened image. Do not change an application's language or database version just to obtain a DHI.

Vendor appliances (such as ClickStack), scanner images, DinD services, and Dev Container features need their own compatibility check. Prefer a suitable DHI or a custom image based on a DHI dev variant where practical; otherwise document why the vendor image is required. Do not assume every Docker Official Image has a drop-in `dhi.io` equivalent.

Before adopting the selected image, build and run the affected workflow: verify application startup, non-root file permissions, health checks, native extensions, and any database migration/test setup. For Dev Containers, also verify user creation, editor startup, and feature installation. Image selection alone is not runtime validation.

Sources: [Use a Docker Hardened Image](https://docs.docker.com/dhi/how-to/use/), [migration checklist](https://docs.docker.com/dhi/migration/checklist/), [Python migration](https://docs.docker.com/dhi/migration/examples/python/), [Node.js migration](https://docs.docker.com/dhi/migration/examples/node/).
