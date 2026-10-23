#!/usr/bin/env python3
"""Validate kitted-guardrail rule packs before you commit them.

Usage:
  python3 validate_pack.py <pack.yaml | dir> [...]
  python3 validate_pack.py --shipped            validate every pack in assets/
  python3 validate_pack.py --config [--root .]  health check the repo's .kitted/guardrails.yaml

Checks each file:
  - YAML parses; top level is a list of rules, or a mapping with `rules` and/or `patterns`
  - every rule has id, title, severity, rule, and why; severity is MUST, SHOULD, or MAY
  - ids look like ABC-001, are unique across the given files and the shipped packs,
    and do not reuse an id that a shipped rule retired in `merges`
  - field names are known (catches typos such as `applies-when`); `stacks:` is no longer used
  - `phases`, `paths`, `applies_when`, `tags`, `merges` are lists; `patterns` map ids to lists
  - `patterns` point at ids that exist in the given files or the shipped packs

Output: one line per problem. Exit 1 if any error, 0 if only warnings or clean.
"""

import argparse
import importlib.util
import os
import re
import sys

spec = importlib.util.spec_from_file_location("resolve", os.path.join(os.path.dirname(__file__), "resolve.py"))
assert spec and spec.loader
resolve = importlib.util.module_from_spec(spec)
spec.loader.exec_module(resolve)

ID = re.compile(r"^[A-Z]+-\d{3}$")
FIELDS = {"id", "title", "severity", "rule", "why", "phases", "paths", "applies_when", "skip_when",
          "verify", "tags", "merges"}
LISTS = ("phases", "paths", "applies_when", "tags", "merges")
TOP = {"rules", "patterns"}


def rules_of(data):
    return (data.get("rules") or []) if isinstance(data, dict) else (data or [])


def shipped_ids(exclude):
    ids, retired = {}, set()
    for p in resolve.PACKS:
        f = resolve.pack_file(p)
        if os.path.abspath(f) in exclude:
            continue
        for r in rules_of(resolve.load_yaml(f)):
            if isinstance(r, dict) and r.get("id"):
                ids[r["id"]] = os.path.relpath(f)
                retired |= set(r.get("merges") or [])
    return ids, retired


def validate(files):
    errors, warnings = [], []
    exclude = {os.path.abspath(f) for f in files}
    known, retired = shipped_ids(exclude)
    seen, pattern_refs = {}, []

    for f in files:
        rel = os.path.relpath(f)
        try:
            data = resolve.load_yaml(f)
        except Exception as e:  # yaml.YAMLError, OSError
            errors.append(f"{rel}: cannot parse: {e}")
            continue
        if isinstance(data, dict):
            for k in set(data) - TOP:
                errors.append(f"{rel}: unknown top-level key `{k}` (allowed: rules, patterns)")
            pats = data.get("patterns") or {}
            if not isinstance(pats, dict):
                errors.append(f"{rel}: `patterns` must map rule ids to lists of strings")
            else:
                for rid, lst in pats.items():
                    if not isinstance(lst, list) or not all(isinstance(x, str) for x in lst):
                        errors.append(f"{rel}: patterns for {rid} must be a list of strings")
                    pattern_refs.append((rel, rid))
        elif data is not None and not isinstance(data, list):
            errors.append(f"{rel}: top level must be a list of rules, or a mapping with `rules`/`patterns`")
            continue

        for i, r in enumerate(rules_of(data)):
            where = f"{rel}: rule #{i + 1}"
            if not isinstance(r, dict):
                errors.append(f"{where}: must be a mapping")
                continue
            rid = r.get("id")
            where = f"{rel}: {rid or f'rule #{i + 1}'}"
            for k in resolve.REQUIRED:
                if not r.get(k):
                    errors.append(f"{where}: missing `{k}`")
            if r.get("severity") and r["severity"] not in resolve.SEVERITIES:
                errors.append(f"{where}: severity must be one of {', '.join(resolve.SEVERITIES)}, got {r['severity']!r}")
            if rid and not ID.match(str(rid)):
                errors.append(f"{where}: id must look like ABC-001")
            if rid in seen:
                errors.append(f"{where}: duplicate id, also in {seen[rid]}")
            elif rid in known:
                warnings.append(f"{where}: replaces shipped rule in {known[rid]} (fine if intended; list this source after it)")
            if rid in retired:
                errors.append(f"{where}: reuses a retired id. Pick a new id")
            if rid:
                seen[rid] = rel
            if "stacks" in r:
                errors.append(f"{where}: `stacks:` is no longer used. Put stack-specific rules in their own pack file")
            for k in set(r) - FIELDS - {"stacks"}:
                errors.append(f"{where}: unknown field `{k}`")
            for k in LISTS:
                if k in r and not isinstance(r[k], list):
                    errors.append(f"{where}: `{k}` must be a list")
            if not r.get("applies_when"):
                warnings.append(f"{where}: no `applies_when`; triage cannot mark it N/A precisely")
            if not r.get("why"):
                errors.append(f"{where}: missing `why` (one sentence: the risk the rule prevents)")

    for rel, rid in pattern_refs:
        if rid not in seen and rid not in known:
            errors.append(f"{rel}: patterns for unknown rule {rid}")
    return errors, warnings


