#!/usr/bin/env python3
"""Self-check for resolve.py. Run: python3 skills/kitted-guardrail/scripts/test_resolve.py"""

import datetime
import importlib.util
import os
import subprocess
import sys
import tempfile

spec = importlib.util.spec_from_file_location("resolve", os.path.join(os.path.dirname(__file__), "resolve.py"))
assert spec and spec.loader
r = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r)

TODAY = datetime.date(2026, 9, 25)
ALL = [{"pack": p} for p in r.PACKS]


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def ids(out):
    return {x["id"] for x in out["rules"]}


def sources_yaml(*extra):
    return "sources:\n" + "".join(f"  - pack: {p}\n" for p in r.GENERAL_PACKS) + "".join(extra)


def expect_error(root, needle):
    try:
        r.resolve("review", [], root, TODAY)
    except r.ConfigError as e:
        assert needle in str(e), (needle, str(e))
        return
    raise AssertionError(f"expected ConfigError containing {needle!r}")


# --- Shipped packs are well-formed ---
def pack_rules(p):
    data = r.load_yaml(r.pack_file(p))
    return data.get("rules", []) if isinstance(data, dict) else data


all_rules = [x for p in r.PACKS for x in pack_rules(p)]
active = [x["id"] for x in all_rules]
retired = [m for x in all_rules for m in x.get("merges", [])]
assert len(active) == len(set(active)), "duplicate id across packs"
assert not set(active) & set(retired), set(active) & set(retired)
owner = {}  # each id prefix lives in one pack; baseline-code also holds TYPE
for p in r.GENERAL_PACKS:
    for prefix in {x["id"].split("-")[0] for x in r.load_yaml(r.pack_file(p))}:
        assert owner.setdefault(prefix, p) == p, f"{prefix} rules are in {owner[prefix]} and {p}"
assert (len(r.GENERAL_PACKS), len(r.STACK_PACKS)) == (12, 4), (r.GENERAL_PACKS, r.STACK_PACKS)
assert sorted(r.GENERAL_PACKS + r.STACK_PACKS) == r.PACKS, r.PACKS  # no stray file in assets/ counts as a pack
assert len(active) == 63, len(active)  # 60 general + 3 stack rules

