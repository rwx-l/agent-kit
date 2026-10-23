# agent-kit

Engineering skills, shared specifications, and starter project templates for Codex and Claude Code. Releases contain the complete `kit/` bundle and a Python installer.

## Install into another repository

Requires Python 3.10+ and GitHub CLI (`gh`). Authenticate `gh` with access to `xavieryeo/agent-kit` if it is private. Run from your project's root after the release has been published:

```bash
(
set -eu
release=v0.1.2
bundle_dir=$(mktemp -d)
gh release download "$release" --repo xavieryeo/agent-kit \
  --pattern "agent-kit-$release.tar.gz" --pattern SHA256SUMS --dir "$bundle_dir"
(cd "$bundle_dir" && sha256sum -c SHA256SUMS)
# macOS: use `shasum -a 256 -c SHA256SUMS` instead.
tar -xzf "$bundle_dir/agent-kit-$release.tar.gz" -C "$bundle_dir" install.py
python3 "$bundle_dir/install.py" \
  --archive "$bundle_dir/agent-kit-$release.tar.gz" \
  --checksum "$bundle_dir/SHA256SUMS" --agent both
)
```

Stop if any command fails. Verification happens before extracting the installer, and the installer verifies the archive again. Checksums detect corruption; trust in the publisher comes from the GitHub release and HTTPS download.

Choose `--agent codex`, `--agent claude`, or `--agent both` (default). Add `--dry-run` to preview without changing project files. Use `--project /path/to/project` to target another directory.

| Content | Destination |
| --- | --- |
| Codex skills and their supporting files | `.agents/skills/` |
| Claude Code skills and their supporting files | `.claude/skills/` |
| Shared specifications | `.agent-kit/specs/` |
| Installed version and managed-file hashes | `.agent-kit/manifest.json` |
| Reusable installer | `.agent-kit/install.py` |

Skills include a pointer to the installed shared specifications. Restart your agent session if it does not discover newly installed skills. The installer uses only Python's standard library; some skill scripts separately require PyYAML (`python3 -m pip install PyYAML==6.0.3`).

Commit the installed directories and manifest to your project so normal checkouts include the selected release. Review your project's ignore rules if these directories are ignored.

## Optional project templates

Add `--templates` to copy missing files from `kit/templates/project/` into the project root. Existing files are skipped. Templates contain `{{PLACEHOLDERS}}` that you must fill in before using them, including `AGENTS.md` and `init.sh`. The installer does not execute templates or modify existing project instructions.

Templates belong to the consuming project after copying: updates never overwrite or delete them. To consult newer templates, download a release and inspect `kit/templates/project/` separately.

## Update

Run the installed installer with an explicit published version:

```bash
python3 .agent-kit/install.py --version v0.1.3 --dry-run
python3 .agent-kit/install.py --version v0.1.3
```

The installer downloads the archive and checksums using `gh`, preserves the original agent selection, and updates unchanged managed files. Files removed upstream are removed locally only when unchanged. A conflicting local edit or unrelated destination file aborts installation before writes. Save your edits elsewhere, restore the managed version, update, then reapply your customization. There is deliberately no force-overwrite option. Keep the same agent selection during updates.

To install offline, pass `--archive` and `--checksum` as in the initial installation. Updates require the release assets, not Git access to the source tree.

For downloads in another private repository's GitHub Actions, supply a fine-grained token or GitHub App token with Contents read access to agent-kit as `GH_TOKEN`. A consuming repository's default `GITHUB_TOKEN` generally cannot read a separate private repository. Store credentials in GitHub secrets, never in the committed installer or manifest.

## Validate and release

`.github/workflows/release.yml` runs distribution tests, guardrail checker and pack-validator tests, and a bundle build on pull requests and pushes to `main`. Version-tag pushes run the same checks and publish the resulting archive plus `SHA256SUMS` as a GitHub Release only after they pass.

For a release:

1. Set `version` in `kit/apm.yml` to the release version and merge the change into `main`.
2. From the reviewed commit, create and push a matching tag:

   ```bash
   git tag v0.1.2
   git push origin v0.1.2
   ```

3. Check the Actions run and release assets before asking projects to install it.

Tags must use `vMAJOR.MINOR.PATCH` and match `kit/apm.yml`. Use a new version for each release; the workflow does not overwrite existing releases. The release job has Contents write permission; validation jobs have read-only permission. No npm publishing is needed.

Local validation:

```bash
python3 -m pip install PyYAML==6.0.3
python3 -m unittest discover -s tests -v
python3 kit/skills/kitted-guardrail-checks/scripts/test_check.py
python3 kit/skills/kitted-guardrail-checks/scripts/test_validate_pack.py
python3 scripts/build_release.py v0.1.2
```

The builder includes skills, specs, templates, and `kit/apm.yml`, excluding Python caches. It checks that skill names match their directories. Release artifacts are written under ignored `dist/`. The bundle retains each skill's existing source attribution; review upstream license obligations before distributing externally.

Known existing limitation: `test_resolve.py` expects `stack-go` and `stack-java` packs, which are absent from this repository. It fails and is not a release gate. Go/Java automatic guardrail selection remains incomplete; distribution validation does not certify every skill workflow. Restore those packs and resolve the suite before adding this test to CI.