def nested_rule_files(path):
    """Rule-shaped .yaml files in subfolders of a `path:` source. The resolver reads only the top
    level, so these never load. Subfolders hold data that rules point to, not rules."""
    found = []
    if not os.path.isdir(path):
        return found
    for top in sorted(os.listdir(path)):
        sub = os.path.join(path, top)
        if not os.path.isdir(sub):
            continue
        for dirpath, _, names in os.walk(sub):
            for n in sorted(names):
                if not n.endswith((".yaml", ".yml")):
                    continue
                f = os.path.join(dirpath, n)
                try:
                    rules = rules_of(resolve.load_yaml(f))
                except Exception:
                    continue
                if isinstance(rules, list) and any(isinstance(r, dict) and r.get("id") and r.get("rule") for r in rules):
                    found.append(f)
    return found


def check_config(root):
    """Health check for the repo's config: each source and its rule count, resolver warnings,
    expired overrides, errors in `path:` and `git:` sources, rule files the resolver cannot see,
    and git sources whose cached ref is behind upstream. A git source that cannot be fetched is an
    error here, as it is in validate mode."""
    out = resolve.resolve("review", [], root, resolve.datetime.date.today())
    fetch_errors = [f"git source {g['url']} at {g['ref']} could not be fetched: {g['error']}"
                    for g in out["git_sources"] if "error" in g]
    errors, warnings = [], [w for w in out["warnings"] if "could not be fetched" not in w]
    warnings += [f"override {e['id']} expired on {e['until']}. Remove it or extend `until`"
                 for e in out["expired_overrides"]]
    paths = []
    for name in ("guardrails.yaml", "guardrails.local.yaml"):
        for s in resolve.load_config(root, name).get("sources") or []:
            if isinstance(s, dict) and "path" in s and "git" not in s:  # a git `path:` is inside the repo
                p = os.path.expanduser(s["path"])
                paths.append(p if os.path.isabs(p) else os.path.join(root, p))
    loaded_gits = [g for g in out["git_sources"] if "commit" in g]
    files = [f for p in paths for f in resolve.rule_files(p)]
    # Each git file the run loaded, once: entries that share a URL and ref share one checkout.
    files += [f for f in dict.fromkeys(os.path.join(g["cache"], rel) for g in loaded_gits for rel in g["files"])
              if f not in files]
    if files:
        errors, more = validate(files)
        # The resolver lists each real replacement in `overridden`. A shipped id that is not
        # loaded here is not a replacement (a pack repo can hold copies of the shipped packs).
        warnings += [w for w in more if "replaces shipped rule" not in w]
    for p in paths:
        for f in nested_rule_files(p):
            warnings.append(f"{os.path.relpath(f, root)}: rule file in a subfolder is not loaded. "
                            f"Move it to the top level of {os.path.relpath(p, root)}")
    # In a pack repo, files one folder down are packs (`baseline/baseline-auth`). Deeper is never loaded.
    for cache in dict.fromkeys(g["cache"] for g in loaded_gits):
        for top in sorted(os.listdir(cache)):
            if not top.startswith(".") and os.path.isdir(os.path.join(cache, top)):
                for f in nested_rule_files(os.path.join(cache, top)):
                    warnings.append(f"{os.path.relpath(f, cache)} in a git source: rule file two folders down "
                                    f"is not loaded. Move it to {top}/")
    print(f"Sources ({'detected, no `sources:` key' if out['default_sources'] else '.kitted/guardrails.yaml'}):")
    for label, n in out["loaded"].items():
        print(f"  {label:<40} {n} rule(s)")
    for g in loaded_gits:
        try:
            now = resolve.upstream_commit(g["url"], g["ref"])
        except resolve.FetchError as e:
            warnings.append(f"git source {g['label']}: cannot check upstream: {e}")
            now = None
        state = ("pinned to a commit" if now is None else "up to date" if now == g["commit"] else "behind upstream")
        print(f"  {g['label']} @ {g['ref']}: {g['commit'][:12]}, {state}")
        if state == "behind upstream":
            warnings.append(f"git source {g['label']}: the cached {g['ref']} is {g['commit'][:12]}, upstream is "
                            f"{now[:12]}. To update, delete the cache folder {g['cache']} and run again. "
                            "Pin a tag so every machine grades the same rules.")
    print(f"Rules after overrides (phase review): {len(out['rules'])}, suppressed: {len(out['suppressed'])}")
    return errors + fetch_errors, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="*", help="pack files or directories of .yaml files")
    ap.add_argument("--shipped", action="store_true", help="validate every pack in assets/")
    ap.add_argument("--config", action="store_true", help="health check for .kitted/guardrails.yaml in --root")
    ap.add_argument("--root", default=".", help="repository root, for --config")
    a = ap.parse_args()
    if a.config:
        try:
            errors, warnings = check_config(a.root)
        except (resolve.ConfigError, resolve.yaml.YAMLError) as e:
            print(f"ERROR   {e}")
            sys.exit(1)
        for e in errors:
            print(f"ERROR   {e}")
        for w in warnings:
            print(f"WARNING {w}")
        print(f"{len(errors)} error(s), {len(warnings)} warning(s)")
        sys.exit(1 if errors else 0)
    files = [resolve.pack_file(p) for p in resolve.PACKS] if a.shipped else []
    try:
        for p in a.paths:
            files += resolve.rule_files(p)
    except resolve.ConfigError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    if not files:
        ap.error("give pack files or directories, or --shipped")
    errors, warnings = validate(files)
    for e in errors:
        print(f"ERROR   {e}")
    for w in warnings:
        print(f"WARNING {w}")
    print(f"{len(files)} file(s): {len(errors)} error(s), {len(warnings)} warning(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
