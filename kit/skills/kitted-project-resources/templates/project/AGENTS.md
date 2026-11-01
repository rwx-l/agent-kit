# Agent instructions

{{PROJECT_NAME}}: {{ONE_SENTENCE_DESCRIPTION}}

Stack: {{STACK_LINE}} — bootstrapped from {{STACK_SPEC}}

## Start here

1. Run `bash init.sh`. It installs dependencies, starts local services, prepares the database, and starts the app; run it as a background task. `bash init.sh --smoke` does the same, checks that the app answers, and exits. Fix any failure it reports before you change code.
2. {{LOCAL_ENV}}

## Load context when you need it

Read these when the task calls for them, not all at the start. For a folder, list or grep the titles first, then read only the files that apply.

| When you are | Read |
|---|---|
| Installing or running the project, or changing setup commands | [README.md](README.md): keep its Installation and Running sections consistent with `init.sh` |
| Naming something, or writing a spec or a test | [CONTEXT.md](CONTEXT.md): the domain terms. Use the same names in code, tests, and docs |
| Adding or moving a module, a service, a route, or a data flow | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| About to change a pattern that looks odd, or choosing between designs | [docs/adr/](docs/adr/): grep the titles |
| Starting work in an area, or stuck on a failure that makes no sense | `docs/learnings/`: grep for the topic |
| Building or reviewing a feature | Its spec in `docs/specs/` and its plan in `docs/plans/` |
| Adding a capability that needs a pattern this project hasn't used yet (background jobs, webhooks, an external integration, a new protocol) | {{STACK_SPEC}}: its conditional sections for that pattern (e.g. "For async apps", "For libraries"). Keep the complete adopted spec in the project; apply conditional sections as capabilities are added |
{{ADDITIONAL_REFERENCES}}

For projects with responsive application UI, record the adopted UI/UX profile
and design-system paths in the table above. When using agent-kit's profile,
read its entry point and only the topic files relevant to the change. Preserve
the project's design system, distinguish required outcomes from defaults, and
use the profile's validation checklist for UI changes. If the profile is not
adopted, follow the project's existing UI standards.

## How to work

1. Read the spec and the code it touches before you change anything.
2. Use test-driven development. For each behaviour, write a failing test, run it and see it fail, write the minimum code to pass, then refactor.
3. Every Given/When/Then in the spec has a test in the right layer of `## Tests`. Name the test for the behaviour (`rejects a title over 100 characters`), not the requirement id: ids change when the spec does, and the plan already maps each requirement to its test.
4. Test the edges, not only the happy path: empty, zero, negative, maximum, malformed input, and a missing or wrong role.
5. When a rule forbids duplicates or conflicts (double booking, double approval), test it with parallel requests against the real database.
6. Validate input at each trust boundary with {{VALIDATION_LIB}}, pass typed values internally, and enforce domain invariants where state changes.
7. Follow the existing structure:
{{STRUCTURE}}
8. Commit with conventional commit messages (`feat: ...`, `fix: ...`, `test: ...`). Never push to `{{DEFAULT_BRANCH}}`.
9. Record a decision that is hard to reverse as an ADR in [docs/adr/](docs/adr/).

## Container images

Default to Docker Hardened Images (`dhi.io`, or an organization mirror) for application images, build stages, containerized CI jobs, Dev Containers, and test services. Use matching dev/build and minimal runtime variants, pin verified tags and digests, and run the application as non-root. Read `references/container-images.md` in the installed `kitted-project-resources` skill for registry authentication and migration details. Document a compatibility exception when no suitable DHI exists; do not silently fall back because credentials are missing.

## Secure and defensive coding

Follow the mandatory secure and defensive coding requirements in `{{STACK_SPEC}}`.
Validate untrusted data at boundaries, enforce authorization and domain invariants
on the server, fail closed, parameterize queries, protect secrets, and bound work
with documented deadlines and resource limits. Handle failures and cancellation
explicitly; a timeout does not prove a remote side effect stopped.
For security-sensitive changes, test rejected inputs, forbidden access, dependency
failure, and concurrency/replay where applicable. Include the adopted stack's
lint, strict type checks, and relevant security tests in local verification and CI.
Record the applicable controls and verification evidence for changed boundaries.
Run secret, dependency, and static security scans with blocking thresholds in CI;
document exceptions with an owner, compensating controls, and a review/expiry date.

## Tests

The regression suite is every layer below. Add a layer when the project gains one (contract, visual, accessibility): say where it lives, the command, and the rule, and add the command to `## Verify before you finish`.

{{TEST_LAYERS}}

## Check the running app

How to see a change work in the app started by `bash init.sh`, and capture evidence for the MR in `.kitted/runs/evidence/`. Extend this when the project gains a surface.

{{APP_CHECKS}}

## Verify before you finish

Run all of these and fix every failure before you say you are done:

```
{{VERIFY_CMDS}}
```

{{VERIFY_NOTES}}

{{LOAD_TEST}}

## Standards

Copy adopted stack specifications wholesale into `docs/standards/` (or the
project's established standards location) and link them here through
`{{STACK_SPEC}}`. Retain conditional sections for future capabilities. Apply
shared tooling baselines from the start; for Python, this includes the complete
Ruff configuration and both lint and formatting checks in `{{VERIFY_CMDS}}`
and CI. Record intentional deviations and the source kit revision alongside
the adopted specification.

The engineering rules are in the kitted-guardrail-checks packs, selected in `.kitted/guardrails.yaml`. The workflow skills apply them at plan and review. Ask `/kitted-guardrail-checks` which rules apply, or to add, suppress, or tighten one.
