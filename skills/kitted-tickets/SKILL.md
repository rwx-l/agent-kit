---
name: kitted-tickets
description: Track work as Markdown tickets on a dedicated git branch, shared by parallel agents. Use when picking up work ("what's next"), creating, claiming, updating or closing a ticket or local issue, or asking whether something was planned or decided before. Not for GitHub or GitLab issues.
---

# Tickets

Tickets are Markdown files on a `tickets` branch in the project's own repo.
No tracker, API or token. A small script does the git work; you decide what
to write.

`tickets` below means `uv run <skill-dir>/scripts/tickets.py`, where
`<skill-dir>` is the folder holding this file. It needs git and uv 0.13.2 or
newer (uv installs Python 3.15 if it is missing), and works from anywhere in
the repo. Never run it with `python3` directly.

## How it works

- Tickets live on the `tickets` branch of `origin`, never with the code.
  The script keeps a checkout of that branch at `.tickets/` (hidden from
  `git status`), so your code branch and working tree are never touched.
- Every change is committed and pushed straight away. Reads pull first.
  Agents working in parallel always see each other's claims.
- If another agent changed the same ticket first, your change is **not
  saved**: the script exits 3, resets `.tickets/` to the remote and prints
  the change you lost. Re-read, then decide whether it still applies.
- Never run git in `.tickets/` yourself. Use the script.

Layout on the branch:

```
<id>.md           open, in_progress and in_review tickets
closed/<id>.md    closed, with a resolution and a reason
archive/<id>.md   closed tickets moved out of the way by `tickets archive`
```

A ticket:

```markdown
---
id: t-3f9a
status: open
priority: 2
type: task
tags: [runner]
blocked_by: [t-88e1]
decisions: [0004]
created: 2026-12-13
---
# Add rate limiting to agent runner

Per-agent token bucket, configurable in runner.toml.

## Acceptance criteria

- [ ] Token bucket per agent
- [ ] Orchestrator sees a clear "rate limited" error
```

Front matter is flat: `key: value` and inline lists `[a, b]`. Priority 1 is
highest, 3 is the default. Links are stored on one side only (`blocked_by`,
`parent`, `relates_to`, `decisions`); `tickets show` works out the other
side. Never add a reverse link by hand.

## Set up

Once per repo, when the user wants tickets and `tickets ls` says there is no
`tickets` branch: run `tickets init`. In every other clone, the first command
creates `.tickets/` on its own.

Then add one line to the project's `AGENTS.md` or `CLAUDE.md`:
`Work is tracked with the kitted-tickets skill.`

## Pick up work

1. `tickets next`: your claimed tickets, then up to 5 ready ones (open,
   unblocked) by priority.
2. `tickets show <id>`: the ticket, what it blocks, its children and which
   tickets mention it. Read linked tickets and decisions that bear on the
   work before starting.
3. `tickets claim <id>`: in_progress under your name (`--as NAME`,
   `TICKETS_AGENT`, or git `user.name`). It refuses tickets someone else
   holds. Never `--force` over another agent's claim unless the user says so.
4. Work. Commit code with a `Refs: t-3f9a` trailer so the ticket can be traced
   from history.
5. When the PR is open: `tickets set <id> status=in_review pr=<url>`. It stays
   yours and drops out of `next`.
6. When the work is merged (or, with no PR, done):
   `tickets close <id>`.
7. Stopping without finishing: `tickets set <id> status=open` (this also
   clears the claim).

## Create a ticket

New work must be checked against what is already planned and what was
already decided against.

1. `tickets search <key terms> --history`: open, closed and archived
   tickets, plus decision records in `docs/adr/`, `docs/decisions/` or
   `adr/`. Closed tickets show their resolution and reason.
2. `tickets new "<title>" -d "<what and why>" --ac "<criterion>" ...`
   runs the same check. If it finds related tickets or decisions it prints
   them, exits 2 and creates nothing.
   - Already open: add to that ticket instead.
   - Rejected before (`closed:wontfix`, or a decision against it): tell the
     user and quote the reason. Create only if they still want it, with
     `--relates-to <old-id>` or `--decision <NNNN>`.
   - Related but different: `--force --relates-to <id>`.
3. Optional: `-p 1-4`, `-t task|bug|feature|chore`, `--tags`,
   `--blocked-by`, `--parent`.

Write the title as the outcome ("Reports export to CSV"), and give every
ticket at least one acceptance criterion an agent can check.

## Change a ticket

- Fields: `tickets set <id> key=value ...` (empty value removes the key;
  lists as `blocked_by=t-1,t-2`).
- Description, criteria, notes: `tickets show <id>` (pulls first), edit
  `.tickets/<id>.md`, then `tickets save -m "<what changed>"` straight away.
  Tick criteria as you meet them. Keep notes short: what was done, what is
  left, what was learned.

## Close with a reason

`tickets close <id> [done|wontfix|duplicate|superseded] --reason "..." [--by <id>]`

`done` is the default. Anything else needs `--reason`, and duplicate or
superseded also need `--by`. The reason is what future agents find when the
idea comes back, so state it so they can act on it: "rate limits are enforced
at the gateway, see adr 0004", not "not needed". If the decision will
constrain later work beyond this ticket, suggest recording it as a decision
record and link it with `tickets set <id> decisions=0004`.

`tickets reopen <id> --reason "..."` brings a closed or archived ticket back.

## Keep it cheap

- Ask narrow questions: `next`, `ls --status in_progress`, `ls --tag x`,
  `search <terms>`. Output is one line per ticket and capped at 20; use
  `ls --all` only when the user wants the whole backlog.
- Open a ticket with `show` only when its one-line summary looks relevant.
  Don't `cat` or grep `.tickets/`.
- Run `tickets archive` when `closed/` gets long (it moves tickets closed
  over 90 days ago). Archived tickets stay in `search --history`.

## When it fails

- Exit 3 (someone changed it first): re-read with `show`, then redo the
  change if it still makes sense. For a claim, pick other work.
- "cannot fetch" or "cannot reach": the remote is down and nothing was saved.
  Tell the user. Don't work around it by editing files or running git.
- "unsaved edits in .tickets/": you edited a file without saving. Run
  `tickets save -m "..."`.
