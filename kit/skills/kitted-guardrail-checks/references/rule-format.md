# Rule format and configuration

## Rule files

A rule file is a list of rules, or a mapping with a `rules:` list and optional `patterns:`. A `path:` source is one `.yaml` file or a directory of them.

### Rules at the top level, data in subfolders

The resolver reads only the `.yaml` files at the top level of a `path:` directory. It never reads subfolders. Use subfolders for reference data that a rule points to, such as a catalog or a schema:

```
docs/standards/
  errors.yaml              # rules: loaded
  resources/
    error-catalog.csv      # data: read only by the grader, when a rule names it
```

```yaml
- id: ERR-001
  title: Error codes come from the catalog
  severity: MUST
  rule: Look up the code in `docs/standards/resources/error-catalog.csv` before adding a new one.
  why: Codes that are not in the catalog break the client error mapping.
```

Large data costs nothing on a run where its rule does not apply. `validate_pack.py --config` warns when a rule file sits in a subfolder, because it does not load.

```yaml
- id: PAY-001                  # required. Unique. Reuse a shipped id to replace that rule.
  title: Money is stored as integer minor units   # required. One line.
  severity: MUST               # required. MUST | SHOULD | MAY
  rule: |                      # required. What to do and not do. Short enough to quote whole.
    Store amounts as integer cents with an ISO 4217 currency code. Never use floats.
  why: Floats round, so sums drift by fractions of a cent.   # required. One sentence: the risk the rule prevents.
  phases: [plan, review]       # optional. Omit = every phase. Custom names allowed.
  paths: ["src/payments/**"]              # optional. Omit = every file.
  applies_when:                           # recommended. Situations in task words.
    - adding or changing a price, balance, or payment amount
  tags: [payments]                        # optional. Free text.
  skip_when: Display-only formatting code.            # optional. The false-positive guard.
  verify: Create a payment of 0.10 + 0.20 and expect 30 cents stored.   # optional. Evidence to look for at review.
  merges: [PAY-004]            # optional. Ids this rule absorbed. Retired ids are never reused.
```

The built-in phases are `plan` and `review`. A `phase:plan mode:inject` run makes a rule that lists `plan` become an acceptance criterion in the plan. Give a rule `[plan, review]` when a plan task must name it: a design or feature decision, such as a closed-by-default route or a timeout on a new call. Give it `[review]` when every task meets it anyway, such as type checks, commit format, or no swallowed errors. Keep the `plan` list short. A team pack can use other phase names for its own steps.

Rules without `id`, `title`, `severity`, or `rule`, or with an unknown severity, are skipped with a warning. The old `stacks:` field is no longer used and causes a warning: put stack-specific rules in their own file and list it as a source.

## Packs

A pack is a rule file for one topic or one stack. A shipped pack is `assets/<name>.yaml` and is listed as `- pack: <name>`:

- Baseline packs, one per topic: `baseline-contracts`, `baseline-domain`, `baseline-code` (CODE and TYPE), `baseline-observability`, `baseline-config`, `baseline-resilience`, `baseline-events`, `baseline-data`, `baseline-testing`, `baseline-security`, `baseline-auth`, `baseline-auth-db`, `baseline-local`
- Stack packs: `stack-go`, `stack-java`, `stack-typescript`, `stack-python`

A stack pack, or a pack you write for a framework, uses the mapping form:

```yaml
# docs/standards/stack-nestjs.yaml
rules:                     # optional. Rules for this stack only.
  - id: NEST-001
    title: Guards are registered globally
    severity: MUST
    rule: Register auth guards with APP_GUARD, not per controller.
    why: A per-controller guard is missing on the first controller someone forgets.
patterns:                  # optional. Detection signals attached to rules from any source, by id.
  AUTH-004:
    - "`@UseGuards` on individual controllers instead of a global guard"
    - "Not a violation: `@Public()` routes"
```

- Patterns extend a rule, not replace it. Use them to make a general rule specific to a stack instead of writing a duplicate rule.
- In the output, patterns are keyed by the name of the source that supplied them (`stack-go`, `stack-nestjs`).
- Entries that start with "Not a violation:" are false-positive guards.
- Patterns from your own files for an unknown or retired id are a warning. Shipped packs stay quiet when the target pack is not listed.

### Field meanings

| Field | Checked by | Effect |
|---|---|---|
| `phases` | resolver | Rule is dropped when the invoked phase is not listed |
| `paths` | resolver | Rule is dropped when no changed file matches any glob (`fnmatch`, `*` crosses `/`). Kept when no files are known |
| `patterns` | grader | Detection signals from packs, keyed by source name. The grader searches the changed files for them |
| `applies_when` | triage, grader | Rule is marked `N/A`, with a reason, when the work matches no entry |
| `skip_when` | triage, grader | Rule is marked `N/A` when the scope is entirely this case |
| `why` | grader, inject report | The risk the rule prevents. The grader uses it to judge edge cases that `applies_when` and `skip_when` do not cover. Required: `validate_pack.py` reports an error without it, and the resolver warns but still loads the rule |
| `verify` | grader, inject report | A check that proves the rule is met. The grader does not run it: it looks for evidence of it in the change, such as a test that makes the check. The inject report prints it, so the plan can turn it into a test |

Every rule that survives the resolver is triaged, and every rule that applies is graded PASS, FAIL, or N/A. `scripts/check.py` rejects the result until every rule has one, with evidence or a reason.

### Validate a pack

```
python3 scripts/validate_pack.py docs/standards/          # your files or directories
python3 scripts/validate_pack.py --shipped                 # the packs in assets/
python3 scripts/validate_pack.py --config                  # health check of .kitted/guardrails.yaml
```

