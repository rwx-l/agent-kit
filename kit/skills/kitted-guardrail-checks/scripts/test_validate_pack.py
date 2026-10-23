#!/usr/bin/env python3
"""Self-check for validate_pack.py. Run: python3 skills/kitted-guardrail/scripts/test_validate_pack.py"""

import importlib.util
import os
import subprocess
import sys
import tempfile

here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("validate_pack", os.path.join(here, "validate_pack.py"))
assert spec and spec.loader
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

# Every shipped pack is clean.
errors, warnings = v.validate([v.resolve.pack_file(p) for p in v.resolve.PACKS])
assert errors == [] and warnings == [], (errors, warnings)

with tempfile.TemporaryDirectory() as d:
    bad = os.path.join(d, "stack-nestjs.yaml")
    with open(bad, "w") as f:
        f.write("""
rules:
  - id: NEST-001
    title: Guards are global
    severity: must
    applies-when: [adding a controller]
    rule: Register guards with APP_GUARD.
  - id: NEST-001
    title: Duplicate
    severity: MUST
    rule: x
  - id: nest-2
    title: Bad id and stacks
    severity: SHOULD
    stacks: [nestjs]
    phases: review
    rule: x
  - id: SEC-003
    title: Reuses a retired id
    severity: MUST
    rule: x
  - id: AUTH-004
    title: Replaces a shipped rule
    severity: MUST
    applies_when: [adding a protected route]
    why: A forgotten guard exposes a route.
    rule: x
  - title: Missing id
    severity: MAY
extra: 1
patterns:
  AUTH-004: ["@UseGuards on each controller"]
  NOPE-123: ["x"]
  CODE-001: "not a list"
""")
    errors, warnings = v.validate([bad])
    text = "\n".join(errors)
    for needle in ("unknown top-level key `extra`", "NEST-001: severity must be one of", "unknown field `applies-when`",
                   "NEST-001: duplicate id", "nest-2: id must look like ABC-001", "nest-2: `stacks:` is no longer used",
                   "nest-2: `phases` must be a list", "SEC-003: reuses a retired id", "rule #6: missing `id`",
                   "rule #6: missing `rule`", "patterns for unknown rule NOPE-123", "patterns for CODE-001 must be a list"):
        assert needle in text, (needle, text)
    wtext = "\n".join(warnings)
    assert "AUTH-004: replaces shipped rule" in wtext and "no `applies_when`" in wtext, wtext
    assert "SEC-003: missing `why`" in text and "rule #6: missing `why`" in text, text  # every severity
    assert "AUTH-004" not in text  # replacing a shipped rule is a warning, not an error

    # Validating a shipped pack by path does not flag its own ids as replacements.
    errors, warnings = v.validate([v.resolve.pack_file("baseline-security")])
    assert errors == [] and warnings == [], (errors, warnings)

    # CLI: exit 1 on errors, 0 when clean.
    run = lambda *a: subprocess.run([sys.executable, os.path.join(here, "validate_pack.py"), *a],
                                    capture_output=True, text=True)
    assert run(bad).returncode == 1
    good = os.path.join(d, "team.yaml")
    with open(good, "w") as f:
        f.write("- id: TEAM-001\n  title: t\n  severity: SHOULD\n  applies_when: [x]\n  why: w\n  rule: r\n")
    out = run(good, "--shipped")
    assert out.returncode == 0 and "0 error(s)" in out.stdout, out.stdout
    assert run(os.path.join(d, "missing")).returncode == 1

# --config: a health check of the repo's .kitted/guardrails.yaml.
with tempfile.TemporaryDirectory() as root:
    def put(rel, text):
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
    run = lambda: subprocess.run([sys.executable, os.path.join(here, "validate_pack.py"), "--config", "--root", root],
                                 capture_output=True, text=True)
    rule = "- id: TEAM-00{n}\n  title: t\n  severity: SHOULD\n  applies_when: [x]\n  why: w\n  rule: r\n"
    put(".kitted/guardrails.yaml", "sources:\n  - pack: baseline-auth\n  - path: docs/standards\n    name: team\n"
        "overrides:\n  - id: AUTH-002\n    suppress: true\n    reason: old\n    until: 2020-01-01\n")
    put("docs/standards/team.yaml", rule.format(n=1))
    put("docs/standards/resources/catalog.csv", "code,meaning\n")
    put("docs/standards/drafts/more.yaml", rule.format(n=2))
    out = run()
    assert out.returncode == 0, out.stdout
    assert "baseline-auth" in out.stdout and "team" in out.stdout and "1 rule(s)" in out.stdout, out.stdout
    assert "drafts/more.yaml: rule file in a subfolder is not loaded" in out.stdout, out.stdout
    assert "AUTH-002 expired on 2020-01-01" in out.stdout, out.stdout
    assert "catalog.csv" not in out.stdout  # data in subfolders is fine

    put("docs/standards/team.yaml", "- id: TEAM-001\n  title: t\n  severity: SHOULD\n  rule: r\n")  # no `why`
    out = run()
    assert out.returncode == 1 and "TEAM-001: missing `why`" in out.stdout, out.stdout

    put(".kitted/guardrails.yaml", "sources:\n  - pack: nope\n")
    out = run()
    assert out.returncode == 1 and "unknown pack 'nope'" in out.stdout, out.stdout

