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


def build(tag, output):
    kit = ROOT / 'kit'
    manifest = validate_source(kit)
    if not re.fullmatch(r'v\d+\.\d+\.\d+', tag) or tag != 'v' + manifest['version']:
        raise ValueError('tag must be vMAJOR.MINOR.PATCH and match kit/apm.yml')
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='agent-kit-pack-') as temp:
        stage = Path(temp) / 'package'
        stage.mkdir()
        shutil.copy2(kit / 'apm.yml', stage / 'apm.yml')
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
    args = parser.parse_args()
    build(args.version, args.output)
