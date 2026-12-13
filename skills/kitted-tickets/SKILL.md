---
name: kitted-tickets
description: Track work as Markdown tickets on a dedicated git branch that parallel agents share, using only git. Use when picking up work ("what's next"), creating, claiming, updating or closing a ticket, or checking whether something was planned or decided before. Not for issues in a hosted tracker.
---

# Tickets

Tickets are Markdown files on a `tickets` branch of the project's own repo.
Only git is needed, version 2.42 or newer. Run every command from the root of
the code checkout.

`<skill-dir>` is the folder holding this file.

## How it works

- The `tickets` branch is checked out at `.tickets/`, apart from the code, so
  the code branch and its files are never touched. `.tickets/` is hidden from
  `git status`.
- Pull before reading or changing tickets, and push straight after every
  change. Git refuses a push that is behind the remote; that refusal is what
  stops two agents claiming the same ticket.
- Layout on the branch:

  ```
  <id>.md           open, in_progress and in_review tickets
  closed/<id>.md    closed, with a resolution and a reason
  archive/<id>.md   closed tickets moved out of the way
  ```

## Rules

These keep parallel agents from destroying each other's work:

- Never force-push the `tickets` branch.
- Never resolve a conflict in a ticket file. A conflict means another agent
  changed that ticket first, and their change wins (see "Save").
- Sync before editing a ticket, and save each change straight away.
- Never commit ticket files to the code branch.

## Set up

### Once per repo

`git ls-remote --exit-code --heads origin tickets` exits with 2 when there is
no `tickets` branch yet. Create it only when the user wants tickets:

```bash
git worktree add --orphan -b tickets .tickets
printf '# Tickets\n\nManaged with the kitted-tickets skill.\n' > .tickets/README.md
git -C .tickets add README.md
git -C .tickets commit -m "Start tickets"
git -C .tickets push origin tickets
git -C .tickets switch --detach
git branch -D tickets
echo /.tickets/ >> "$(git rev-parse --git-common-dir)/info/exclude"
```

Then ask the user to protect the `tickets` branch against force-pushes and
deletion in the git host's branch protection settings. Agents can ignore
instructions; they can't get past that. Also suggest adding a line to the
project's `AGENTS.md` or `CLAUDE.md`: `Work is tracked with the kitted-tickets
skill.`

### Once per clone or worktree

```bash
git fetch origin +refs/heads/tickets:refs/remotes/origin/tickets
git worktree add --detach .tickets origin/tickets
grep -qx /.tickets/ "$(git rev-parse --git-common-dir)/info/exclude" || echo /.tickets/ >> "$(git rev-parse --git-common-dir)/info/exclude"
```

The checkout is detached so that several worktrees of one clone can each have
their own `.tickets/`.

## Sync

Before reading or changing tickets:

```bash
git fetch origin +refs/heads/tickets:refs/remotes/origin/tickets &&
  git -C .tickets rebase origin/tickets
```

If the rebase refuses because of unsaved changes, save them first.

## Save

Straight after each change, one change per commit. The commands are chained
with `&&` so that nothing runs after a step fails:

```bash
git -C .tickets add -A &&
  git -C .tickets commit -m "Claim t-3f9a" &&
  git -C .tickets push origin HEAD:tickets
```

If the push is rejected, another agent pushed first. Replay your change on
theirs and push again:

```bash
git fetch origin +refs/heads/tickets:refs/remotes/origin/tickets &&
  git -C .tickets rebase origin/tickets &&
  git -C .tickets push origin HEAD:tickets
```

Without the `&&`, a push after a failed rebase reports "Everything
up-to-date", which looks like success but saved nothing.

If that rebase stops with a conflict, the other agent changed the same ticket,
and their change wins. Undo yours, keeping a record of it:

```bash
git -C .tickets rebase --abort &&
  git -C .tickets diff origin/tickets...HEAD &&
  git -C .tickets reset --hard origin/tickets
