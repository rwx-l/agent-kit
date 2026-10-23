---
name: kitted-release
version: "0.1.1"
description: "Use when the user says 'release', 'cut a release', 'bump version', 'ship a release', 'release main', or 'next version'. Detects how the repo handles releases and drives the process from the terminal. Don't use for creating PRs/MRs, deploying to environments, or publishing to the marketplace."
source:
  type: gt
---

# Release

Cuts the next release for a repo. Detects the release mechanism, previews the version bump, and drives the release from the terminal.

## Platform detection

Read [platform detection](../kitted-project-resources/references/platform.md) to detect whether this repo uses GitHub or GitLab. Use the matching CLI (`gh` or `glab`) throughout.

## Prerequisites

- `gh` (GitHub) or `glab` (GitLab) CLI authenticated
- `jq` installed
- Repository uses conventional commits

## Workflow

### Detect release mechanism

1. Resolve the default branch name.

**GH:**

```bash
gh api repos/{owner}/{repo} | jq -r '.default_branch'
```

**GL:**

```bash
glab api "projects/:id" | jq -r '.default_branch'
```

Store the result as `DEFAULT_BRANCH`.

Done when the default branch name is known.

2. Check for a `.releaserc*` file in the repo root. Read it to understand what the release process does (which files get version-bumped, what plugins run).

If no `.releaserc*` exists, check `package.json` for a `release` key. If neither exists, tell the user: "No semantic-release config found. Create a release manually with `gh release create` (GitHub) or `glab release create` (GitLab)." Stop.

Done when the release config is read.

3. Check the CI config (`.github/workflows/*.yml` or `.gitlab-ci.yml`) for release jobs. Look for jobs whose script runs `semantic-release`.

Classify the release job:

- **Manual**: job has a manual trigger (`workflow_dispatch` on GitHub, `when: manual` on GitLab). The skill will trigger it.
- **Automatic**: job runs on push to the default branch. The skill will confirm the latest run succeeded.
- **Not found**: no release job in CI. Tell the user: "Repo has `.releaserc` but no CI job to run it. Run `npx semantic-release` locally or add a release job to CI." Stop.

Store the job name (e.g. `semantic-release`, `publish-template`).

Done when the release job name and type (manual or automatic) are known.

### Preview the release

4. Fetch the latest git tags and identify the current version.

```bash
git fetch --tags
git tag --sort=-v:refname | head -1
```

If no tags exist, this is the first release. Use the root commit as the base: `git rev-list --max-parents=0 HEAD`. Report: "No existing tags. This will be the first release."

Done when current version (or first-release state) is known.

5. Show commits since the last release.

```bash
git log <last-tag>..HEAD --oneline
```

If this is the first release, use `git log --oneline` to show all commits.

If no commits exist since the last tag, tell the user "Nothing to release" and stop.

Done when the user sees the commit list.

6. Determine the expected version bump from conventional commit types:
   - Any `feat:` commit = minor bump
   - Only `fix:`, `perf:`, `docs:`, `refactor:`, etc. = patch bump
   - Any commit with `BREAKING CHANGE:` in body or `!` after type = major bump

Report: "Expecting a {major|minor|patch} bump to v{X.Y.Z} based on {N} commits."

Done when bump type is reported.

7. Check for breaking changes that no commit marks. Commit markers miss removals and renames that land in `refactor:` or `feat:` commits. List the files deleted or renamed since the last tag:

```bash
git diff --name-status --diff-filter=DR <last-tag>..HEAD
```

From that list, keep the paths that consumers depend on: skill or package directories, documented commands, CLI entry points, public config files, exported modules, and API schemas. Ignore tests, fixtures, and internal files. Also look for commits that retire a documented file or option (for example "remove", "drop", "retire", "rename" in the subject).

Drop each change that an existing `BREAKING CHANGE:` footer already names. If none are left, report "No unmarked breaking changes" and go to step 8.

Otherwise, stop. If step 6 expects a minor or patch bump, report: "Found {N} breaking changes with no `BREAKING CHANGE:` marker. semantic-release will cut v{X.Y.Z}, not v{next major}." If step 6 already expects a major bump, report: "Found {N} breaking changes that no `BREAKING CHANGE:` footer names. The version is right, but the release notes will leave them out." List each change with its commit. Ask the user to choose:

