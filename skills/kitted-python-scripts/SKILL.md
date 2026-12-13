---
name: kitted-python-scripts
description: Write, run and check single-file Python 3.15 scripts that carry their own Python version and dependencies (PEP 723) and run through uv, including scripts shipped inside skills. Use for one-file tools and jobs, alongside kitted-python's code and test rules.
---

# Python scripts

How a single-file Python 3.15 script is written, run and checked. The rules
for writing the code and tests themselves are in the kitted-python skill.

`<skill-dir>` is the folder holding this file.

## Is it a script?

A script is one file that runs on its own: a tool, a one-off job, or a script
shipped inside a skill. Several independent scripts in one folder are still
scripts: each has its own header and is checked on its own.

Once scripts need to share code, they have become a project. Don't have one
script import another or a loose helper file; that breaks running each one
by itself.

## Header

```python
#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///
"""One line: what this script does."""
```

- `chmod +x` the file so the first line lets `./script.py` run it.
- `uv run script.py` also works. uv installs Python 3.15 if it is missing;
  that needs uv 0.13.2 or newer.
- Name scripts in `snake_case.py` so tests can import them.

## Dependencies

Standard library first. Ask before adding to `dependencies`, and say why the
standard library isn't enough.

## Output and errors

- `print` is the script's output. Write results to stdout and problems to
  stderr.
- Exit non-zero on failure, with a message saying what was wrong and the
  value. A short message in `raise` is fine; it is what the user reads.
- Don't pass `encoding="utf-8"` to `open()` and friends. Python 3.15 uses
  UTF-8 by default everywhere, so it is padding.

## Arguments and paths

- Parse arguments with `argparse`, never `sys.argv[1]`. A missing argument
  then gets a usage message instead of an `IndexError`, and `--help` works.
- Paths the user gives are relative to where they run the script. Files the
  script ships with are relative to the script: `Path(__file__).parent`.
  Mixing them up gives a script that only works from its own folder.

## Changing files and data

- A script that deletes, moves or overwrites shows what it would do, and
  only does it when given `--apply`.
- Write files atomically, so a crash never leaves a half-written file:

  ```python
  tmp = path.with_name(path.name + ".tmp")
  tmp.write_text(text)
  tmp.replace(path)
  ```

- Make it safe to run twice. If it fails halfway and is run again, it skips
  what is already done instead of repeating it or failing.

## Network and secrets

- Every network call has a timeout, or one stalled server hangs the script
  forever. Ruff flags `requests` calls without one; `urllib.request.urlopen`
  has no default and nothing flags it; `httpx` defaults to 5 seconds.
- Secrets come from environment variables. Never write them in the script,
  print them, or take them as arguments, which show up in process lists and
  shell history. Ruff flags some hard-coded ones (`S105`).

## Calling other programs

Pass `subprocess.run` a list, never `shell=True`, and find the program with
`shutil.which` so it runs by full path. Ruff's `S603` flags every such call
anyway; mark each one with why it is safe:

```python
subprocess.run([git, "status"], check=True)  # noqa: S603  # argument list, no shell
```

This is the only suppression this skill allows without asking the user.

## What to check

Format, lint and type checks always run, even on a throwaway. They take
seconds, and the type check catches invented APIs (a function or argument
that doesn't exist), the most common mistake in AI-written code.

Tests depend on what a wrong run could do:

| Script | Tests |
|---|---|
| A one-off run once, watched, changing nothing important | None; read it before running it |
| A tool you reuse | Only for the tricky logic: parsing, dates, edge cases |
| Run by other people or agents, or unattended | Yes |
| Shipped inside a skill | Yes |
| Deletes, moves or changes files or data, or touches credentials or money | Yes, whoever runs it |

Put tests beside the script as `test_<script>.py`.

## Checks

Run these before saying work is done, and report what they printed. With no
tests, leave out the test file and the last line.

```bash
uv sync --script script.py
PY="$(uv python find --script script.py)"
uv pip install --python "$PY" pytest
uvx 'ruff>=0.17' format --config <skill-dir>/assets/ruff.toml script.py test_script.py
uvx 'ruff>=0.17' check --config <skill-dir>/assets/ruff.toml script.py test_script.py
uvx 'ty>=1.4' check --config-file <skill-dir>/assets/ty.toml --python "$PY" \
    script.py test_script.py
"$PY" -m pytest test_script.py
```

- `uv sync --script` builds the script's own environment. ty and pytest both
  run against it, so they see the script's dependencies. Run it again after
  changing `dependencies`, then reinstall pytest.
- The version floors matter: plain `uvx ruff` can reuse an older cached Ruff.
- The settings differ from a project's on purpose: `print` and messages in
  `raise` are allowed, and ty doesn't flag `Any` that comes from the standard
  library's own type stubs.

If the script lives in a repo with its own Ruff or ty settings, drop
`--config` / `--config-file` and follow the repo's.

Scripts in one folder can share settings instead: copy `ruff.toml` and
`ty.toml` into the folder and drop `--config` / `--config-file`. Ruff finds
them from any directory. ty only finds them when run from that folder or with
`--project <folder>`; from anywhere else it silently uses its defaults and is
no longer strict.

## Scripts shipped inside a skill

Other people's machines rarely have Python 3.15, so the skill must:

- say in its SKILL.md that it needs uv 0.13.2 or newer, and
- run the script as `uv run <skill-dir>/scripts/<script>.py`, never
  `python3 <script>.py`.
