# Platform Detection

Determine whether the current repo is hosted on GitHub or GitLab before running any platform-specific commands.

## Detection

```bash
git remote get-url origin 2>/dev/null
```

| Remote URL contains | Platform | CLI | Code review term | Shorthand |
|---|---|---|---|---|
| `github.com` | GitHub | `gh` | pull request / PR | PR |
| `gitlab` | GitLab | `glab` | merge request / MR | MR |

If neither matches, ask the user which platform they use.

## Command mapping

| Operation | GitHub (`gh`) | GitLab (`glab`) |
|---|---|---|
| **Create review** | `gh pr create` | `glab mr create` |
| **List reviews** | `gh pr list` | `glab mr list` |
| **View review** | `gh pr view <number>` | `glab mr view <iid>` |
| **Edit review** | `gh pr edit <number>` | `glab mr update <iid>` |
| **Merge** | `gh pr merge <number>` | `glab mr merge <iid>` |
| **Mark ready** | `gh pr ready <number>` | `glab mr update <iid> --ready` |
| **Add reviewer** | `gh pr edit <number> --add-reviewer <user>` | `glab mr update <iid> --reviewer <user>` |
| **Comment on review** | `gh pr comment <number> --body "..."` | `glab mr note <iid> --message "..."` |
| **Check CI status** | `gh run list --branch <branch>` | `glab ci status` |
| **Watch CI** | `gh run watch <run-id>` | `glab ci status --live` |
| **View CI checks** | `gh pr checks <number>` | `glab ci status -b <branch>` |
| **Read job log** | `gh run view <run-id> --log-failed` | `glab ci trace -p <pipeline-id> <job>` |
| **Re-run failed** | `gh run rerun <run-id> --failed` | `glab ci retry <job-id>` |
| **Create issue** | `gh issue create` | `glab issue create` |
| **View issue** | `gh issue view <number>` | `glab issue view <iid>` |
| **List issues** | `gh issue list` | `glab issue list` |
| **Close issue** | `gh issue close <number>` | `glab issue close <iid>` |
| **Comment on issue** | `gh issue comment <number> --body "..."` | `glab issue note <iid> --message "..."` |
| **Edit issue** | `gh issue edit <number>` | `glab issue update <iid>` |
| **Create release** | `gh release create <tag>` | `glab release create <tag>` |
| **View release** | `gh release view <tag>` | `glab release view <tag>` |
| **API call** | `gh api <endpoint>` | `glab api <endpoint>` |
| **Open in browser** | `gh pr view --web` | `glab ci view --web` |
| **Auth status** | `gh auth status` | `glab auth status` |

## API endpoint differences

GitHub and GitLab APIs have different URL structures:

- **GitHub**: `gh api repos/{owner}/{repo}/pulls/<number>/comments`
- **GitLab**: `glab api projects/:fullpath/merge_requests/<iid>/discussions`

GitLab uses `:fullpath` as a convenience placeholder resolved by `glab`. GitHub uses `{owner}/{repo}` resolved by `gh`.

## CI configuration

| Aspect | GitHub | GitLab |
|---|---|---|
| Config file | `.github/workflows/*.yml` | `.gitlab-ci.yml` |
| CI unit | workflow run → jobs | pipeline → stages → jobs |
| Scan types | GitHub Actions marketplace | built-in templates / includes |

## Description flag

- **GitHub**: `gh pr create --body "..."`
- **GitLab**: `glab mr create --description "..."` (NOT `--body`)

## Threaded replies

- **GitHub**: `gh api --method POST repos/{owner}/{repo}/pulls/<number>/comments -f body="..."`
- **GitLab**: `glab api --method POST projects/:fullpath/merge_requests/<iid>/discussions/<discussion_id>/notes -f body="..."`
