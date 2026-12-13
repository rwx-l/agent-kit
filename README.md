# agent-kit

Agent skills, installable with the [skills CLI](https://github.com/vercel-labs/skills).

## Install

```bash
# Pick skills and agents interactively (installs into the current project)
npx skills add rwx-l/agent-kit

# See what's available
npx skills add rwx-l/agent-kit --list

# Install one skill for Claude Code, globally
npx skills add rwx-l/agent-kit --skill <name> -a claude-code -g
```

## Layout

Each skill is its own folder under `skills/` with a `SKILL.md`:

```
skills/
  <skill-name>/
    SKILL.md        # YAML frontmatter (name, description) + instructions
    ...             # optional supporting files
```

Start a new skill with:

```bash
npx skills init skills/<skill-name>
```

## Tests

Skills with scripts have tests under `tests/`, run with pytest on Python 3.15:

```bash
uv run --python 3.15 --with pytest pytest tests
```

## License

[MIT](LICENSE)
