---
name: kitted-tickets
version: "0.1.0"
description: "Use when the project keeps tickets with the tickets CLI (.kitted/tickets.yml or .kitted/tickets/), or the user says 'what should I work on', 'pick up the next ticket', 'make a ticket', 'track this locally', 'close this ticket', or 'was this decided before'. Finds ready work, claims it, checks history and planned work before creating a ticket, and closes tickets with a recorded reason, using a small CLI whose output stays one line per ticket. Don't use for GitHub or GitLab issues (use kitted-write-issue)."

source:
  type: gt
---

# Tickets

Tickets are Markdown files kept in git, so they need no forge API or token, and every command prints one line per ticket with capped output. The script does the mechanical work: files, git, links, checks. You decide what to write and when.

`<skill-dir>` is the directory that contains this SKILL.md. Use the base directory the skill launch reports; do not search for it. Below, `tickets` means `python3 <skill-dir>/scripts/tickets.py`. It needs Python 3.9+ and git.

## Where tickets live

**Tickets branch (for parallel agents).** `.kitted/tickets.yml` names a branch, usually `tickets`. Tickets live on that branch, not with the code. Every change fetches the branch, applies the change, commits, and pushes. If another agent pushed first, the CLI re-runs the change against the new state, so a ticket claimed in the meantime is refused rather than double-claimed. Reads fetch at most every 30 seconds. The CLI keeps its own hidden checkout of the branch, so your working tree never changes.

**In the code branch (one agent at a time).** Without `.kitted/tickets.yml`, tickets live in `.kitted/tickets/` and are committed with the code that changes them.

Both modes use the same layout and commands:

