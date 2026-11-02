---
name: kitted-project-resources
description: Find agent-kit's shared engineering specifications or copy starter project templates when the user asks to bootstrap a project. Use only the specifications relevant to the current task.
---

# Project resources

This skill carries the shared specifications, platform guidance, and optional project templates. Paths below are relative to this skill's directory, not the consuming project's root. APM installs these files with the skill.

## Specifications

Read the relevant document when planning or implementing that surface:

- [Application surfaces](specs/app-surfaces-spec.md)
- [Auth/DB design](specs/auth-db-design-spec.md) — relevant sections for explanations, small edits, planning, implementation, and review; apply the adopted project profile.
- [Data modelling](specs/data-modelling-spec.md)
- [Data visualization](specs/data-viz-spec.md)
- [Next.js frontend](specs/nextjs-frontend-spec.md)
- [Python backend](specs/python-backend-spec.md)
- [UI and UX](specs/ui-ux-spec.md)

Follow the consuming project's adopted standards when they differ. Refer to [platform detection](references/platform.md) for GitHub and GitLab CLI differences.

## Adopting specifications

When bootstrapping a project or adopting a stack specification, copy each
applicable specification wholesale into the project's engineering standards
location (default: `docs/standards/`), preserve its relative reference links,
and link it from `AGENTS.md`. Do not transfer only the sections needed for the
initial feature. Record the source path and agent-kit revision alongside the
copy so updates can be reviewed against local changes. Preserve existing
project-owned standards when refreshing a copy.

Apply the shared baseline immediately, including tooling configuration and
verification commands. Conditional sections remain available for later growth;
implement them when the project gains that capability. For Python, adopt the
complete Ruff configuration in section 2, adapting package names, paths, and
Python target version, and enforce both lint and formatting checks locally and
in CI. Record any intentional deviation in the project's standards.

Establish a repeatable CLI type-check command when adopting Python and document how it relates to editor Pylance/Pyright diagnostics. Ruff is a separate lint/format check. Track existing type errors separately; do not install or reconfigure a checker during a comment edit.

The optional template helper below copies starter files only; specification
adoption and tooling configuration are separate steps.

## Container images

Use [Docker Hardened Images by default](references/container-images.md) for application, build, CI, development, and test-service images. Follow the guide for variant selection, digest pinning, registry authentication, and documented compatibility exceptions.

## Optional project templates

Only when the user requests project initialization, run the helper from this installed skill:

```bash
python3 <skill-dir>/scripts/init_project.py --project <project-root> --dry-run
python3 <skill-dir>/scripts/init_project.py --project <project-root>
```

The helper copies missing files from `templates/project/` and skips existing files. It does not install dependencies or run copied scripts. Fill in the `{{PLACEHOLDERS}}` before adopting the generated instructions or executing `init.sh`. The project owns the copied files; APM updates only the bundled template sources.
