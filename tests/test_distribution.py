import hashlib
import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path
import tarfile
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


builder = load('build_release')
installer = load('install')


class DistributionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.project = self.base / 'project'
        self.project.mkdir()
        import re
        self.version = 'v' + re.search(r'^version: (.+)$', (ROOT / 'kit/apm.yml').read_text(), re.M)[1]
        self.archive = builder.build(self.version, self.base / 'dist')
        self.checksum = self.archive.parent / 'SHA256SUMS'

    def install(self, **kwargs):
        installer.install(self.archive, self.checksum, self.project, **kwargs)

    def repack(self, transform):
        with tarfile.open(self.archive) as tar:
            entries = [(member, tar.extractfile(member).read()) for member in tar]
        with tarfile.open(self.archive, 'w:gz') as tar:
            for member, data in transform(entries):
                member.size = len(data)
                tar.addfile(member, io.BytesIO(data))
        self.checksum.write_text(f'{hashlib.sha256(self.archive.read_bytes()).hexdigest()}  {self.archive.name}\n')

    def test_install_repeat_and_templates(self):
        (self.project / 'README.md').write_text('my project')
        self.install(templates=True)
        self.install(templates=True)
        self.assertEqual((self.project / 'README.md').read_text(), 'my project')
        self.assertTrue((self.project / 'AGENTS.md').is_file())
        self.assertTrue((self.project / '.agent-kit/specs/app-surfaces-spec.md').is_file())
        for directory in ('.agents/skills', '.claude/skills'):
            skill = self.project / directory / 'kitted-harness-plan/SKILL.md'
            self.assertIn('.agent-kit/specs/', skill.read_text())
        manifest = json.loads((self.project / '.agent-kit/manifest.json').read_text())
        self.assertEqual(manifest['version'], self.version)
        self.assertNotIn('AGENTS.md', manifest['files'])
        self.assertFalse(any('__pycache__' in name for name in manifest['files']))

    def test_installed_cli_can_refresh_offline(self):
        self.install(agent='codex')
        result = subprocess.run([sys.executable, str(self.project / '.agent-kit/install.py'),
                                 '--archive', str(self.archive), '--checksum', str(self.checksum)],
                                cwd=self.project, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('for codex', result.stdout)

    def test_unmanaged_file_conflicts(self):
        directory = self.project / '.agent-kit/specs'
        directory.mkdir(parents=True)
        (directory / 'app-surfaces-spec.md').write_text('existing specification')
        with self.assertRaisesRegex(ValueError, 'conflict'):
            self.install()
        self.assertFalse((self.project / '.agent-kit/manifest.json').exists())

    def test_parent_file_conflicts_before_writes(self):
        (self.project / '.claude').write_text('existing file')
        with self.assertRaisesRegex(ValueError, 'not a directory'):
            self.install()
        self.assertFalse((self.project / '.agents').exists())

    def test_dry_run(self):
        self.install(dry_run=True)
        self.assertEqual(list(self.project.iterdir()), [])

    def test_conflict_leaves_project_unchanged(self):
        self.install(agent='codex')
        path = self.project / '.agent-kit/specs/app-surfaces-spec.md'
        path.write_text('local edit')
        before = {str(p): p.read_bytes() for p in self.project.rglob('*') if p.is_file()}
        with self.assertRaisesRegex(ValueError, 'conflict'):
            self.install()
        after = {str(p): p.read_bytes() for p in self.project.rglob('*') if p.is_file()}
        self.assertEqual(before, after)

    def test_update_changes_and_removes_managed_files(self):
        self.install(agent='claude')
        def change(entries):
            for member, data in entries:
                if member.name == 'kit/specs/app-surfaces-spec.md':
                    data = b'updated specification'
                if member.name != 'kit/specs/data-viz-spec.md':
                    yield member, data
        self.repack(change)
        self.install()
        self.assertEqual((self.project / '.agent-kit/specs/app-surfaces-spec.md').read_text(), 'updated specification')
        self.assertFalse((self.project / '.agent-kit/specs/data-viz-spec.md').exists())
        self.assertFalse((self.project / '.agents').exists())

    def test_rejects_checksum_mismatch(self):
        self.archive.write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'checksum'):
            self.install()
        self.assertEqual(list(self.project.iterdir()), [])

    def test_rejects_traversal(self):
        def change(entries):
            yield from entries
            yield tarfile.TarInfo('../escape'), b'bad'
        self.repack(change)
        with self.assertRaisesRegex(ValueError, 'unsafe'):
            self.install()
        self.assertFalse((self.base / 'escape').exists())

    def test_rejects_destination_symlink(self):
        (self.project / '.agents').symlink_to(self.base, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'symlink'):
            self.install()

    def test_rejects_archive_symlink(self):
        def change(entries):
            yield from entries
            member = tarfile.TarInfo('kit/specs/link')
            member.type = tarfile.SYMTYPE
            member.linkname = '/tmp/escape'
            yield member, b''
        self.repack(change)
        with self.assertRaisesRegex(ValueError, 'unsafe'):
            self.install()


if __name__ == '__main__':
    unittest.main()
