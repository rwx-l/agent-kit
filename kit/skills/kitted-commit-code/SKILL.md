---
name: kitted-commit-code
version: "0.1.1"
description: "Use when the engineer explicitly invokes /kitted-commit-code to commit and push changes. Manual-only skill, never run this automatically."
source:
  type: gt
---

Do NOT run this skill unless the engineer explicitly invoked it via /kitted-commit-code.

Perform these steps:

1. Check what files have changed across the whole session (staged and unstaged):

   ```
   git status
   git diff --stat
   ```

2. Review recent git log and the full diff to understand all changes made during
   this session, so you can write an accurate commit message:

   ```
   git log --oneline -10
   git diff HEAD
   ```

3. Stage all changed files explicitly (list each file, do not use `git add .` or
   `git add -A`).

4. Write a commit message that follows the Conventional Commits specification.
   If you are not already familiar with the specification, fetch it from
   https://www.conventionalcommits.org/en/v1.0.0/ before writing the message.

   The message must summarise the substantive changes made during the session.
   Key rules:
   - Format: `<type>[optional scope]: <description>`
   - Types: `feat` (new feature), `fix` (bug fix), `chore` (maintenance),
     `refactor`, `test`, `docs`, `style` (formatting only), etc.
   - Use a breaking change footer (`BREAKING CHANGE: ...`) if applicable
   - The description should be concise but accurately reflect the session work
   - Add a body if multiple distinct changes need explaining

   Use a heredoc to pass the commit message:

   ```
   git commit -m "$(cat <<'EOF'
   <type>[scope]: <description>

   [optional body]
   EOF
   )"
   ```

5. If there is nothing to commit, inform the user and skip the commit.

6. Push the commit to the remote repository. Determine the current branch name
   and push with the upstream tracking flag:

   ```
   git push origin -u "$(git rev-parse --abbrev-ref HEAD)"
   ```

   If the push fails (e.g. due to a diverged remote branch or permission error),
   stop and inform the engineer of the failure. Do not attempt to force-push or
   rebase automatically — let the engineer decide how to resolve it.

7. Report a brief summary of what was committed and pushed. Only report success
   if the push actually succeeded.
