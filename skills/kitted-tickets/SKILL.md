---
name: kitted-tickets
description: Track work as Markdown tickets in the project's own repo, claimed by pushing a branch named after the ticket, so parallel agents never take the same work. Use when picking up work ("what's next"), creating, claiming, updating or closing a ticket, or checking whether something was planned or decided before. Not for issues in a hosted tracker.
---

# Tickets

Tickets are Markdown files in a `tickets/` folder on the code branch. Who is
working on what is shown by branches: a ticket is taken while a branch named
after it exists on the remote. Only git is needed.

`<skill-dir>` is the folder holding this file.

## How it works

```
tickets/t109.md          open, in_progress and in_review tickets
tickets/closed/t101.md   closed, with a resolution and a reason
tickets/archive/         closed tickets moved out of the way
```

- **Each ticket names its branch** when it is created:
  `branch: t110-export-reports-csv`. Every agent uses exactly that name.
- **A ticket is claimed** while any branch starting with its id and a hyphen
  exists on the remote (`t110-...`).
- **Claiming** is creating that branch with a first commit that marks the
  ticket `in_progress`, and pushing it. If two agents claim at once, git
  accepts the first push and rejects the second, because their first commits
  differ.
- **Every pushed commit shows the work is alive.** A ticket branch with no
  push for 24 hours is stale.
- **Closing** is the last commit on the branch, so the ticket shows as closed
  on the main branch when the work is merged.
- **New tickets reach other agents when merged**, through a pull or merge
  request like any change. The user approves new work before agents pick it
  up.

## Rules

- Name a ticket branch exactly as the ticket's `branch` says.
- Never force-push a ticket branch.
- Never work on a ticket that has a branch you didn't create, unless the user
  says so.
- Read tickets from the remote's main branch (`origin/main` below; use the
  repo's own main branch name), not from your own branch, which can be out of
  date.

## Setup

Once per repo, when the user wants tickets: create `tickets/` with a first
ticket through a pull or merge request. Then suggest to the user:

- in the git host's settings, block force-pushes to branches matching `t*`,
  and delete branches after they are merged;
