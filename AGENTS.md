# Working on agent-kit

agent-kit is a repo of skills: folders under `skills/`, each with a
`SKILL.md`, installed into other projects with `npx skills`. Follow these
rules when writing or changing a skill.

## What a skill is

- A skill is instructions an agent follows. Everything in it is copied into
  every project that installs it, so every line must be worth reading there.
- Bundle a script only if it is small, keeps no state, and is useless outside
  the skill. A bigger tool lives in its own repo, and the skill says how to
  install and use it.
- Settings files a skill tells agents to copy or pass to a tool go in the
  skill's `assets/` folder.

## Where a rule belongs

Some skills form a family: a core skill with rules for a whole area, plus
specialised skills for particular setups (for example, Python in general,
Python projects, Python scripts).

- Before adding a rule to a specialised skill, ask whether it holds for every
  sibling too. If it does, it goes in the core skill. Only guidance that
  depends on one setup belongs in a specialised skill.
- When reviewing a specialised skill, ask the same of each rule already in
  it: would a sibling need it as well?

## Dependencies between skills

- A specialised skill may refer to its core skill by name. The core never
  names its specialised skills, and siblings never refer to each other.
- Any other skill stands alone and must work when installed by itself.

## Splitting

Split by context, not by size; there is no line limit. When one skill serves
two contexts with different setups or defaults, split it.

## Name and description

- `name` in the front matter matches the folder name and starts with
  `kitted-`.
- The description says what the skill does and when to use it, in terms
  that set it apart from its siblings, so they don't compete for the same
  requests.

## Wording

- Neutral about git hosts: no GitHub- or GitLab-specific terms. Write "pull
  or merge request" and "the git host's branch protection".
- Plain words, short sentences, rules an agent can act on. Say why when the
  reason isn't obvious.

## Check before committing

- Run every command the skill tells agents to run, exactly as written, and
  check every fact it states: tool versions, defaults, what a linter
  catches. Don't rely on memory; claims in this repo have changed once tested.
- If the skill bundles a script, its tests pass and it meets this repo's
  Python rules.
- Commit following `skills/kitted-commits/SKILL.md`.
