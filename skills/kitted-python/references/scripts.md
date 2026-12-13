# Single-file Python scripts

A script is one file that runs on its own: a tool, a one-off job, or a script
shipped inside a skill. Its Python version and dependencies live in its
header, so it runs the same on any machine with uv.

Several independent scripts in one folder are still scripts: each has its own
header and is checked on its own. Once they need to share code, make them a
project ([projects.md](projects.md)); don't have one script import another or
a loose helper file, which breaks running each one by itself.

## Header

```python
#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///
"""One line: what this script does."""
```

- The first line lets `./script.py` run it directly (after `chmod +x`).
- `uv run script.py` also works. uv installs Python 3.15 if it is missing.
- Name scripts in `snake_case.py` so tests can import them.

## Dependencies

Standard library first. Ask before adding to `dependencies`, and say why the
standard library isn't enough.

## Checks

```bash
uvx 'ruff>=0.17' format --config <skill-dir>/assets/ruff.toml script.py
uvx 'ruff>=0.17' check --config <skill-dir>/assets/ruff.toml --ignore T201 script.py
uv sync --script script.py
uvx 'ty>=1.4' check --config-file <skill-dir>/assets/ty.toml \
    --python "$(uv python find --script script.py)" script.py
```

- `--ignore T201`: a script's `print` is its output, not leftover debugging.
- `uv sync --script` builds the script's environment, and `--python` points
  ty at it. Without that, ty can't see the script's dependencies.
- The version floors matter: plain `uvx ruff` can reuse an older cached Ruff.
- If the script lives in a repo with its own Ruff or ty settings, drop
  `--config` / `--config-file` and follow the repo's.

Scripts in one folder can share settings instead: copy `ruff.toml` and
`ty.toml` into the folder and drop `--config` / `--config-file`. Ruff finds
them from any directory. ty only finds them when run from that folder or with
`--project <folder>`; from anywhere else it silently uses its defaults and is
no longer strict.

## Tests

Required when other people or agents run the script, or when it changes
files or data. Optional for a throwaway one-off. Put them beside the script as
`test_<script>.py`:

```bash
uv run --python 3.15 --with pytest --with-requirements script.py \
    pytest test_<script>.py
```

`--with-requirements script.py` installs the script's own dependencies for the
test run.

## Scripts shipped inside a skill

Other people's machines rarely have Python 3.15, so the skill must:

- say in its SKILL.md that it needs uv 0.13.2 or newer (older uv can't install
  Python 3.15), and
- run the script as `uv run <skill-dir>/scripts/<script>.py`, never
  `python3 <script>.py`.