with tempfile.TemporaryDirectory() as root:
    # Default sources: every general pack, plus stack packs whose marker file exists.
    out = r.resolve("review", [], root, TODAY)
    assert out["default_sources"] and out["sources"] == r.GENERAL_PACKS and out["warnings"] == []
    write(root, "go.mod", "module x\n")
    assert r.resolve("review", [], root, TODAY)["sources"] == r.GENERAL_PACKS + ["stack-go"]
    os.remove(os.path.join(root, "go.mod"))

    # Every shipped pack loads together cleanly; patterns attach under the pack's name.
    every = r.resolve("review", [], root, TODAY, default=ALL)
    assert every["warnings"] == [], every["warnings"]
    code1 = {x["id"]: x for x in every["rules"]}["CODE-001"]
    assert set(code1["patterns"]) == {"stack-go", "stack-java", "stack-typescript"}
    assert "patterns" not in {x["id"]: x for x in out["rules"]}["CODE-001"]

    # The shipped example config resolves unchanged.
    with open(os.path.join(r.SKILL_DIR, "assets", "guardrails.example.yaml")) as f:
        write(root, ".kitted/guardrails.yaml", f.read())
    ex = r.resolve("review", [], root, TODAY)
    assert ex["warnings"] == [] and not ex["default_sources"], ex["warnings"]
    os.remove(os.path.join(root, ".kitted/guardrails.yaml"))

    # Phase filter: plan keeps only rules that list it; a custom phase keeps rules with no `phases`.
    plan = ids(r.resolve("plan", [], root, TODAY))
    assert "CON-003" not in plan and "SEC-004" in plan
    assert ids(r.resolve("security-audit", [], root, TODAY)) == set()  # every shipped rule lists phases

    # Path filter: SEC-005 needs a Dockerfile in the changed files.
    assert "SEC-005" not in ids(r.resolve("review", ["src/a.ts"], root, TODAY))
    assert "SEC-005" in ids(r.resolve("review", ["deploy/Dockerfile"], root, TODAY))

    # Explicit sources load exactly what is listed; order is precedence.
    write(root, "docs/standards/team.yaml", """
- id: TEAM-001
  title: Use the shared HTTP client
  severity: SHOULD
  rule: Use lib/http.
- id: SEC-001
  title: Commits reference a ticket
  severity: MUST
  rule: Prefix with the ticket id.
- id: BAD-001
  title: Missing severity
  rule: x
- id: OLD-001
  title: Uses stacks
  severity: MAY
  stacks: [go]
  rule: x
""")
    write(root, ".kitted/guardrails.yaml", "sources:\n  - pack: baseline-security\n  - pack: stack-go\n")
    picked = r.resolve("review", [], root, TODAY)
    assert {i.split("-")[0] for i in ids(picked)} == {"SEC", "TYPE"}, ids(picked)  # TYPE-004 from stack-go
    assert picked["warnings"] == [] and picked["sources"] == ["baseline-security", "stack-go"]

    write(root, ".kitted/guardrails.yaml", "sources:\n  - path: docs/standards\n  - pack: baseline-security\n")
    flow = {x["id"]: x for x in r.resolve("review", [], root, TODAY)["rules"]}["SEC-001"]
    assert flow["source"] == "baseline-security"

    write(root, ".kitted/guardrails.yaml", "sources:\n  - path: docs/standards\n")
    bare = r.resolve("review", [], root, TODAY)
    assert ids(bare) == {"TEAM-001", "SEC-001", "OLD-001"}
    assert any("no shipped packs loaded" in w for w in bare["warnings"])
    assert any("#3 skipped, missing severity" in w for w in bare["warnings"])
    assert any("OLD-001 has `stacks:`" in w for w in bare["warnings"])

    # Bad or removed config keys fail with a hint.
    write(root, ".kitted/guardrails.yaml", "sources:\n  - pack: security\n")
    expect_error(root, "Shipped packs: baseline-auth")
    write(root, ".kitted/guardrails.yaml", "include_baseline: false\n")
    expect_error(root, "--suggest")
    write(root, ".kitted/guardrails.yaml", "stacks: [nestjs]\n")
    expect_error(root, "- pack: stack-go")
    write(root, ".kitted/guardrails.yaml", "sources:\n  - baseline: all\n")
    expect_error(root, "`pack:`, `path:`, or `git:`")
    write(root, ".kitted/guardrails.yaml", "sources:\n  - path: docs/no-such-standards\n")
    expect_error(root, "create the rule file or folder")

    for bad, needle in (("  - id: TEST-002\n    severity: MUST\n", "`id` and `reason` are required"),
                        ("  - id: OBS-001\n    severity: off\n    reason: x\n", "use `suppress: true`"),
                        ("  - id: OBS-001\n    suppress: yes please\n    reason: x\n", "must be true or false"),
                        ("  - id: OBS-001\n    suppress: false\n    reason: x\n", "set `severity` or `suppress: true`"),
                        ("  - id: SEC-004\n    severity: MAY\n    paths: [x]\n    reason: x\n", "only with `suppress: true`")):
        write(root, ".kitted/guardrails.yaml", "overrides:\n" + bad)
        expect_error(root, needle)
    for old in ("severity:\n  TEST-002: MUST\n", "suppress:\n  - id: OBS-001\n    reason: x\n"):
        write(root, ".kitted/guardrails.yaml", old)
        expect_error(root, "add an `overrides:` entry")
    write(root, ".kitted/guardrails.yaml", "rules:\n  id: TEAM-009\n")
    expect_error(root, "`rules:` must be a list")

    # Full config: file override, inline rules, severity changes, suppressions (exact, paths, until, wildcard, no match).
    write(root, ".kitted/guardrails.yaml", sources_yaml("  - path: docs/standards\n    name: team\n") + """
rules:
  - id: TEAM-009
    title: Admin actions write an audit log entry
    severity: MUST
    rule: Write an audit entry.
  - id: TEAM-001
    title: Use the shared HTTP client, inline
    severity: MUST
    rule: Use lib/http.
overrides:
  - id: TEST-002
    severity: MUST
    reason: integration bugs caused incidents
  - id: CODE-00[45]
    severity: MAY
    reason: prototype repo
    until: 2026-01-01
  - id: OBS-001
    suppress: true
    reason: library, not a service
  - id: SEC-004
    suppress: true
    reason: legacy module, tracked in #412
    paths: ["src/legacy/*"]
  - id: AUTH-010
    suppress: true
    reason: expired waiver
    until: 2026-01-01
  - id: LOCAL-00[23]
    suppress: true
    reason: no database yet
  - id: CFG-*
    suppress: true
    reason: config handled by platform
    paths: ["deploy/*"]
  - id: NOPE-*
    suppress: true
    reason: typo
""")
    out = r.resolve("review", ["src/legacy/x.ts", "src/new.ts"], root, TODAY)
    by = {x["id"]: x for x in out["rules"]}
    assert "TEAM-001" in by and by["SEC-001"]["severity"] == "MUST" and by["SEC-001"]["source"] == "team"
    assert {"id": "SEC-001", "from": "baseline-security", "to": "team"} in out["overridden"]
    assert by["TEAM-009"]["source"] == ".kitted/guardrails.yaml" and out["sources"][-1] == ".kitted/guardrails.yaml"
    assert by["TEAM-001"]["title"].endswith("inline")  # inline rules load after the file's sources
    assert {"id": "TEAM-001", "from": "team", "to": ".kitted/guardrails.yaml"} in out["overridden"]
    assert by["TEST-002"]["severity"] == "MUST"
    assert out["severity_changed"] == [{"id": "TEST-002", "reason": "integration bugs caused incidents", "severity": "MUST"}]
    assert by["CODE-004"]["severity"] != "MAY" and out["expired_overrides"][0]["matched"] == ["CODE-004", "CODE-005"]
    assert "OBS-001" not in by
    assert by["SEC-004"]["suppressed_paths"] == ["src/legacy/*"]
    assert "AUTH-010" in by and out["expired_overrides"][1]["id"] == "AUTH-010"
    assert "LOCAL-002" not in by and "LOCAL-003" not in by and "LOCAL-001" in by
    wild = {s["id"]: s for s in out["suppressed"]}
    assert wild["LOCAL-00[23]"]["matched"] == ["LOCAL-002", "LOCAL-003"]
    assert all(by[i]["suppressed_paths"] == ["deploy/*"] for i in ("CFG-001", "CFG-003"))
    assert "matched" not in wild["OBS-001"]
    assert "override NOPE-* matches no rule" in out["warnings"]
    custom = ids(r.resolve("security-audit", [], root, TODAY))  # a custom phase keeps rules with no `phases`
    assert "TEAM-001" in custom and "SEC-004" not in custom
    assert "SEC-004" not in ids(r.resolve("review", ["src/legacy/x.ts"], root, TODAY))  # all files suppressed

    # A team pack file is just another source; its patterns attach under its name.
    write(root, "docs/packs/stack-nestjs.yaml", """
rules:
  - id: NEST-001
    title: Guards are global
    severity: MUST
    rule: Register guards with APP_GUARD.
patterns:
  AUTH-004:
    - "@UseGuards missing on a controller"
  NOPE-9:
    - "x"
""")
    write(root, ".kitted/guardrails.local.yaml", "sources:\n  - path: docs/packs/stack-nestjs.yaml\n    name: stack-nestjs\n")
    nest = {x["id"]: x for x in r.resolve("review", [], root, TODAY)["rules"]}
    assert "NEST-001" in nest and nest["AUTH-004"]["patterns"] == {"stack-nestjs": ["@UseGuards missing on a controller"]}
    assert any("patterns for unknown rule NOPE-9" in w for w in r.resolve("review", [], root, TODAY)["warnings"])

    # Local overrides apply after the team file's, so the local file wins a severity conflict.
    write(root, ".kitted/guardrails.local.yaml", "overrides:\n  - id: TEST-002\n    severity: MAY\n    reason: spike\n")
    assert {x["id"]: x for x in r.resolve("review", [], root, TODAY)["rules"]}["TEST-002"]["severity"] == "MAY"
    write(root, ".kitted/guardrails.local.yaml", "overrides:\n  - id: SEC-001\n    suppress: true\n")
    expect_error(root, "reason")

    # Strict (validate): the uncommitted local file cannot suppress or lower a MUST rule.
    write(root, ".kitted/guardrails.local.yaml", "overrides:\n  - id: RES-*\n    suppress: true\n    reason: spike\n"
          "  - id: AUTH-005\n    severity: MAY\n    reason: spike\n  - id: OBS-002\n    severity: MAY\n    reason: spike\n")
    loose, strict = r.resolve("review", [], root, TODAY), r.resolve("review", [], root, TODAY, strict=True)
    sev = {x["id"]: x["severity"] for x in strict["rules"]}
    assert "RES-001" not in ids(loose) and loose["local_ignored"] == []
    assert sev["AUTH-005"] == "MUST" and sev["OBS-002"] == "MAY"  # a SHOULD rule can still change
    assert "RES-001" in ids(strict) and "RES-002" in ids(strict) and "RES-003" not in ids(strict)  # MUSTs kept
    ign = {x["id"]: x["matched"] for x in strict["local_ignored"]}
    assert ign == {"RES-*": ["RES-001", "RES-002"], "AUTH-005": ["AUTH-005"]}, ign
    assert {x["id"]: x.get("matched") for x in strict["suppressed"]}["RES-*"] == ["RES-003"]
    os.remove(os.path.join(root, ".kitted/guardrails.local.yaml"))

    # The rules hash changes with the standards, not with the files in scope.
    h = r.resolve("review", [], root, TODAY)["rules_hash"]
    assert len(h) == 12 and r.resolve("review", ["src/a.ts"], root, TODAY)["rules_hash"] == h
    write(root, ".kitted/guardrails.local.yaml", "overrides:\n  - id: OBS-002\n    severity: MUST\n    reason: incident\n")
    assert r.resolve("review", [], root, TODAY)["rules_hash"] != h
    os.remove(os.path.join(root, ".kitted/guardrails.local.yaml"))

    # --suggest prints the default sources for the repo.
    write(root, "tsconfig.json", "{}")
    sug = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "resolve.py"), "--suggest",
                          "--root", root], capture_output=True, text=True)
    assert sug.returncode == 0 and "  - pack: baseline-security\n" in sug.stdout and "  - pack: stack-typescript\n" in sug.stdout
    assert "  - pack: stack-go\n" not in sug.stdout

