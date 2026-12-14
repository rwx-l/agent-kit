---
name: kitted-tickets
description: Track work as Markdown tickets in the project's own repo, claimed by pushing a branch named after the ticket, so parallel agents never take the same work. Use when picking up work ("what's next"), breaking a feature into tickets, creating, claiming, updating or closing a ticket, or checking whether something was planned or decided before. Not for issues in a hosted tracker.
---

# Tickets

Tickets are Markdown files in a `tickets/` folder on the code branch. Who is
working on what is shown by branches: a ticket is taken while a branch named
after it exists on the remote. Only git is needed.

`<skill-dir>` is the folder holding this file.

## How it works

```
tickets/t109.md          tickets not yet done
tickets/closed/t101.md   closed, with a resolution and a reason
```

- **Each ticket names its branch** when it is created:
  `branch: t110-export-reports-csv`. Every agent uses exactly that name.
- **A ticket's state is where it is.** In `tickets/` with no branch: free.
  With a branch starting with its id and a hyphen on the remote (`t110-...`):
  claimed. In `tickets/closed/`: done. There is no status field to keep in
  step.
- **Claiming** is creating that branch with an empty first commit and
  pushing it. If two agents claim at once, git accepts the first push and
  rejects the second, because their first commits differ.
- **Closing** is the last commit on the branch, so the ticket shows as closed
  on the main branch when the work is merged.
- **New tickets reach other agents when merged**, through a pull or merge
  request like any change. The user approves new work before agents pick it
  up.

## Rules

- Name a ticket branch exactly as the ticket's `branch` says.
- Never force-push a ticket branch.
- Never work on a ticket another agent holds, unless the user says so.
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

Tickets not yet done, on the main branch:

```bash
git grep -E '^(# |priority:|relates_to:|branch:)' origin/main -- 'tickets/t*.md'
```

Tickets being worked on, by whom, and when each branch was last pushed:

```bash
git for-each-ref --format='%(refname:lstrip=3)  %(authorname)  last push %(committerdate:relative)' 'refs/remotes/origin/t[0-9]*'
```

## Pick up work

1. Fetch, then look at the open tickets and the ticket branches.
2. Choose a ticket that has no branch: highest priority first, then the
   lowest number, which is the oldest.
3. Read it, and the tickets and decision records it links to. If it needs
   work from a linked ticket that is still open (its file is still directly
   in `tickets/` on the main branch), leave it and choose another. If it
   has a "Needs from user" line, ask the user for that before claiming.
4. Check it is still free. No output means free:

   ```bash
   git ls-remote --heads origin 't110-*'
   ```

5. Claim it, using the `branch` from the ticket:

   ```bash
   git switch -c t110-export-reports-csv --no-track origin/main
   git commit --allow-empty -m "Claim t110 ($(od -An -N4 -tx1 /dev/urandom | tr -d ' \n'))"
   git push -u origin t110-export-reports-csv
   ```

   The claim commit changes no files. The random token in its message makes
   every claim commit unique. Without it, two agents sharing a git identity
   and claiming in the same second make identical commits, and the second push reports "Everything up-to-date"
   instead of failing, so both think they hold the ticket.

   If the push is rejected, another agent claimed it first. Go back to your
   previous branch, delete yours (`git branch -D t110-export-reports-csv`),
   and pick other work.

6. Do the work on that branch, and push every commit as you go.
7. When the acceptance criteria and the "Definition of done" are met, tick
   the criteria and close the ticket as the last commit on the branch (see
   "Close with a reason"). It shows as closed on the main branch once
   merged.

## Definition of done

Every ticket's work includes, without the ticket saying so:

- tests for the new behaviour;
- updates to any docs the change makes wrong;
- any CI changes it needs, with CI passing;
- local development still working, including a way to run the feature
  without real credentials when it needs them.

Tests and docs go in the same pull or merge request as the change, not in
later tickets, which leave untested or wrongly documented code on the main
branch meanwhile. They become tickets of their own only when the work stands
apart from any feature, such as setting up CI or a test harness.

A project's `AGENTS.md` or `CLAUDE.md` can add to or change this list.

## Create a ticket

New work is checked against what is already planned and what was already
decided against.

1. Search history on the main branch with several wordings, since the same
   idea gets different names:

   ```bash
   git grep -i -l -E 'dark (mode|theme)' origin/main -- tickets docs/adr docs/decisions adr
   ```

   That covers open and closed tickets and decision records. No output
   means no matches.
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
   in as "Write a good ticket" says, with a `branch` of the id plus a few
   words.
5. Commit it on the branch you are on, or on a new branch for a batch of
   tickets, and get it merged through a pull or merge request. If two new
   tickets took the same number, the second one conflicts when merged;
   renumber it.