`--config` loads the repo's config the way the resolver does. It prints each source with its rule count, validates every `path:` source, and reports resolver warnings, expired overrides, and rule files in subfolders. Run it after any change to the config or a rule file.

It reports errors (exit 1) for unparsable YAML, missing required fields, bad severity or id format, duplicate or retired ids, unknown field names, `stacks:`, non-list fields, and patterns for unknown rules. It warns when a rule replaces a shipped rule or has no `applies_when`.

### Writing good rules

- One behaviour per rule, so it can be suppressed alone.
- Give every rule a `why` in one sentence: the failure it prevents, not a restatement of the rule.
- Write `applies_when` in the words a task or plan would use, not in rule words.
- Put stack-specific rules and patterns in a stack pack, not in prose.
- Give `verify` a concrete action and an expected result.

## Sources and precedence

1. `sources:` in `.kitted/guardrails.yaml`, in list order, then its inline `rules:`
2. `sources:` in `.kitted/guardrails.local.yaml`, in list order, then its inline `rules:`

Each source is `- pack: <name>` (a shipped pack), `- path: <file or dir>` with an optional `name:`, or `- git: <url>` (a pack repo, see below). A rule with the same `id` in a later source replaces the earlier one, and the resolver lists replacements in `overridden`. List shipped packs first, so your rules can replace them.

- **No `sources:` key:** every `baseline-*` pack, plus the stack packs whose marker file is in the repo root (`go.mod`, `pom.xml`, `build.gradle`, `tsconfig.json`, `pyproject.toml`, `requirements.txt`, `setup.py`).
- **A `sources:` key:** exactly what is listed. There is no detection. If no `pack:` entry is listed, the resolver warns on every run.
- `resolve.py --suggest` prints the default list for this repo as a `sources:` block, to paste and edit.
- Inline `rules:` in a config file use this file's rule format and load as the source `.kitted/guardrails.yaml` (or `.kitted/guardrails.local.yaml`). Use them for one or two rules; put more in a `path:` source.
- The old `include_baseline`, `stacks`, `severity`, and `suppress` keys fail with a hint.

## Org standards

Org standards are packs shipped in swee-skills (`assets/<name>.yaml`), listed as `- pack: <name>`. To add one, add or extend a pack in swee-skills and run `validate_pack.py` on it. Repo rules go in `path:` sources after the packs, and a repo rule with the same `id` replaces the org rule.

## Git sources

A pack repo shared by several repos loads as a `git:` source:

```yaml
- git: 
  ref: v1.2.0          # required: tag, commit SHA, or branch
  path: packs          # optional: subfolder that holds the pack files
  pack: [baseline/*, stacks/stack-go]   # optional: pack ids or globs; default the root files
  name: team           # optional: report label; default the repo name
```

- A pack id is a `.yaml` file's path from the repo root (or from `path:`), without `.yaml`: `team-api` at the root, `baseline/baseline-auth` one folder down. Deeper folders are data. Dotfiles and dot-folders are skipped.
- Each `pack:` entry is an exact id or an `fnmatch` glob (`baseline/*`). Packs load in list order, a glob's matches in name order, and a pack two entries match loads once. Each loads as the source `<name>/<id>`. An entry that matches no pack is an error.
- With no `pack:`, the root files load as one source. A repo with packs only in folders, such as engineering-guardrails, needs `pack:`.
- A pasted folder URL (`.../-/tree/<ref>/<path>`) fills `ref` and `path`. A ref with a `/` needs explicit `ref:` and `path:`.
- The first run shallow-clones into a cache per URL and ref (`$SWEE_GUARDRAILS_CACHE`, else the temp folder). Later runs read the cache. A branch stays at the commit first cached; `--config` reports when it is behind. Pin a tag.
- Fetch failure: an error with `--strict` (validate mode), when `CI` is set, and in `--config`. Otherwise a warning, and the run continues without the source.
- The resolver output lists each git source under `git_sources` with its `url`, `ref`, and `commit`, or `error`.

## Overrides

Each entry under `overrides:` changes loaded rules. See `assets/guardrails.example.yaml`:

```yaml
overrides:
  - id: TEST-002
    severity: MUST
    reason: Integration bugs caused 3 incidents this quarter (#51)
  - id: SEC-004
    suppress: true
    reason: Legacy module, migration tracked in #412
    paths: ["src/legacy/*"]
    until: 2026-12-31
```

- `id` and `reason` are required. The resolver exits 1 without them.
- Set `severity` (MUST, SHOULD, MAY), `suppress: true`, or both. `severity` never turns a rule off. `suppress: false` or no `suppress` leaves the rule on. An entry with neither is an error.
- `id` is an exact id or a wildcard: `OBS-*` (a whole pack), `AUTH-00?` (one character), `LOCAL-00[23]` (a set). Matching is case-sensitive. The output lists the ids a wildcard `matched`. A pattern that matches nothing is a warning.
- `until` past today skips the entry and lists it in `expired_overrides`.
- `paths` works only with `suppress: true`. It keeps the rule but tells reviewers to skip findings in those files. If every changed file matches, the rule is dropped.
- Entries apply in order, team file first, then the local file. A later severity wins.
- In validate mode (`--strict`), a local entry cannot suppress a MUST rule or lower it to SHOULD or MAY. The local file is not committed, so no reviewer sees it. The rule is graded as the team file sets it, and the report lists the entry under "Ignored". Put a real exception in `.kitted/guardrails.yaml`. Inject mode still applies local entries.

The summary lists every entry in `severity_changed` or `suppressed` with its reason, so reviewers see what changed and why. It also prints `Rules hash`: a fingerprint of every rule after overrides. If the hash changes between two runs on one MR, the standards changed, not only the code. A recheck refuses to run when the hash changed since the last full check.
