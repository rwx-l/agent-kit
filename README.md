# agent-kit

Engineering skills, shared specifications, and optional project templates for Codex and Claude Code. **APM manages installation, versions, lockfiles, updates, and release packaging.** No custom package installer is required.

## Install in another project

Use **APM 0.35.0**, the version exercised by our integration tests. For example, install it with `pipx install apm-cli==0.35.0` (or use a Python virtual environment and `pip install apm-cli==0.35.0`). See [APM installation](https://microsoft.github.io/apm/getting-started/installation/).

After `v0.2.0` is published, run from your project's root:

```bash
apm install xavieryeo/agent-kit/kit#v0.2.0 --target codex,claude
```

Use `--target codex` or `--target claude` for one agent. Install the full kit so skills have their shared resources and cross-skill dependencies. APM records the dependency and targets in the consuming project's `apm.yml`, and pins the resolved dependency in `apm.lock.yaml`.

Commit those two files and APM's `.gitignore` update. On a fresh checkout or in CI, restore with:

```bash
apm install --frozen
```

APM uses `.agents/skills/` for Codex and `.claude/skills/` for Claude. Keep `apm_modules/` available: APM rewrites cross-skill Markdown links to that restored dependency tree. Do not rely on committing only the deployed skill files. Restart an existing agent session if it does not discover new skills.

Private repositories require Git credentials with access to agent-kit. In another repository's Actions workflow, its default `GITHUB_TOKEN` generally cannot read a separate private repository; use a GitHub App or fine-grained token with Contents read access, according to [APM authentication](https://microsoft.github.io/apm/consumer/authentication/).

## Shared specifications and templates

APM deploys skill directories as complete units. Shared resources therefore live in a dedicated skill:

```text
kit/
  apm.yml
  skills/
    kitted-harness-plan/
    ...
    kitted-project-resources/
      SKILL.md
      specs/
      references/platform.md
      templates/project/
      scripts/init_project.py
```

The resources skill indexes the engineering specs. Other skills link to the relevant spec or platform guide using relative Markdown links that work after APM installation. Each skill also retains its own scripts, references, and assets.

**Project templates are opt-in.** From a project with the Codex target installed:

```bash
python3 .agents/skills/kitted-project-resources/scripts/init_project.py --dry-run
python3 .agents/skills/kitted-project-resources/scripts/init_project.py
```

For Claude-only projects, substitute `.claude/skills/`. Use `--project /path/to/project` to choose another destination. Existing files are skipped. Fill in the `{{PLACEHOLDERS}}` before adopting the generated `AGENTS.md` or running `init.sh`. The helper never executes copied scripts or installs dependencies.

Copied templates belong to the consuming project. APM updates the bundled template sources but does not overwrite your project files. Some guardrail scripts need PyYAML in the Python interpreter used to run them: `python3 -m pip install PyYAML==6.0.3`.

## Container image defaults

The kit defaults to **Docker Hardened Images (DHI)** for application, build, CI, development, and test-service containers. Use matching dev/runtime variants, verified digest pins, and pre-pull registry authentication. Compatibility exceptions must be documented. See the [container image policy](kit/skills/kitted-project-resources/references/container-images.md); the specs, starter agent instructions, CI guidance, and `SEC-005` guardrail apply this default.

## Updates

For a deliberately pinned Git dependency, change the tag in the consuming project's `apm.yml` to the next published release, then run:

```bash
apm install
```

Review and commit the manifest and lockfile changes. Keep the APM CLI version consistent across developers and CI. `apm install --frozen` restores the recorded dependency; it does not select a newer release. APM also provides [update planning](https://microsoft.github.io/apm/consumer/update-and-refresh/) for dependency upgrades.

Keep project customizations outside package-managed skill files where possible. Do not use `--force` to resolve conflicts without reviewing the edits it would overwrite.

## Install a release archive

Git dependencies are the preferred route for reproducible project setup. For an offline handoff, CI also publishes an APM-native ZIP and `SHA256SUMS`:

```bash
(
set -eu
bundle_dir=$(mktemp -d)
gh release download v0.2.0 --repo xavieryeo/agent-kit \
  --pattern agent-kit-0.2.0.zip --pattern SHA256SUMS --dir "$bundle_dir"
(cd "$bundle_dir" && sha256sum -c SHA256SUMS)
# macOS: substitute `shasum -a 256 -c SHA256SUMS` above.
apm install "$bundle_dir/agent-kit-0.2.0.zip" --target codex,claude
)
```

APM verifies the embedded per-file hashes before deployment. A checksum detects corruption; publisher trust comes from GitHub and the HTTPS download.

Archive installation records deployed files in APM's lockfile but does **not** add a source dependency to `apm.yml`. Keep the archive and rerun its install command to restore that setup; do not assume `apm install --frozen` can redownload it. APM 0.35.0 skips differing existing files on archive installation, even when they came from an earlier release. For an offline upgrade, back up and review local edits, inspect `apm install <new-archive> --target codex,claude --dry-run`, then use `--force` only after accepting the overwrite. A zero exit status without `--force` does not mean every file was updated. Prefer Git dependencies for routine updates.

The ZIP contains only `skills/` (including specs, templates, and helper scripts), `plugin.json`, and APM's integrity lockfile, inside a versioned archive directory. It excludes repository CI files, root tests, build tooling, and Python caches. GitHub's automatic full-source downloads are separate artifacts.

## Develop and release

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python kit/skills/kitted-guardrail-checks/scripts/test_check.py
python kit/skills/kitted-guardrail-checks/scripts/test_validate_pack.py
python kit/skills/kitted-tickets/scripts/test_tickets.py
python scripts/build_release.py v0.2.0
```

The builder stages only `kit/apm.yml` and `kit/skills/` in a temporary directory, runs native `apm lock` and `apm pack`, verifies the archive's contents and hashes, and writes the ZIP plus `SHA256SUMS` into `dist/`. It does not generate manifests or package files in the checkout. `kit/apm.yml` has an explicit `skills/` include list and no external dependencies.

APM 0.35.0 requires two details captured by the builder: `apm lock` must precede packing to produce integrity metadata, and `apm pack --target all` avoids invalid `minimal` target metadata in a clean producer. The target flag is deprecated upstream, so keep this workaround until a tested APM upgrade removes the need for it.

`.github/workflows/release.yml` validates pull requests and publishes a GitHub Release for every push to `main` after all checks pass. No manual tag is needed. Each release tags the exact pushed commit and includes the ZIP and `SHA256SUMS`. Tag pushes do not trigger another release.

Automatic versions add the workflow run number to the patch in `kit/apm.yml`: base `0.2.0`, run `42` produces `v0.2.42`. Pull-request runs may leave gaps. Keep the base version unchanged for routine releases; advance its major/minor and reset the patch to zero when starting a new release line. The builder stamps the automatic version into the staged package metadata and archive name; the checkout's manifest stays at the base version. Git source installs therefore retain the base metadata version; the Git ref/lockfile identifies the exact revision.

To reproduce an automatic bundle locally:

```bash
python scripts/build_release.py v0.2.42 --run-number 42
```

Publication uploads artifacts to a draft before making the release public. Rerunning a workflow resumes its draft or verifies the already published release at the same commit; it does not replace published assets. A tag belonging to another commit fails publication. Distinct pushes are not cancelled or serialized together, so every successful push can publish even during rapid updates.

The tests exercise native source installation and frozen restoration, archive installation for both agents, dependency updates and reviewed archive overwrites, relative resource links, an installed guardrail script, archive integrity rejection, local-edit preservation, explicit template copying, automatic version metadata, and publication retries/collisions. The release job has Contents write permission; validation has read-only permission. No npm package or custom registry is required.

Existing limitation: `test_resolve.py` expects absent `stack-go` and `stack-java` packs. It fails and remains outside the release gate. Go/Java automatic guardrail selection is incomplete; these distribution tests do not certify every skill workflow. Existing source attribution remains in the skills; a repository-wide distribution license has not been declared, and APM reports that as `NOASSERTION`.

## Migrating from the custom installer

Version 0.2.0 replaces `scripts/install.py` and `.agent-kit/manifest.json` tracking with APM. Specs and template sources now live under `kitted-project-resources`.

If you used the earlier installer, back up your project first. Use `.agent-kit/manifest.json` to identify the files it managed and preserve any local edits. Remove only those old managed copies before installing through APM; do not delete an entire skills directory that may contain other packages. Copied project templates were never managed and should remain. Once the APM installation is verified, remove the obsolete `.agent-kit/` metadata and old spec copies after updating any project references to them. The new setup does not silently migrate or overwrite an existing installation.
