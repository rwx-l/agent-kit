---
name: kitted-python-project
description: Set up, run and check a Python 3.15 project (anything with a pyproject.toml, or code split across files that import each other) with uv, strict Ruff and ty settings, pytest and CI gates. Use for applications, services and libraries, alongside kitted-python's code and test rules.
---

# Python projects

How a Python 3.15 project is laid out, set up and checked. The rules for
writing the code and tests themselves are in the kitted-python skill.

`<skill-dir>` is the folder holding this file.

## Is it a project?

A project is code split across files that import each other, or anything with
a `pyproject.toml`. Several independent scripts in one folder are not a
project. When scripts start sharing code, make them a project instead of
having them import each other.

## Layout

```
pyproject.toml   requires-python = ">=3.15"
ruff.toml        copy of <skill-dir>/assets/ruff.toml
ty.toml          copy of <skill-dir>/assets/ty.toml
uv.lock          committed
src/<package>/
tests/
```

## Start one

Needs uv 0.13.2 or newer; older uv can't install Python 3.15.

```bash
uv init --package --python 3.15 <name>
cd <name>
cp <skill-dir>/assets/ruff.toml <skill-dir>/assets/ty.toml .
uv add --dev ruff ty pytest
```

In an existing project with its own Ruff or ty settings, follow those. Tell
the user how they differ from this skill's settings; don't change them.

## Checks

Run all four before saying work is done, and report what they printed:

```bash
uv run ruff format .
uv run ruff check .
uv run ty check
uv run pytest
```

`ruff format .` rewrites files; in CI use `ruff format --check .`. The tools
come from `uv.lock`, so everyone runs the same versions.

## Dependencies

- Ask before adding one, and say what it replaces from the standard library
  or why the standard library isn't enough.
- Add with `uv add <package>` so `uv.lock` records the exact version. Commit
  `uv.lock`.

## Output

`print` is allowed only in `__main__.py` or `cli.py`, the command-line entry
points. Everywhere else, return values or use `logging`.

## Gates

Instructions can be ignored; these can't. Suggest them to the user once, when
setting up a project:

- CI runs `ruff format --check .`, `ruff check .`, `ty check` and `pytest` on
  every push.
- `main` is protected: agents push branches, never `main`.
- Changes to `ruff.toml`, `ty.toml`, `pyproject.toml` and CI files need the
  user's review, using the git host's branch protection and required-reviewer
  settings.
