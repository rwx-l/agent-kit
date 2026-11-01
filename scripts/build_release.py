#!/usr/bin/env python3
"""Build an APM-native release from the publishable kit, in an isolated directory."""
import argparse
import hashlib
from importlib.metadata import version as installed_version
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

import yaml

ROOT = Path(__file__).resolve().parents[1]
APM_VERSION = '0.35.0'
APM = str(Path(sys.executable).parent / ('apm.exe' if sys.platform == 'win32' else 'apm'))


def run_apm(*args, cwd):
    if installed_version('apm-cli') != APM_VERSION:
        raise ValueError(f'install requirements-dev.txt; APM {APM_VERSION} is required')
    return subprocess.run([APM, *args], cwd=cwd, check=True)


def validate_source(kit):
    manifest = yaml.safe_load((kit / 'apm.yml').read_text())
    if manifest.get('includes') != ['skills/'] or manifest.get('dependencies') != {}:
        raise ValueError('release must include only skills/ with no external dependencies')
    for path in kit.rglob('*'):
        if path.is_symlink():
            raise ValueError(f'symlinks are not publishable: {path}')
    for skill in (kit / 'skills').glob('*/SKILL.md'):
        fields = yaml.safe_load(skill.read_text().split('---', 2)[1])
        if fields['name'] != skill.parent.name:
            raise ValueError(f'skill name does not match directory: {skill}')
    return manifest


def release_tag(version, run_number):
    """Give each workflow run a distinct patch within the manifest's release line."""
    if not re.fullmatch(r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)', version):
        raise ValueError('manifest version must be MAJOR.MINOR.PATCH')
    if isinstance(run_number, bool) or not isinstance(run_number, int) or run_number < 1:
        raise ValueError('run number must be a positive integer')
    major, minor, patch = map(int, version.split('.'))
    return f'v{major}.{minor}.{patch + run_number}'


def build(tag, output, *, run_number=None):
    kit = ROOT / 'kit'
    manifest = validate_source(kit)
    expected = release_tag(manifest['version'], run_number) if run_number is not None else 'v' + manifest['version']
    if not re.fullmatch(r'v\d+\.\d+\.\d+', tag) or tag != expected:
        raise ValueError('tag must be vMAJOR.MINOR.PATCH and match kit/apm.yml')
    manifest['version'] = tag.removeprefix('v')
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='agent-kit-pack-') as temp:
        stage = Path(temp) / 'package'
        stage.mkdir()
        (stage / 'apm.yml').write_text(yaml.safe_dump(manifest, sort_keys=False))
        shutil.copytree(kit / 'skills', stage / 'skills',
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        # APM needs a producer lockfile to emit pack.bundle_files integrity hashes.
        run_apm('lock', cwd=stage)
        # APM 0.35.0 otherwise records the invalid 'minimal' pseudo-target on a
        # clean producer. Use its supported flag until that upstream bug is fixed.
        run_apm('pack', '--archive', '--target', 'all', '-o', str(Path(temp) / 'dist'), cwd=stage)
        archive = Path(temp) / 'dist' / f"agent-kit-{manifest['version']}.zip"
        with zipfile.ZipFile(archive) as bundle:
            prefix = f"agent-kit-{manifest['version']}/"
            if any(not name.startswith(prefix) for name in bundle.namelist()):
                raise ValueError('unexpected archive root')
            names = {name.removeprefix(prefix) for name in bundle.namelist()}
            if not {'plugin.json', 'apm.lock.yaml'} <= names:
                raise ValueError('APM bundle is missing its manifests')
            if any(not n.startswith('skills/') and n not in {'plugin.json', 'apm.lock.yaml'} for n in names):
                raise ValueError('unexpected content outside skills/ in APM bundle')
            lock = yaml.safe_load(bundle.read(prefix + 'apm.lock.yaml'))
            hashes = lock['pack']['bundle_files']
            files = {n for n in names if not n.endswith('/') and n != 'apm.lock.yaml'}
            if set(hashes) != files:
                raise ValueError('APM integrity manifest does not cover every bundled file')
            for name, expected in hashes.items():
                if hashlib.sha256(bundle.read(prefix + name)).hexdigest() != expected.removeprefix('sha256:'):
                    raise ValueError(f'APM bundle hash mismatch: {name}')
        destination = output / archive.name
        shutil.copy2(archive, destination)
    checksum = hashlib.sha256(destination.read_bytes()).hexdigest()
    (output / 'SHA256SUMS').write_text(f'{checksum}  {destination.name}\n')
    return destination


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version')
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    parser.add_argument('--run-number', type=int, help='Build the automatic patch version for this workflow run')
    args = parser.parse_args()
    build(args.version, args.output, run_number=args.run_number)
