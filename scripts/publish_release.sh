#!/usr/bin/env bash
# Publish only complete releases; reruns resume a draft or verify an existing release.
set -euo pipefail
: "${GH_REPO:?GH_REPO is required}"
: "${RELEASE_TAG:?RELEASE_TAG is required}"
: "${RELEASE_SHA:?RELEASE_SHA is required}"

# Validate artifacts before creating any remote state.
(cd dist && sha256sum --check SHA256SUMS)
test -f "dist/agent-kit-${RELEASE_TAG#v}.zip"

# Refuse a tag collision even when no release exists yet.
tag_refs=$(gh api "repos/$GH_REPO/git/matching-refs/tags/$RELEASE_TAG")
if jq -e --arg ref "refs/tags/$RELEASE_TAG" 'any(.[]; .ref == $ref)' <<< "$tag_refs" >/dev/null; then
  actual_sha=$(gh api "repos/$GH_REPO/commits/$RELEASE_TAG" --jq .sha)
  test "$actual_sha" = "$RELEASE_SHA"
fi

if release=$(gh release view "$RELEASE_TAG" --json isDraft,targetCommitish); then
  is_draft=$(jq -r '.isDraft' <<< "$release")
  if [ "$is_draft" = false ]; then
    actual_sha=$(gh api "repos/$GH_REPO/commits/$RELEASE_TAG" --jq .sha)
    test "$actual_sha" = "$RELEASE_SHA"
    # A published release is complete; never overwrite its assets on rerun.
    exit 0
  fi
  test "$(jq -r '.targetCommitish' <<< "$release")" = "$RELEASE_SHA"
else
  gh release create "$RELEASE_TAG" --target "$RELEASE_SHA" --generate-notes --draft
fi

gh release upload "$RELEASE_TAG" "dist/agent-kit-${RELEASE_TAG#v}.zip" dist/SHA256SUMS --clobber
gh release edit "$RELEASE_TAG" --draft=false