```

Tell the user what was lost (the diff), re-read the ticket, and redo the
change only if it still makes sense. If it was a claim, pick other work.

## Ticket files

Copy `<skill-dir>/assets/ticket.md` to `.tickets/<id>.md`.

- **id:** `t-` and four random hex digits. Check it isn't taken:

  ```bash
  id="t-$(printf '%04x' "$RANDOM")"; ls .tickets/"$id".md .tickets/*/"$id".md 2>/dev/null || echo "$id is free"
  ```

- **Front matter** is flat: `key: value`, with lists written inline as
  `[a, b]`. No comments in it.
- **status:** `open`, `in_progress`, `in_review` or `closed`.
- **priority:** 1 (highest) to 4; 3 by default. **type:** `task`, `bug`,
  `feature` or `chore`.
- **Dates** (`created`, `claimed`, `closed`) are UTC, from `date -u +%F`, so
  agents on different machines agree.
- **Optional:** `assignee`, `tags`, `blocked_by`, `parent`, `relates_to`,
  `decisions` (decision record numbers), and `review` (a link to the pull or
  merge request).
- **Links are stored on one side only** (`blocked_by`, `parent`,
  `relates_to`). Find the other side by searching for the id:
  `grep -rl t-3f9a .tickets`.
- To group tickets, give them a shared tag or a `parent` ticket. Neither is
  required.

## Pick up work

1. Sync.
2. Get an overview of the open tickets:

   ```bash
   grep -E '^(# |status:|priority:|assignee:|blocked_by:)' .tickets/t-*.md
   ```

   Take your own `in_progress` tickets first, then `open` ones that aren't
   blocked, by priority and then age. A ticket is blocked while any id in its
   `blocked_by` is still a file directly in `.tickets/`.
3. Read the ticket and the tickets and decision records it links to.
4. Claim it: set `status: in_progress`, `assignee: <your name>` and
   `claimed: <UTC date>`, then save with the message `Claim <id>`. Never take
   over a ticket someone else holds unless the user says so.
5. Do the work.
6. When it's up for review: set `status: in_review` and `review: <link>`,
   then save. It stays yours.
7. When it's merged, or done if there's no review: close it (below).
8. Stopping without finishing: set `status: open`, remove `assignee` and
   `claimed`, then save.

## Create a ticket

New work is checked against what is already planned and what was already
decided against.

1. Search history with several wordings, since the same idea gets different
   names:

   ```bash
   grep -ril -E 'dark (mode|theme)' .tickets docs/adr docs/decisions adr 2>/dev/null
   ```

   That covers open, closed and archived tickets and decision records. No
   output means no matches.
2. Read the matches.
   - Already open: add to that ticket instead.
   - Rejected before (closed as `wontfix`, or a decision against it): tell
     the user and quote the reason. Create it only if they still want it, and
     link the old one in `relates_to` or `decisions`.
   - Related but different: create it, with `relates_to`.
3. Sync, pick an id, copy the template, and fill it in: a title stating the
   outcome, what and why, and at least one acceptance criterion an agent can
   check. Save with the message `New <id>: <title>`.

## Close with a reason

Set `status: closed`, `resolution` (`done`, `wontfix`, `duplicate` or
`superseded`) and `closed: <UTC date>`. Anything but `done` also needs
`reason`, and `duplicate` or `superseded` need `by: <id>`. Then move it:

```bash
mkdir -p .tickets/closed
git -C .tickets mv <id>.md closed/
```

Save with the message `Close <id> as <resolution>`.

The reason is what a later agent finds when the idea comes back, so write it
so they can act on it: "rate limits are enforced at the gateway, see decision
0004", not "not needed". If the decision will shape later work, suggest
recording it as a decision record and linking it in `decisions`.

To reopen: `git -C .tickets mv closed/<id>.md .`, set `status: open`, remove
`resolution`, `reason`, `by` and `closed`, and add a last line
`Reopened <UTC date>: <why>`. Save.

When `closed/` gets long, move tickets closed more than 90 days ago to
`archive/` in one commit. Archived tickets still turn up in searches.
