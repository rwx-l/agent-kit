---
name: kitted-project-resources
description: Find agent-kit's shared engineering specifications or copy starter project templates when the user asks to bootstrap a project. Use only the specifications relevant to the current task.
---

# Project resources

This skill carries the shared specifications, platform guidance, and optional project templates. Paths below are relative to this skill's directory, not the consuming project's root. APM installs these files with the skill.

## Specifications

Read the relevant document when planning or implementing that surface:

- [Application surfaces](specs/app-surfaces-spec.md)
- [Data modelling](specs/data-modelling-spec.md)
- [Data visualization](specs/data-viz-spec.md)
- [Next.js frontend](specs/nextjs-frontend-spec.md)
- [Python backend](specs/python-backend-spec.md)
- [UI and UX](specs/ui-ux-spec.md)

Follow the consuming project's adopted standards when they differ. Refer to [platform detection](references/platform.md) for GitHub and GitLab CLI differences.

## Container images

Use [Docker Hardened Images by default](references/container-images.md) for application, build, CI, development, and test-service images. Follow the guide for variant selection, digest pinning, registry authentication, and documented compatibility exceptions.

## Optional project templates

Only when the user requests project initialization, run the helper from this installed skill:

```bash
python3 <skill-dir>/scripts/init_project.py --project <project-root> --dry-run
python3 <skill-dir>/scripts/init_project.py --project <project-root>
```

The helper copies missing files from `templates/project/` and skips existing files. It does not install dependencies or run copied scripts. Fill in the `{{PLACEHOLDERS}}` before adopting the generated instructions or executing `init.sh`. The project owns the copied files; APM updates only the bundled template sources.