# --- Git sources: a pack repo pinned to a ref, cached per URL and ref. All local, no network. ---
assert r.parse_tree_url("") == \
    ("", "v1.2.0", "packs")
assert r.parse_tree_url("https://github.com/o/r/tree/main") == ("https://github.com/o/r", "main", None)
assert r.parse_tree_url("git@gitlab.example.com:g/r.git") == ("git@gitlab.example.com:g/r.git", None, None)

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "init.defaultBranch=main"]


def git(cwd, *a):
    return subprocess.run([*GIT, "-C", cwd, *a], capture_output=True, text=True, check=True).stdout.strip()


ORG_RULE = "- id: ORG-00{n}\n  title: t{n}\n  severity: MUST\n  applies_when: [x]\n  why: w\n  rule: r{n}\n"
saved_env = {k: os.environ.pop(k, None) for k in ("CI", r.CACHE_ENV)}
with tempfile.TemporaryDirectory() as tmp:
    os.environ[r.CACHE_ENV] = os.path.join(tmp, "cache")
    src, bare, root = (os.path.join(tmp, d) for d in ("src", "org-rules.git", "repo"))
    os.makedirs(src)
    git(src, "init", "--quiet")
    write(src, "packs/org-security.yaml", ORG_RULE.format(n=1))
    write(src, "packs/org-api.yaml", ORG_RULE.format(n=2))
    write(src, "packs/org-go.yaml", "patterns:\n  ORG-001: [\"go signal\"]\n  ORG-404: [\"x\"]\n")  # ORG-404 is in no pack
    write(src, "packs/.hidden.yaml", ORG_RULE.format(n=9))  # dotfiles are never rule files
    write(src, "packs/resources/catalog.csv", "code\n")
    git(src, "add", ".")
    git(src, "commit", "--quiet", "-m", "v1")
    git(src, "tag", "-a", "v1", "-m", "v1")
    v1 = git(src, "rev-parse", "HEAD")
    subprocess.run([*GIT, "clone", "--quiet", "--bare", src, bare], check=True)
    git(bare, "config", "uploadpack.allowReachableSHA1InWant", "true")  # GitLab allows fetching a reachable SHA
    url = "file://" + bare

    def use(entry):
        write(root, ".kitted/guardrails.yaml", "sources:\n  - pack: baseline-security\n  - git: " + url + "\n" + entry)
        return r.resolve("review", [], root, TODAY)

    out = use("    ref: v1\n    path: packs\n    name: org\n")
    assert {"ORG-001", "ORG-002"} <= ids(out) and "ORG-009" not in ids(out), ids(out)
    assert out["sources"] == ["baseline-security", "org"] and out["loaded"]["org"] == 2 and out["warnings"] == []
    g = out["git_sources"][0]
    assert (g["url"], g["ref"], g["commit"], g["label"]) == (url, "v1", v1, "org"), g
    assert g["dir"].startswith(os.path.realpath(os.environ[r.CACHE_ENV])), g["dir"]
    assert g["files"] == ["packs/org-api.yaml", "packs/org-go.yaml", "packs/org-security.yaml"], g["files"]
    assert {x["id"]: x for x in out["rules"]}["ORG-001"]["patterns"] == {"org": ["go signal"]}

    # `pack:` picks files by stem; each loads as its own source.
    out = use("    ref: v1\n    path: packs\n    name: org\n    pack: org-security\n")
    assert out["sources"] == ["baseline-security", "org/org-security"] and "ORG-002" not in ids(out)
    # A pack repo's patterns may target its packs that are not picked, as shipped stack packs do.
    assert use("    ref: v1\n    path: packs\n    pack: org-go\n")["warnings"] == []
    # Org packs from git count as packs: no "no shipped packs loaded" warning.
    write(root, ".kitted/guardrails.yaml", f"sources:\n  - git: {url}\n    ref: v1\n    path: packs\n")
    assert r.resolve("review", [], root, TODAY)["warnings"] == []
    assert ids(use("    ref: v1\n    path: packs\n    pack: [org-api, org-security]\n")) >= {"ORG-001", "ORG-002"}
    write(root, ".kitted/guardrails.yaml", f"sources:\n  - git: {url}\n    ref: v1\n    path: packs\n    pack: nope\n")
    expect_error(root, "`pack: nope` matches no pack. Packs at v1: org-api, org-go, org-security")

    # Folders: a pack id is its path without .yaml, and `pack:` takes ids or globs such as baseline/*.
    assert set(r.pack_ids(os.path.join(src, "packs"))) == {"org-api", "org-go", "org-security"}  # resources/ is data
    out = use("    ref: v1\n    pack: [packs/*, packs/org-api]\n    name: org\n")
    assert out["sources"] == ["baseline-security", "org/packs/org-api", "org/packs/org-go", "org/packs/org-security"], out["sources"]
    assert {"ORG-001", "ORG-002"} <= ids(out) and out["warnings"] == []  # org-api loads once
    assert use("    ref: v1\n    pack: packs/org-s*\n")["sources"][-1] == "org-rules/packs/org-security"
    write(root, ".kitted/guardrails.yaml", f"sources:\n  - git: {url}\n    ref: v1\n    pack: [packs/*, stacks/*]\n")
    expect_error(root, "`pack: stacks/*` matches no pack")
    write(root, ".kitted/guardrails.yaml", f"sources:\n  - git: {url}\n    ref: v1\n")  # no packs at the repo root
    expect_error(root, "no packs at the root of")

    # The label defaults to the repo name. A missing ref or a path outside the repo is an error.
    assert use("    ref: v1\n    path: packs\n")["sources"][-1] == "org-rules"
    write(root, ".kitted/guardrails.yaml", f"sources:\n  - git: {url}\n    path: packs\n")
    expect_error(root, "`ref:` is required")
    write(root, ".kitted/guardrails.yaml", f"sources:\n  - git: {url}\n    ref: v1\n    path: ../..\n")
    expect_error(root, "outside the repo")
    write(root, ".kitted/guardrails.yaml", f"sources:\n  - git: {url}\n    ref: v1\n    path: nope\n")
    expect_error(root, "no `nope` at v1")

    # A commit SHA works too (clone --branch cannot take one, so the resolver fetches it).
    assert use(f"    ref: {v1}\n    path: packs\n")["git_sources"][0]["commit"] == v1

    # A branch stays at the commit first cached on this machine.
    assert use("    ref: main\n    path: packs\n")["git_sources"][0]["commit"] == v1
    write(src, "packs/org-api.yaml", ORG_RULE.format(n=3))
    git(src, "commit", "--quiet", "-am", "v2")
    git(src, "push", "--quiet", bare, "main")
    frozen = use("    ref: main\n    path: packs\n")
    assert frozen["git_sources"][0]["commit"] == v1 and "ORG-003" not in ids(frozen)

    # The rules hash covers the rules, not where they came from: the shipped packs copied into a
    # pack repo, under any `name:`, hash the same as the shipped packs.
    copy = os.path.join(tmp, "copy")
    os.makedirs(copy)
    git(copy, "init", "--quiet")
    for p in ("baseline-code", "stack-go"):
        with open(r.pack_file(p)) as f:
            write(copy, f"stacks/{p}.yaml", f.read())
    git(copy, "add", ".")
    git(copy, "commit", "--quiet", "-m", "copy")
    write(root, ".kitted/guardrails.yaml", "sources:\n  - pack: baseline-code\n  - pack: stack-go\n")
    shipped = r.resolve("review", [], root, TODAY)
    write(root, ".kitted/guardrails.yaml", f"sources:\n  - git: file://{copy}\n    ref: main\n    pack: stacks/*\n    name: org\n")
    copied = r.resolve("review", [], root, TODAY)
    assert ids(shipped) == ids(copied) and shipped["rules_hash"] == copied["rules_hash"], (shipped["rules_hash"], copied["rules_hash"])
    assert {x["id"]: x for x in copied["rules"]}["CODE-001"]["patterns"].keys() == {"org/stacks/stack-go"}  # labels stay in the output

    # The cache serves later runs with no network: the remote is gone, the pinned tag still loads.
    os.rename(bare, bare + ".gone")
    assert "ORG-001" in ids(use("    ref: v1\n    path: packs\n"))

    # Unreachable: a warning on a laptop, an error in validate mode (--strict) and in CI.
    out = use("    ref: v2\n    path: packs\n")
    assert "SEC-001" in ids(out) and "ORG-001" not in ids(out)
    assert any("could not be fetched" in w and "not loaded on this run" in w for w in out["warnings"]), out["warnings"]
    assert out["git_sources"][0]["error"] and "commit" not in out["git_sources"][0]
    # A git source that failed loads no rules, so it does not count as an org source.
    write(root, ".kitted/guardrails.yaml", f"sources:\n  - git: {url}\n    ref: v2\n    path: packs\n")
    alone = r.resolve("review", [], root, TODAY)
    assert ids(alone) == set() and any("no shipped packs loaded" in w for w in alone["warnings"]), alone["warnings"]
    try:
        r.resolve("review", [], root, TODAY, strict=True)
        raise AssertionError("strict run with an unreachable git source should fail")
    except r.ConfigError as e:
        assert "could not be fetched" in str(e), e
    os.environ["CI"] = "true"
    expect_error(root, "could not be fetched")
    del os.environ["CI"]
    os.rename(bare + ".gone", bare)

    # A cache entry that is a symlink is not trusted.
    dest = r.cache_dir(url, "v1")
    os.rename(dest, dest + ".real")
    os.symlink(dest + ".real", dest)
    write(root, ".kitted/guardrails.yaml", f"sources:\n  - git: {url}\n    ref: v1\n")
    expect_error(root, "not a folder you own")
    # A dangling symlink too: its target is gone, so os.stat would raise FileNotFoundError.
    os.rename(dest + ".real", dest + ".moved")
    expect_error(root, "not a folder you own")
    os.rename(dest + ".moved", dest + ".real")

    # Windows has no os.getuid: the cache path and the owner check must not crash there.
    getuid = os.getuid
    try:
        del os.getuid
        os.environ.pop(r.CACHE_ENV)
        assert os.path.basename(os.path.dirname(r.cache_dir(url, "v1"))) == "kitted-guardrail"
        os.environ[r.CACHE_ENV] = os.path.join(tmp, "cache")
        os.remove(dest)
        os.rename(dest + ".real", dest)
        assert "ORG-001" in ids(use("    ref: v1\n    path: packs\n"))  # owner check skipped, cache used
    finally:
        os.getuid = getuid
for k, val in saved_env.items():
    os.environ.pop(k, None)
    if val is not None:
        os.environ[k] = val

print("ok")