- **Mark it major (Recommended).** Land a commit on the default branch through a PR / MR, for example a migration note in the README, with a `BREAKING CHANGE:` footer that lists the changes. Use the footer, not `type!:`: the default `angular` preset of `@semantic-release/commit-analyzer` does not parse `!`. Only the `conventionalcommits` preset does. Tell the user not to squash the PR / MR unless the squash message keeps the footer. Wait for it to merge, then go back to step 4.
- **Release as is.** The user confirms the changes are not breaking for consumers, or accepts notes that leave them out. Go to step 8.

Done when the user has chosen, or no unmarked breaking changes exist.

### Execute the release

8. Find the latest CI run on the default branch.

**GH:**

```bash
gh run list --branch "${DEFAULT_BRANCH}" --limit 1 --json databaseId,status,createdAt | jq -r '.[0] | "Run #\(.databaseId) — status: \(.status) — created: \(.createdAt)"'
```

**GL:**

```bash
glab api "projects/:id/pipelines?ref=${DEFAULT_BRANCH}&per_page=1" | jq -r '.[0] | "Pipeline #\(.id) — status: \(.status) — created: \(.created_at)"'
```

If no run/pipeline exists, tell the user to push or trigger one first and stop.

Done when run/pipeline ID is known.

9. Find the release job in that run/pipeline by the name from step 3.

**GH:**

```bash
gh run view <run-id> --json jobs | jq -r '.jobs[] | select(.name == "<job-name>") | "Job #\(.databaseId) — status: \(.status) — conclusion: \(.conclusion)"'
```

**GL:**

```bash
glab api "projects/:id/pipelines/<pipeline-id>/jobs?per_page=100&name=<job-name>" | jq -r '.[] | select(.name == "<job-name>") | "Job #\(.id) — status: \(.status)"'
```

If **automatic** release job:

- If status is `success` (GL) / conclusion is `success` (GH), check whether its run produced the expected new tag (step 11). If yes, report it. If no, the release may have been a no-op (no releasable commits on the CI run). Tell the user.
- If status is `failed`, fetch the job log tail and report the failure. Stop.
- If status is `running` or `pending` / `in_progress`, go to step 10 to poll.

If **manual** release job:

- If already succeeded, the release was already cut from this run. Tell the user and stop.
- Confirm with the user before triggering: "Ready to trigger {job-name} job #{id} on run/pipeline #{id}. This will release the next version. Proceed?"
- Trigger the job:

**GH:**

```bash
gh workflow run <workflow-file> --ref "${DEFAULT_BRANCH}"
```

Note: GitHub Actions `workflow_dispatch` triggers a new run. Poll for the new run with `gh run list`.

**GL:**

```bash
glab api --method POST "projects/:id/jobs/<job-id>/play" | jq -r '"Job #\(.id) — status: \(.status)\nURL: \(.web_url)"'
```

Done when the job is running (or already succeeded for automatic jobs).

10. Poll the job status every 30 seconds, up to 40 attempts (20 minutes).

**GH:**

```bash
sleep 30
gh run view <run-id> --json status,conclusion | jq -r '"\(.status) \(.conclusion)"'
```

**GL:**

```bash
sleep 30
glab api "projects/:id/jobs/<job-id>" | jq -r '.status'
```

Run `sleep 30` before each poll attempt.

If status is `failed` or `canceled`, fetch the job log tail and report the failure. Stop.

If 40 attempts pass with no terminal status, report the timeout with the job URL and stop.

Done when status is `success`.

### Confirm

11. Verify the new release exists.

**GH:**

```bash
gh release view --json tagName,url | jq -r '"Released: \(.tagName)\nURL: \(.url)"'
```

**GL:**

```bash
glab api "projects/:id/releases?per_page=1" | jq -r '.[0] | "Released: \(.tag_name)\nURL: \(._links.self // "N/A")"'
```

Pull the latest tags locally:

```bash
git fetch --tags
```

Report: "Released {tag}. Release URL: {url}"

Done when the new version is confirmed and reported.
