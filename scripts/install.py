#!/usr/bin/env python3
"""Install or update a pinned agent-kit GitHub release. Requires Python 3.10+."""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tarfile
import tempfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def safe_path(root, name):
    path = PurePosixPath(name)
    if path.is_absolute() or '..' in path.parts or not path.parts or '\\' in name:
        raise ValueError(f'unsafe path: {name}')
    result = root.joinpath(*path.parts)
    for part in (result, *result.parents):
        if part == root:
            break
        if part.is_symlink():
            raise ValueError(f'symlink destination: {name}')
        if part != result and part.exists() and not part.is_dir():
            raise ValueError(f'parent is not a directory: {name}')
    if not result.resolve().is_relative_to(root):
        raise ValueError(f'path escapes project: {name}')
    return result


def install(archive, checksum, project, agent=None, templates=False, dry_run=False):
    expected = dict((line.split()[1], line.split()[0]) for line in checksum.read_text().splitlines() if line.strip())
    if expected.get(archive.name) != digest(archive.read_bytes()):
        raise ValueError('archive checksum mismatch or missing checksum entry')
    files = {}
    with tarfile.open(archive, 'r:gz') as tar:
        for member in tar:
            name = member.name
            parts = PurePosixPath(name).parts
            if member.isdir():
                continue
            if (not member.isfile() or name.startswith('/') or '..' in parts
                    or '\\' in name or name in files):
                raise ValueError(f'unsafe or duplicate archive entry: {name}')
            if name not in ('VERSION', 'install.py') and not name.startswith('kit/'):
                raise ValueError(f'unexpected archive entry: {name}')
            files[name] = (tar.extractfile(member).read(), member.mode & 0o777)
    version = files['VERSION'][0].decode().strip()
    if not re.fullmatch(r'v\d+\.\d+\.\d+', version):
        raise ValueError('invalid release version')
    root = project.resolve()
    manifest_path = safe_path(root, '.agent-kit/manifest.json')
    old = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    agent = agent or old.get('agent', 'both')
    if old and old['agent'] != agent:
        raise ValueError('keep the installed agent selection when updating')
    destinations = {'.agent-kit/install.py': files['install.py']}
    template_files = {}
    dirs = {'codex': ['.agents/skills'], 'claude': ['.claude/skills'],
            'both': ['.agents/skills', '.claude/skills']}[agent]
    for name, payload in files.items():
        if name.startswith('kit/skills/'):
            relative = name.removeprefix('kit/skills/')
            data, mode = payload
            if relative.endswith('/SKILL.md'):
                # Keep packaged relative references intact and locate shared specs explicitly.
                text = data.decode()
                split = text.split('---', 2)
                if len(split) == 3:
                    split[2] = '\n\nShared agent-kit specifications are in `.agent-kit/specs/` relative to the project root. Resolve named `*-spec.md` references there.\n' + split[2]
                    data = '---'.join(split).encode()
            for directory in dirs:
                destinations[f'{directory}/{relative}'] = (data, mode)
        elif name.startswith('kit/specs/'):
            destinations['.agent-kit/specs/' + name.removeprefix('kit/specs/')] = payload
        elif templates and name.startswith('kit/templates/project/'):
            template_files[name.removeprefix('kit/templates/project/')] = payload
    previous = old.get('files', {})
    conflicts = []
    for name in sorted(set(previous) | set(destinations)):
        path = safe_path(root, name)
        if path.exists():
            current = digest(path.read_bytes()) if path.is_file() else None
            new_hash = digest(destinations[name][0]) if name in destinations else None
            if current != previous.get(name) and current != new_hash:
                conflicts.append(name)
    if conflicts:
        raise ValueError('local changes or unmanaged files conflict; no files changed:\n' + '\n'.join(conflicts))
    # Preflight template paths as well before writing anything.
    for name in template_files:
        safe_path(root, name)
    print(f'{"Would install" if dry_run else "Installing"} {version} for {agent}: {len(destinations)} managed files')
    if dry_run:
        return
    for name in set(previous) - set(destinations):
        safe_path(root, name).unlink(missing_ok=True)
    for name, (data, mode) in destinations.items():
        path = safe_path(root, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(mode)
    for name, (data, mode) in template_files.items():
        path = safe_path(root, name)
        if path.exists():
            print(f'Skipped existing template: {name}')
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(mode)
    manifest_path.write_text(json.dumps({'version': version, 'agent': agent,
        'files': {name: digest(data) for name, (data, _) in destinations.items()}}, indent=2, sort_keys=True) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--version', help='pinned GitHub release tag, e.g. v0.1.2')
    source.add_argument('--archive', type=Path, help='already downloaded release archive')
    parser.add_argument('--checksum', type=Path, help='SHA256SUMS; required with --archive')
    parser.add_argument('--repo', default='xavieryeo/agent-kit')
    parser.add_argument('--project', type=Path, default=Path.cwd())
    parser.add_argument('--agent', choices=['codex', 'claude', 'both'])
    parser.add_argument('--templates', action='store_true', help='copy missing project templates')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.archive and not args.checksum:
        parser.error('--archive requires --checksum')
    with tempfile.TemporaryDirectory() as temp:
        archive, checksum = args.archive, args.checksum
        if args.version:
            if not re.fullmatch(r'v\d+\.\d+\.\d+', args.version):
                parser.error('--version must be vMAJOR.MINOR.PATCH')
            name = f'agent-kit-{args.version}.tar.gz'
            subprocess.run(['gh', 'release', 'download', args.version, '--repo', args.repo,
                            '--pattern', name, '--pattern', 'SHA256SUMS', '--dir', temp], check=True)
            archive, checksum = Path(temp) / name, Path(temp) / 'SHA256SUMS'
        install(archive, checksum, args.project, args.agent, args.templates, args.dry_run)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, tarfile.TarError, subprocess.CalledProcessError) as error:
        print(f'agent-kit: {error}', file=sys.stderr)
        sys.exit(1)
