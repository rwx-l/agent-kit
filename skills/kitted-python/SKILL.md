---
name: kitted-python
description: The rules for writing Python 3.15 code and tests that are plain, strictly typed, reviewable and free of AI slop. Use whenever writing, changing, testing or reviewing Python code, in a project or a single-file script.
---

# Python

Code a junior developer can read, tests a reviewer can trust, and no AI slop:
nothing that looks thorough but adds nothing.

These rules hold for every piece of Python, whatever its setup. Write new
code for Python 3.15.

## Done means checked

Before saying work is done, run the code's format, lint, type and test
checks, and report what they printed. Never call a failing check passing,
and never say a check "should pass" without running it.

## Never weaken a check to pass it

A failing check is information about the code. Fix the code, not the check.
Without the user's explicit OK, never:

- edit Ruff, ty, pytest or CI settings to relax anything
- add `# noqa`, `# ty: ignore`, `# type: ignore`, `cast()` or `Any` to
  silence an error
- skip, xfail, delete or loosen a test, or change an expected value
- catch an exception only to stop a failure showing

If a rule seems wrong in a specific place, stop and tell the user which rule,
where, and why. If they agree, suppress that one rule on that one line, with
the reason: `# noqa: S324  # md5 as a cache key, not for security`.

The one standing exception is `S603` on `subprocess` calls, described under
"Other programs, network and secrets".

When an existing test fails because behaviour changed on purpose, say so in
your reply: which test, the old expectation, the new one, and who asked for
the change.

## No AI slop

Every line must earn its place.

- **No narrating comments.** `# loop over users`, or a docstring "Gets the
  user" on `get_user`. A comment says what the code can't: why, a constraint,
  a trap, what is deliberately not handled.
- **No defending against the impossible.** No `isinstance` checks on typed
  arguments, no `try` around code that can't raise, no `None` checks on values
  that can't be `None`. The types say what can happen; ty checks them.
- **No hiding errors.** Catch only exceptions you can handle, by name. No
  default value that turns a failure into a wrong answer. No `except: pass`.
  Failing loudly beats carrying on in a bad state.
- **No speculative design.** No class, base class, factory, registry, option,
  flag or parameter until a second real use needs it. A function is enough.
- **No reinventing.** Check the standard library first (`pathlib`,
  `itertools`, `functools`, `dataclasses`, `enum`, `tomllib`). No new
  dependency without asking.
- **No padding.** No compatibility code for versions that never shipped, no
  unused parameters "for later", no duplicate helpers, no logging every step,
  no TODO placeholders.
- **No invented APIs.** If unsure a function or argument exists, check by
  running it or reading the installed source before using it.
- **Sized to the problem.** If the fix is three lines, don't write thirty.

## Code

- Annotate every function signature. No `Any`; if a type is hard to write,
  that usually means the design is unclear.
- Small functions with plain names. Data in `@dataclass(frozen=True)` or plain
  tuples and dicts, not ad hoc classes.
- Raise built-in exceptions with a message saying what was wrong and the
  value. Add a custom exception only when callers handle it differently.
- Imports at the top of the module. For slow imports that only some code paths
  need, use `lazy import x` there instead of importing inside a function.
- Paths with `pathlib`, times timezone-aware. Ruff enforces both.

## Files

- Don't pass `encoding="utf-8"` to `open()` and friends. Python 3.15 uses
  UTF-8 by default everywhere, so it is padding.
- Paths the user gives are relative to where they run the program. Files that
  ship with the code are found relative to the code, never the current
  directory: `Path(__file__).parent` in a single file,
  `importlib.resources.files(<package>)` in a package.
- Write files atomically, so a crash never leaves a half-written file:

  ```python
  tmp = path.with_name(path.name + ".tmp")
  tmp.write_text(text)
  tmp.replace(path)
  ```

## Command-line tools

- Parse arguments with `argparse`, never `sys.argv[1]`. A missing argument
  then gets a usage message instead of an `IndexError`, and `--help` works.
- A command that deletes, moves or overwrites shows what it would do, and
  only does it when given `--apply`.
- Make it safe to run twice. If it fails halfway and is run again, it skips
  what is already done instead of repeating it or failing.

## Other programs, network and secrets

- Pass `subprocess.run` a list, never `shell=True`, and find the program with
  `shutil.which` so it runs by full path. Ruff's `S603` flags every such call
  anyway; mark each one with why it is safe. This is the one suppression
  allowed without asking:

  ```python
  subprocess.run([git, "status"], check=True)  # noqa: S603  # argument list, no shell
  ```

- Every network call has a timeout, or one stalled server hangs the program
  forever. Ruff flags `requests` calls without one; `urllib.request.urlopen`
  has no default and nothing flags it; `httpx` defaults to 5 seconds.
- Secrets come from environment variables. Never write them in the code,
  print them, or take them as arguments, which show up in process lists and
  shell history. Ruff flags some hard-coded ones (`S105`).

## Tests

Tests are the evidence that the code works. From the comments alone, without
decoding the test code, a reviewer must be able to tell why each test exists,
what it does, what it proves and what it leaves out.

Every test file opens with a docstring: what it tests, the shared setup, and
what isn't tested anywhere in the file.

```python
"""Tests for pricing.py.

Setup: prices are plain integers in cents; no fixtures.
Not tested here: currency conversion (test_fx.py) and tax, which has no tests.
"""
```

Every test gets a docstring in this shape:

```python
def test_discount_rounds_down():
    """A discount that lands on a fraction of a cent rounds down.

    Why: rounding up would charge more than the advertised price.
    How: takes 15% off 999 cents, which is 849.15 before rounding.
    Covers: the result is 849, not 850.
    Not covered: negative prices; the function does not check them.
    """
    assert apply_discount(999, 15) == 849
```

- **First line:** the behaviour, stated as a fact. Not "Test that...".
- **Why:** what needed testing: what goes wrong, and for whom, if this breaks.
- **How:** what the test does: the setup, the action, and any fake or trick
  it relies on (a hook that forces a race, a clock fixed to one time).
- **Covers:** exactly what the assertions prove.
- **Not covered:** nearby cases this test doesn't check, and where they are
  tested if anywhere. Never leave it out; write "nothing nearby" if that is
  true.
- In a test longer than a few lines, put a one-line comment before each step
  saying what it sets up or proves, and comment any value or fake a reader
  wouldn't understand at a glance.

How to test:

- Test behaviour through the public interface, not private helpers or how
  many times something was called.
- Don't mock the code under test. Fake only what you don't own and can't run
  in a test: network, clock, randomness, paid services. Use pytest's
  `tmp_path` for files instead of mocking them.
- One behaviour per test. Use `@pytest.mark.parametrize` for more cases of
  the same behaviour.
- Assert exact values, not just "truthy" or "didn't raise".
- A test must be able to fail. When fixing a bug, write the test first and
  see it fail.