# --config with git sources: each one's ref and commit, whether a branch is behind, and fetch errors.
GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "init.defaultBranch=main"]
with tempfile.TemporaryDirectory() as tmp:
    os.environ.pop("CI", None)  # the child inherits this process's environment
    os.environ[v.resolve.CACHE_ENV] = os.path.join(tmp, "cache")
    git = lambda cwd, *a: subprocess.run([*GIT, "-C", cwd, *a], capture_output=True, text=True, check=True).stdout.strip()
    src, bare, root = (os.path.join(tmp, d) for d in ("src", "org-rules.git", "repo"))
    os.makedirs(src)
    os.makedirs(os.path.join(root, ".kitted"))
    git(src, "init", "--quiet")
    rule = "- id: ORG-00{n}\n  title: t\n  severity: MUST\n  applies_when: [x]\n  why: w\n  rule: r\n"
    with open(os.path.join(src, "org.yaml"), "w") as f:
        f.write(rule.format(n=1) + "- id: AUTH-004\n  title: t\n  severity: MUST\n  applies_when: [x]\n  why: w\n  rule: r\n")
    os.makedirs(os.path.join(src, "stacks"))
    with open(os.path.join(src, "stacks", "org-go.yaml"), "w") as f:
        f.write(rule.format(n=3))
    os.makedirs(os.path.join(src, "stacks", "drafts"))
    with open(os.path.join(src, "stacks", "drafts", "more.yaml"), "w") as f:  # two folders down: never a pack
        f.write(rule.format(n=4))
    with open(os.path.join(src, "bad.yaml"), "w") as f:
        f.write("- id: ORG-002\n  title: t\n  severity: MUST\n  rule: r\n")  # no `why`
    git(src, "add", ".")
    git(src, "commit", "--quiet", "-m", "v1")
    subprocess.run([*GIT, "clone", "--quiet", "--bare", src, bare], check=True)
    with open(os.path.join(root, ".kitted/guardrails.yaml"), "w") as f:
        f.write(f"sources:\n  - pack: baseline-auth\n  - git: file://{bare}\n    ref: main\n    name: org\n"
                f"  - git: file://{bare}\n    ref: main\n    path: stacks\n    name: org-stack\n"  # `path:` in the repo
                f"  - git: file://{bare}\n    ref: main\n    pack: stacks/*\n    name: org-glob\n")  # a folder pick
    run = lambda: subprocess.run([sys.executable, os.path.join(here, "validate_pack.py"), "--config", "--root", root],
                                 capture_output=True, text=True)
    out = run()
    assert out.returncode == 1 and "bad.yaml" in out.stdout and "ORG-002: missing `why`" in out.stdout, out.stdout
    assert "org @ main" in out.stdout and "up to date" in out.stdout, out.stdout
    assert "org-stack                                1 rule(s)" in out.stdout and "source not found" not in out.stdout, out.stdout
    assert "org-glob/stacks/org-go" in out.stdout and "subfolder is not loaded" not in out.stdout, out.stdout
    assert out.stdout.count("is not loaded") == 1 and "stacks/drafts/more.yaml in a git source" in out.stdout, out.stdout
    # AUTH-004 really replaces the listed baseline-auth rule; the resolver reports that, not the validator.
    assert "replaces shipped rule" not in out.stdout, out.stdout

    os.remove(os.path.join(src, "bad.yaml"))
    git(src, "commit", "--quiet", "-am", "v2")
    git(src, "push", "--quiet", bare, "main")
    out = run()  # the cache still holds v1, with bad.yaml
    assert "behind upstream" in out.stdout and "delete the cache" in out.stdout, out.stdout

    with open(os.path.join(root, ".kitted/guardrails.yaml"), "w") as f:
        f.write(f"sources:\n  - pack: baseline-auth\n  - git: file://{bare}.gone\n    ref: v9\n")
    out = run()
    assert out.returncode == 1 and "could not be fetched" in out.stdout, out.stdout  # --config is strict

print("ok")