```text
<id>.md                            open, in_progress and in_review tickets
closed/<id>.md                     closed: done, wontfix, duplicate, superseded
archive/<id>.md                    closed tickets older than 90 days (tickets archive)
docs/adr/NNNN-*.md (code branch)   decisions, written with kitted-write-adr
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

Links are stored on one side only: `blocked_by`, `parent`, `relates_to`, `supersedes`, `decisions`. `tickets show` computes the other side (what this blocks, its children, which tickets and ADRs mention it, and code commits whose message names it). Never add a reverse link by hand.

## Set up

Do this once per project, when the user asks for tickets and none exist.

- Tickets branch: `tickets init --branch tickets`. It writes `.kitted/tickets.yml` and creates the branch on the remote. Commit `.kitted/tickets.yml` on the main branch. Copy the close-on-merge job for the platform ([platform detection](../kitted-project-resources/references/platform.md)): `assets/github-close-tickets.yml` to `.github/workflows/close-tickets.yml`, or the job in `assets/gitlab-close-tickets.yml` into `.gitlab-ci.yml` with the variables it lists. Agents and CI must be able to push to the tickets branch; keep main protected.
- In the code branch: `tickets init`, then commit `.kitted/tickets/`.

Then add one line to the project's `AGENTS.md` or `CLAUDE.md`: `Tickets are managed with the kitted-tickets skill (tickets next for work, tickets search --history before creating).`

## Pick up work

1. `tickets next`: tickets in progress, then up to 5 ready ones (open, unblocked, unclaimed) by priority.
2. `tickets show <id>`: the ticket plus its computed links. Read the linked tickets and ADRs that bear on the work before starting.
3. `tickets claim <id>`: marks it in_progress under your name (`--as NAME`, or `KITTED_AGENT`, or git `user.name`). A claim is a lease: after 120 minutes (`KITTED_LEASE_MINUTES`) without renewal, another agent may take it. Claiming again renews it. Never use `--force` on another agent's claim without the user's say-so.
4. Work. Record progress with `tickets edit <id> --note "..."` and tick criteria with `--check N`.
5. Commit with a trailer naming the ticket: `Refs: t-3f9a` on work in progress, `Fixes: t-3f9a` on the commit that finishes it.
6. Finish:
   - Tickets branch: when you open the PR/MR, run `tickets review <id> --link <url>`. A ticket in review keeps its owner and is not offered by `next`. The CI job closes it when a commit with `Fixes: <id>` reaches main. With squash merges, check that the trailer is in the squash commit message.
   - Code branch: `tickets close <id>` in the same commit as the work.
7. Stopping without finishing: `tickets release <id>`.

If a write fails with "cannot fetch", the remote is unreachable and nothing was saved. Tell the user; do not edit ticket files by hand to work around it.

## Create a ticket

Before creating, check whether the work was already planned or already decided against:

1. `tickets search <key terms> --history`. This covers open, closed, and archived tickets and the ADRs. One line per hit, with the closing reason for closed ones.
2. `tickets create "<title>" -d "<what and why>" --ac "<criterion>" ...`. If similar tickets or ADRs exist, create prints them and exits with code 2 without creating anything.
   - Same work already open: add to that ticket instead (`tickets edit <id> --note`).
   - Rejected before (`closed:wontfix`, or an ADR against it): tell the user and quote the reason. Create only if they still want it, with `--relates-to` the old ticket or `--decision NNNN`.
   - Related but distinct: rerun with `--force --relates-to <id>`.
3. Add structure as flags or afterwards: `--blocked-by`, `--parent`, `-p 1-4` (1 is highest), `-t task|bug|feature|chore`, `--tags`. Later: `tickets link <id> <field> <target>` (refuses cycles), `tickets set <id> priority=1`, `tickets edit <id> --title/-d/--ac`.

Write the title as the outcome, and give every ticket at least one acceptance criterion an agent can check.

## Close with a reason

`tickets close <id> --resolution done|wontfix|duplicate|superseded --reason "..." [--by <id>]`

A reason is required for anything but `done`, and `--by` for duplicate and superseded. The reason is the decision record future agents find through `search --history`, so name the actual reason ("rate limits enforced at the gateway, see adr-0004"), not "not needed". If the decision will constrain future work beyond this ticket, also write an ADR with `/kitted-write-adr` and link it with `tickets link <id> decisions <NNNN>`.

`tickets reopen <id> --reason "..."` brings a closed or archived ticket back.

## Rules

- Change tickets only through the CLI, including descriptions and criteria (`tickets edit`). On a tickets branch, hand edits are discarded at the next sync; in either mode the CLI keeps files, folders and links consistent. Never run git commands on the tickets branch yourself.
- Ask narrow questions: `tickets next`, `tickets ls --status in_progress`, `tickets search <terms>`. Use `tickets ls --all` only when the user wants the whole backlog.
- Search before reading. Open a ticket with `tickets show` only when its one-line summary looks relevant. Do not `cat` or `grep` the ticket files.
- Run `tickets archive` when `closed/` grows past roughly a hundred tickets. Archived tickets stay searchable with `--history`.
- `tickets check` reports broken links, cycles, duplicate ids, files in the wrong folder, and non-done closes without a reason, and exits 1 if it finds any.

## Common mistakes

| Mistake | Fix |
| --- | --- |
| Creating a ticket without `search --history` | Rejected ideas come back. Search first, and quote any earlier `wontfix` reason to the user. |
| `--force` straight away when create lists matches | Read the matches with `tickets show` first. |
| Editing a ticket file or running git on the tickets branch | Use `tickets edit`, `link`, `set`; the CLI commits and pushes. |
| Writing `blocks:` on the blocking ticket | Store `blocked_by` on the waiting ticket only; `tickets show` computes `Blocks`. |
| Closing a tickets-branch ticket yourself when opening the PR | Use `tickets review`; the merge's `Fixes:` trailer closes it. |
| Closing as wontfix with "not needed" | State the reason a future agent can act on, and link the ADR if there is one. |
| Leaving a claim when you stop | `tickets release <id>`, so the next agent does not wait for the lease to run out. |