## Write a good ticket

The ticket is all the next agent gets; the conversation that produced it is
gone. Write it so an agent with no other context can finish the work, and
another can check it is done.

- **Title:** the outcome, stated as done: "Reports export to CSV".
- **Why**, in a few sentences, and any decision the user made while the
  ticket was written ("not streaming: files stay under 10 MB"). Otherwise the
  next agent proposes the rejected idea again.
- **Where to look:** the files or modules involved. No line numbers, which go
  stale, and no step-by-step plan: the agent doing the work plans it.
- **Acceptance criteria an agent can check:** a command or something it can
  observe ("`app export --csv` writes a header row"), not "works well" or "is
  fast". Name only checks particular to this ticket; tests, docs and CI are
  covered by "Definition of done".
- **Out of scope:** what not to touch or add. Agents left alone tend to widen
  the work. Ideas for later go here too, not into new tickets, so a later
  history search finds them.
- **Needs from user:** anything only the user can provide, such as
  credentials, an account or a decision. Leave the line out when there is
  none.
- **Size:** one agent session and one pull or merge request a person can
  review. If the title needs "and", or the criteria cover unrelated parts of
  the system, split it.

Before committing, ask: could an agent start this without asking a question?
If not, add what is missing.

## Break down a feature

When the user asks for a feature, turn it into a few tickets that can be
merged one by one, so work ships early and often.

1. Search history for the feature as in "Create a ticket".
2. Split it into end-to-end slices, not layers. The first ticket is the
   smallest version that works and can be merged. Each later ticket adds to
   it. Splitting by layer (schema, then backend, then UI) ships nothing
   until the last ticket is done.
3. Make later tickets depend on the first one, not on each other, where you
   can. A chain lets only one agent work at a time; a fan-out lets several
   work once the first is merged.
4. Create tickets only for work to be done soon. Ideas for later go in the
   first ticket's "Out of scope".
5. Link every later ticket to the first with `relates_to` and say what it
   needs in its description. Give the first ticket the highest priority of
   the batch.
6. Show the user the breakdown before writing files, as a table: number,
   title, priority, needs, tags. Write the tickets once they agree. If they
   are not there to ask, write them; the pull or merge request is then
   their review.
7. Write each ticket as in "Create a ticket", taking numbers in order, and
   commit the batch on one new branch.

**Example only, not a template.** Take the slices from the feature and the
code in front of you, not from this list. For "implement Google SSO", one
possible split:

| Ticket | Title | Needs |
| --- | --- | --- |
| t120 | Existing users can sign in with Google | – |
| t121 | New users can sign up with Google | t120 |
| t122 | Failed Google sign-ins show a clear error | t120 |
| t123 | Admins can require Google sign-in | t120 |

## Ticket fields

- `id` is `t` and a number; the file is `tickets/<id>.md`.
- `priority`: 1 (highest) to 4; 3 by default.
- No dates: git records when a ticket was created, claimed and closed, in the
  commits that did it.
- Optional:
  - `tags`: the parts of the system the ticket touches, such as `billing`,
    `api` or `cli`, so related tickets can be found together. Not the kind
    of work (`bug`, `feature`), not one feature's name (`google-sso`; link
    those tickets with `relates_to`), and not decision records.

    Reuse tags already in use. This lists them, most used first:

    ```bash
    git grep -h '^tags:' origin/main -- tickets | sed -E 's/^tags: *\[(.*)\]/\1/' | tr ',' '\n' | tr -d ' ' | grep . | sort | uniq -c | sort -rn
    ```

    Add a new tag only if none fits and it names a lasting part of the
    system that later tickets will also touch. A few tags used often find
    more than many used once.
  - `relates_to`: related tickets, including any that must be done first;
    say which in the description ("needs t109 first").
  - `decisions`: decision records the ticket follows from or affects.
- Front matter is flat: `key: value`, lists inline as `[a, b]`, no comments.
- Links are stored on one side only. Find the other side by searching for the
  id: `git grep -l t110 origin/main -- tickets`.

## Close with a reason

On the ticket's branch, move the ticket, then edit it, then commit:

```bash
mkdir -p tickets/closed
git mv tickets/t110.md tickets/closed/
```

In `tickets/closed/t110.md` set `resolution` (`done`, `wontfix`, `duplicate`
or `superseded`). Anything but `done` also needs `reason`, and `duplicate` or
`superseded` need `by: <id>`. Then:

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

To reopen: `git mv tickets/closed/<id>.md tickets/`, remove `resolution`,
`reason` and `by`, add a last line `Reopened: <why>`, then
`git add tickets` and commit.
