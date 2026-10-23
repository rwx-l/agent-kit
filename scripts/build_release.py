#!/usr/bin/env python3
"""Build the release archive and SHA256SUMS without third-party dependencies."""
import argparse
import hashlib
import io
from pathlib import Path
import re
import tarfile

ROOT = Path(__file__).resolve().parents[1]


def build(version, output):
    if not re.fullmatch(r'v\d+\.\d+\.\d+', version):
        raise ValueError('version must be vMAJOR.MINOR.PATCH')
    declared = re.search(r'^version: (.+)$', (ROOT / 'kit/apm.yml').read_text(), re.M)[1]
    if version != 'v' + declared.strip():
        raise ValueError('tag must match kit/apm.yml version')
    for skill in (ROOT / 'kit/skills').glob('*/SKILL.md'):
        name = re.search(r'^name: (.+)$', skill.read_text(), re.M)[1].strip()
        if name != skill.parent.name:
            raise ValueError(f'skill name does not match directory: {skill}')
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f'agent-kit-{version}.tar.gz'
    with tarfile.open(archive, 'w:gz') as tar:
        for path in sorted((ROOT / 'kit').rglob('*')):
            if '__pycache__' in path.parts or path.suffix == '.pyc':
                continue
            if path.is_symlink():
                raise ValueError(f'symlinks are not supported: {path}')
            if path.is_file():
                tar.add(path, arcname=str(path.relative_to(ROOT)))
        tar.add(ROOT / 'scripts/install.py', arcname='install.py')
        data = (version + '\n').encode()
        info = tarfile.TarInfo('VERSION')
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    (output / 'SHA256SUMS').write_text(f'{checksum}  {archive.name}\n')
    return archive


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version')
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    args = parser.parse_args()
    build(args.version, args.output)