- adding a line to the project's `AGENTS.md` or `CLAUDE.md`: `Work is
  tracked with the kitted-tickets skill.`

## See the state

Fetch first, so the views below are current:

```bash
git fetch --prune origin
```

Open tickets on the main branch:

```bash
git grep -E '^(# |status:|priority:|blocked_by:|branch:)' origin/main -- 'tickets/t*.md'
```

Tickets being worked on, by whom, and when each branch was last pushed:

```bash
git for-each-ref --format='%(refname:lstrip=3)  %(authorname)  last push %(committerdate:relative)' 'refs/remotes/origin/t[0-9]*'
```

Stale ticket branches, with no push for 24 hours:

```bash
git for-each-ref --format='%(committerdate:unix) %(refname:lstrip=3)' 'refs/remotes/origin/t[0-9]*' | awk -v cutoff=$(( $(date +%s) - 86400 )) '$1 < cutoff {print $2}'
```

## Pick up work

1. Fetch, then look at the open tickets and the ticket branches.
2. Choose a ticket that is `open`, has no branch, and isn't blocked, by
   priority and then age. A ticket is blocked while any id in its
   `blocked_by` is still a file directly in `tickets/` on the main branch.
3. Read it, and the tickets and decision records it links to.
4. Check it is still free. No output means free:

   ```bash
   git ls-remote --heads origin 't110-*'
   ```

5. Claim it. Use the `branch` from the ticket, mark the ticket as yours, and
   push:

   ```bash
   git switch -c t110-export-reports-csv --no-track origin/main
   ```

   In `tickets/t110.md` set `status: in_progress`, `assignee: <your name>`
   and `claimed: <date -u +%F>`. Then:

   ```bash
   git commit -am "Claim t110 ($(od -An -N4 -tx1 /dev/urandom | tr -d ' \n'))"
   git push -u origin t110-export-reports-csv
   ```

   The random token in the message makes every claim commit unique. Without
   it, two agents sharing a git identity and claiming in the same second make
   identical commits, and the second push reports "Everything up-to-date"
   instead of failing, so both think they hold the ticket.

   If the push is rejected, another agent claimed it first. Go back to your
   previous branch, delete yours (`git branch -D t110-export-reports-csv`),
   and pick other work.

6. Do the work on that branch, and push every commit as you go.
7. When it's up for review, set `status: in_review` and `review: <link to the
   pull or merge request>`, and commit.
8. When the work is complete, close the ticket as the last commit on the
   branch (see "Close with a reason"). It shows as closed on the main branch
   once merged.

## Stopping early and stale branches

- **Stopping without finishing:** add a short note at the end of the ticket
  saying what is done and what is left, commit and push it, and tell the
  user. If nothing is worth keeping, release the ticket instead by deleting
  your branch: `git push origin --delete <branch>`.
- **A stale branch** (no push for 24 hours): tell the user which ticket, who,
  and when it was last pushed. Don't take it over. The user decides whether to
  delete the branch, which frees the ticket, or to have someone continue on it.

## Create a ticket

New work is checked against what is already planned and what was already
decided against.

1. Search history on the main branch with several wordings, since the same
   idea gets different names:

   ```bash
   git grep -i -l -E 'dark (mode|theme)' origin/main -- tickets docs/adr docs/decisions adr
   ```

   That covers open, closed and archived tickets and decision records. No
   output means no matches.
2. Read the matches.
   - Already open: add to that ticket instead.
   - Rejected before (closed as `wontfix`, or a decision against it): tell
     the user and quote the reason. Create it only if they still want it, and
     link the old one in `relates_to` or `decisions`.
   - Related but different: create it, with `relates_to`.
3. Take the next number. This prints the highest id so far:

   ```bash
   git ls-tree -r --name-only origin/main -- tickets | sed -nE 's#.*/t([0-9]+)\.md$#\1#p' | sort -n | tail -1
   ```

4. Copy `<skill-dir>/assets/ticket.md` to `tickets/t<number>.md` and fill it
   in: the id, a `branch` of the id plus a few words, a title stating the
   outcome, what and why, and at least one acceptance criterion an agent can
   check.
5. Commit it on the branch you are on, or on a new branch for a batch of
   tickets, and get it merged through a pull or merge request. If two new
   tickets took the same number, the second one conflicts when merged;
   renumber it.

## Ticket fields

- `id` is `t` and a number; the file is `tickets/<id>.md`.
- `status`: `open`, `in_progress`, `in_review` or `closed`.
- `priority`: 1 (highest) to 4; 3 by default. `type`: `task`, `bug`,
  `feature` or `chore`.
- Dates (`created`, `claimed`, `closed`) are UTC, from `date -u +%F`.
- Optional: `assignee`, `tags`, `blocked_by`, `parent`, `relates_to`,
  `decisions` (decision record numbers), `review`.
- Front matter is flat: `key: value`, lists inline as `[a, b]`, no comments.
- Links are stored on one side only. Find the other side by searching for the
  id: `git grep -l t110 origin/main -- tickets`.
- To group tickets, give them a shared tag or a `parent` ticket. Neither is
  required.

## Close with a reason

On the ticket's branch, move the ticket, then edit it, then commit:

```bash
mkdir -p tickets/closed
git mv tickets/t110.md tickets/closed/
```

In `tickets/closed/t110.md` set `status: closed`, `resolution` (`done`,
`wontfix`, `duplicate` or `superseded`) and `closed: <date -u +%F>`. Anything
but `done` also needs `reason`, and `duplicate` or `superseded` need
`by: <id>`. Then:

```bash
git add tickets
git commit -m "Close t110"
git push
```

The `git add` matters: `git mv` stages the file as it was before your edit.

The reason is what a later agent finds when the idea comes back, so write it
so they can act on it: "rate limits are enforced at the gateway, see decision
0004", not "not needed". If the decision will shape later work, suggest
recording it as a decision record and linking it in `decisions`.

Closing a ticket that was never claimed (a duplicate, or work that won't be
done) works the same way, on any branch, through a pull or merge request.

To reopen: `git mv tickets/closed/<id>.md tickets/`, set `status: open`,
remove `resolution`, `reason`, `by` and `closed`, add a last line
`Reopened <date>: <why>`, then `git add tickets` and commit.

When `tickets/closed/` gets long, move tickets closed more than 90 days ago to
`tickets/archive/` in one commit. Archived tickets still turn up in searches.
