---
name: kitted-tickets
version: "0.1.0"
description: "Use when the project keeps tickets as files in .kitted/tickets/, or the user says 'what should I work on', 'pick up the next ticket', 'make a ticket', 'track this locally', 'close this ticket', or 'was this decided before'. Finds ready work, claims it, checks history and planned work before creating a ticket, and closes tickets with a recorded reason, using a small CLI whose output stays one line per ticket. Don't use for GitHub or GitLab issues (use kitted-write-issue)."

source:
  type: gt
---

# Tickets

Tickets are Markdown files in the repo, so they travel with the code and need no API token. Every command prints one line per ticket and caps its output, so the backlog costs tokens only when you ask for it.

`<skill-dir>` is the directory that contains this SKILL.md. Use the base directory the skill launch reports; do not search for it. Below, `tickets` means `python3 <skill-dir>/scripts/tickets.py`. It needs Python 3.9+ and nothing else.

## Layout

```text
.kitted/tickets/<id>.md          open and in_progress tickets
.kitted/tickets/closed/<id>.md   closed: done, wontfix, duplicate, superseded
.kitted/tickets/archive/<id>.md  closed tickets older than 90 days (tickets archive)
docs/adr/NNNN-*.md               decisions, written with kitted-write-adr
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

Per-agent token bucket, configurable in runner.yaml.

## Acceptance criteria

- [ ] Token bucket per agent
- [ ] 429-style error surfaced to the orchestrator
```

Links are stored on one side only: `blocked_by`, `parent`, `relates_to`, `supersedes`, `decisions`. `tickets show` computes the other side (what this blocks, its children, which tickets and ADRs mention it, and commits whose message names it). Never add a reverse link by hand.

If `.kitted/tickets/` does not exist, run `tickets init` and commit the folders. To make other agents find the tickets, the project's `AGENTS.md` or `CLAUDE.md` needs one line: `Tickets live in .kitted/tickets/; use the kitted-tickets skill (tickets search to check history, tickets next for work).`

## Pick up work

1. `tickets next`: tickets already in progress, then up to 5 ready ones (open, unblocked, unclaimed) by priority.
2. `tickets show <id>`: the ticket plus its computed links. Read the linked tickets and ADRs that bear on the work before starting.
3. `tickets claim <id>`: marks it in_progress under your name (`--as NAME`, or `KITTED_AGENT`, or git `user.name`). A claim is a lease: after 120 minutes (`KITTED_LEASE_MINUTES`) without renewal, another agent may take it. Claiming again renews it. Never use `--force` on another agent's live claim without the user's say-so.
4. Reference the ticket in each commit with a trailer, `Refs: t-3f9a`, or `Fixes: t-3f9a` on the commit that finishes it.
5. Done: `tickets close <id>`. It moves the file to `closed/` and lists tickets that are now unblocked. If you stop without finishing, `tickets release <id>`.

## Create a ticket

Before creating, check whether the work was already planned or already decided against:

1. `tickets search <key terms> --history`. This covers open, closed, and archived tickets and the ADRs. One line per hit, with the closing reason for closed ones.
2. `tickets create "<title>" -d "<what and why>" --ac "<criterion>" ...`. If similar tickets or ADRs exist, create prints them and exits with code 2 without creating anything.
   - Same work already open: add to that ticket instead.
   - Rejected before (`closed:wontfix`, or an ADR against it): tell the user and quote the reason. Create only if they still want it, with `--relates-to` the old ticket or `--decision NNNN`.
   - Related but distinct: rerun with `--force --relates-to <id>`.
3. Add structure as flags or afterwards: `--blocked-by`, `--parent`, `-p 1-4` (1 is highest), `-t task|bug|feature|chore`, `--tags`. For later changes: `tickets link <id> <field> <target>` (refuses cycles) and `tickets set <id> priority=1 title=...`.

Write the title as the outcome, and give every ticket at least one acceptance criterion an agent can check.

## Close with a reason

`tickets close <id> --resolution done|wontfix|duplicate|superseded --reason "..." [--by <id>]`

A reason is required for anything but `done`, and `--by` for duplicate and superseded. The reason is the decision record future agents find through `search --history`, so name the actual reason ("rate limits enforced at the gateway, see adr-0004"), not "not needed". If the decision will constrain future work beyond this ticket, also write an ADR with `/kitted-write-adr` and link it with `tickets link <id> decisions <NNNN>`.

`tickets reopen <id> --reason "..."` brings a closed or archived ticket back.

## Keep it cheap

- Ask narrow questions: `tickets next`, `tickets ls --status in_progress`, `tickets search <terms>`. Use `tickets ls --all` only when the user wants the whole backlog.
- Search before reading. Open a ticket with `tickets show` only when its one-line summary looks relevant.
- Do not `cat` or `grep -rn` the `.kitted/tickets/` folder; `tickets search` returns the same hits as one line per ticket. To edit a ticket's description or criteria, edit its file directly; use the CLI for status, claims, and links so the file moves and checks stay consistent.
- Run `tickets archive` when `closed/` grows past roughly a hundred tickets. Archived tickets stay searchable with `--history`.

## Check

`tickets check` reports broken links, cycles, duplicate ids, files in the wrong folder, and non-done closes without a reason. It exits 1 when it finds problems, so it can run in CI. Run it before committing ticket changes.

## Common mistakes

| Mistake | Fix |
| --- | --- |
| Creating a ticket without `search --history` | Rejected ideas come back. Search first, and quote any earlier `wontfix` reason to the user. |
| `--force` straight away when create lists matches | Read the matches with `tickets show` first. |
| Writing `blocks:` on the blocking ticket | Store `blocked_by` on the waiting ticket only; `tickets show` computes `Blocks`. |
| Closing as wontfix with "not needed" | State the reason a future agent can act on, and link the ADR if there is one. |
| Leaving a claim when you stop | `tickets release <id>`, so the next agent does not wait for the lease to run out. |
