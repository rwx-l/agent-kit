#!/usr/bin/env python3
"""Copy missing agent-kit project templates without overwriting project files."""
import argparse
from pathlib import Path
import shutil
import sys

TEMPLATES = Path(__file__).resolve().parents[1] / 'templates' / 'project'


def initialize(project, dry_run=False):
    root = project.resolve()
    if not root.is_dir():
        raise ValueError(f'project directory does not exist: {root}')
    planned = []
    for source in sorted(TEMPLATES.rglob('*')):
        if source.is_symlink():
            raise ValueError(f'symlink in template bundle: {source}')
        if not source.is_file():
            continue
        relative = source.relative_to(TEMPLATES)
        destination = root / relative
        for parent in destination.parents:
            if parent == root:
                break
            if parent.is_symlink() or (parent.exists() and not parent.is_dir()):
                raise ValueError(f'unsafe template destination parent: {parent}')
        if destination.exists() or destination.is_symlink():
            print(f'Skip existing: {relative}')
        else:
            planned.append((source, destination))
    # Preflight every destination before creating any files.
    for source, destination in planned:
        print(f'{"Would copy" if dry_run else "Copy"}: {destination.relative_to(root)}')
        if not dry_run:
            destination.parent.mkdir(parents=True, exist_ok=True)
            # Exclusive creation protects a file created since preflight.
            with destination.open('xb') as target, source.open('rb') as template:
                shutil.copyfileobj(template, target)
            destination.chmod(source.stat().st_mode & 0o777)
    print('Fill in {{PLACEHOLDERS}} before using the templates. No scripts were executed.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, default=Path.cwd())
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    try:
        initialize(args.project, args.dry_run)
    except (ValueError, OSError) as error:
        print(f'agent-kit: {error}', file=sys.stderr)
        sys.exit(1)
