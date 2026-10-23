# Attaching Screenshots and Videos to PRs / MRs

Both GitHub and GitLab render PNG, JPEG, GIF, WebP, SVG, MP4, MOV and WebM inline in descriptions and comments, so `playwright-cli screenshot` and `video-start` output can be attached as is.

## When to attach

Attach visual evidence when it saves the reviewer a checkout: a screenshot of a UI fix, a before/after pair, a short video of a new user-facing flow, or the failure state when filing a bug. Skip it for refactors, backend-only changes and anything the diff already shows.

## When creating the PR / MR

### GitHub

GitHub does not have a CLI flag for attachments. Push images to the branch and reference them with relative paths in the body, or paste them in the GitHub web editor.

```bash
playwright-cli screenshot --filename=settings-after.png

gh pr create --title "fix(settings): keep name after save" --body "$(cat body.md)"
# then drag-and-drop the image into the PR description via the web UI
```

### GitLab

`glab mr create` uploads local files with the repeatable `--attach` flag:

```bash
playwright-cli screenshot --filename=settings-after.png

glab mr create --title "fix(settings): keep name after save" --description "$(cat body.md)" \
  --attach ./settings-after.png --attach ./settings-flow.webm
```

## On an existing PR / MR

### GitHub

```bash
gh pr comment <number> --body "Settings page after the fix.

![settings-after](settings-after.png)"
```

Or drag-and-drop files into the comment box in the GitHub web UI.

### GitLab

`glab mr note` has no `--attach`. Upload the file to the project, then post the returned Markdown:

```bash
md=$(glab api --method POST projects/:id/uploads --form file=@./settings-after.png | jq -r .markdown)
glab mr note 123 --message "Settings page after the fix.

$md"
```

The upload response `markdown` field is a ready-to-paste `![name](/uploads/...)` link. Repeat for each file.

## Limits

- GitHub: 25 MB per file for most formats, 10 MB for images.
- GitLab: instance-configured (10 MB by default). Keep recordings short.
- Both require write access to the repo.

## From CI

### GitHub Actions

Publish the Playwright output as an artifact and link it in a PR comment:

```yaml
- uses: actions/upload-artifact@v4
  if: always()
  with:
    name: playwright-report
    path: playwright-report/
    retention-days: 14
```

### GitLab CI

`expose_as` adds a link to the MR widget:

```yaml
e2e:
  script:
    - npx playwright test
  artifacts:
    when: always
    expose_as: "Playwright report"
    paths:
      - playwright-report/
    expire_in: 14 days
```

For a polished walkthrough of a new feature, record a hero script as described in the `playwright-cli` skill (`references/video-recording.md`) and attach the resulting WebM the same way.
