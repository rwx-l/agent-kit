"""Exercise the real pinned APM CLI against disposable consuming projects."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import yaml

ROOT = Path(__file__).resolve().parents[1]
RESOURCE = 'kitted-project-resources'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


builder = load('build_release', ROOT / 'scripts/build_release.py')
initializer = load('init_project', ROOT / 'kit/skills' / RESOURCE / 'scripts/init_project.py')


class DistributionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.shared = tempfile.TemporaryDirectory(prefix='agent-kit-tests-')
        cls.addClassCleanup(cls.shared.cleanup)
        cls.base = Path(cls.shared.name)
        cls.version = yaml.safe_load((ROOT / 'kit/apm.yml').read_text())['version']
        cls.archive = builder.build('v' + cls.version, cls.base / 'dist')
        cls.package = cls.base / 'package'
        shutil.copytree(ROOT / 'kit', cls.package,
                        ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=self.base)
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name)

    def apm(self, *args, success=True):
        result = subprocess.run([builder.APM, *map(str, args)], cwd=self.project,
                                text=True, capture_output=True, timeout=90)
        if success:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def check_install(self, targets):
        names = {p.parent.name for p in (ROOT / 'kit/skills').glob('*/SKILL.md')}
        for target in targets:
            root = self.project / ('.agents/skills' if target == 'codex' else '.claude/skills')
            self.assertEqual({p.parent.name for p in root.glob('*/SKILL.md')}, names)
            resources = root / RESOURCE
            for spec in (ROOT / 'kit/skills' / RESOURCE / 'specs').glob('*.md'):
                self.assertEqual((resources / 'specs' / spec.name).read_bytes(), spec.read_bytes())
            self.assertTrue((resources / 'templates/project/AGENTS.md').is_file())
            self.assertTrue((resources / 'scripts/init_project.py').is_file())
            # These links must work after APM rewrites source dependencies AND
            # when the archive installer preserves sibling-skill links.
            for skill in root.glob('*/SKILL.md'):
                for link in re.findall(r'\]\(([^)]+)\)', skill.read_text()):
                    if RESOURCE in link or skill.parent.name == RESOURCE:
                        path = link.split('#')[0]
                        self.assertTrue((skill.parent / path).is_file(), f'{skill}: {link}')
            command = [sys.executable, str(root / 'kitted-guardrail-checks/scripts/resolve.py'), '--suggest']
            result = subprocess.run(command, cwd=self.project, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('baseline-auth', result.stdout)
        # Template deployment is opt-in, not an install side effect.
        self.assertFalse((self.project / 'AGENTS.md').exists())
        self.assertFalse((self.project / 'init.sh').exists())

    def test_archive_contents_and_integrity_manifest(self):
        with zipfile.ZipFile(self.archive) as bundle:
            prefix = f"agent-kit-{self.version}/"
            names = {name.removeprefix(prefix) for name in bundle.namelist()}
            self.assertFalse(any('__pycache__' in n or n.endswith('.pyc') for n in names))
            self.assertFalse(any(n.startswith(('kit/', '.github/', 'tests/', 'scripts/')) for n in names))
            metadata = json.loads(bundle.read(prefix + 'plugin.json'))
            self.assertEqual(metadata['version'], self.version)
            lock = yaml.safe_load(bundle.read(prefix + 'apm.lock.yaml'))
            self.assertEqual(lock['pack']['target'], 'all')
            hashes = lock['pack']['bundle_files']
            self.assertEqual(set(hashes), {n for n in names if not n.endswith('/') and n != 'apm.lock.yaml'})
            for name, value in hashes.items():
                self.assertEqual(hashlib.sha256(bundle.read(prefix + name)).hexdigest(), value.removeprefix('sha256:'))

    def test_bundle_install_both_targets_and_repeat(self):
        self.apm('install', self.archive, '--target', 'codex,claude')
        self.check_install(['codex', 'claude'])
        self.apm('install', self.archive, '--target', 'codex,claude')
        self.check_install(['codex', 'claude'])
        self.assertTrue((self.project / 'apm.lock.yaml').is_file())

    def test_source_install_and_frozen_restore(self):
        self.apm('install', self.package, '--target', 'codex,claude')
        self.check_install(['codex', 'claude'])
        lock = (self.project / 'apm.lock.yaml').read_bytes()
        self.apm('install', '--frozen')
        self.assertEqual((self.project / 'apm.lock.yaml').read_bytes(), lock)
        # Simulate a fresh checkout with only the consumer manifest + lockfile.
        shutil.rmtree(self.project / 'apm_modules')
        shutil.rmtree(self.project / '.agents')
        shutil.rmtree(self.project / '.claude')
        self.apm('install', '--frozen')
        self.check_install(['codex', 'claude'])

    def test_source_dependency_update(self):
        package = self.project / 'dependency'
        shutil.copytree(self.package, package)
        self.apm('install', './dependency', '--target', 'codex')
        spec = package / 'skills' / RESOURCE / 'specs/app-surfaces-spec.md'
        spec.write_text('Updated upstream specification.\n')
        self.apm('install', '--refresh')
        installed = self.project / '.agents/skills' / RESOURCE / 'specs/app-surfaces-spec.md'
        self.assertEqual(installed.read_text(), spec.read_text())
        self.apm('install', '--frozen')
        self.assertEqual(installed.read_text(), spec.read_text())

    def test_archive_version_upgrade(self):
        self.apm('install', self.archive, '--target', 'codex')
        helper = self.project / '.agents/skills' / RESOURCE / 'scripts/init_project.py'
        subprocess.run([sys.executable, str(helper)], cwd=self.project, check=True,
                       capture_output=True, text=True)
        (self.project / 'README.md').write_text('project-owned template')
        producer = self.project / 'producer'
        shutil.copytree(self.package, producer / 'kit')
        manifest_path = producer / 'kit/apm.yml'
        manifest = yaml.safe_load(manifest_path.read_text())
        major, minor, patch_version = map(int, self.version.split('.'))
        newer = f'{major}.{minor}.{patch_version + 1}'
        manifest['version'] = newer
        manifest_path.write_text(yaml.safe_dump(manifest, sort_keys=False))
        spec = producer / 'kit/skills' / RESOURCE / 'specs/app-surfaces-spec.md'
        spec.write_text('New release specification.\n')
        with patch.object(builder, 'ROOT', producer):
            archive = builder.build('v' + newer, producer / 'dist')
        self.apm('install', archive, '--target', 'codex')
        installed = self.project / '.agents/skills' / RESOURCE / 'specs/app-surfaces-spec.md'
        # APM 0.35 skips differing files even when an earlier bundle owned them.
        self.assertNotEqual(installed.read_text(), spec.read_text())
        # An offline upgrade requires a deliberate, reviewed overwrite.
        self.apm('install', archive, '--target', 'codex', '--force')
        self.assertEqual(installed.read_text(), spec.read_text())
        self.assertEqual((self.project / 'README.md').read_text(), 'project-owned template')

    def test_bundle_rejects_tampering(self):
        bad = self.project / 'tampered.zip'
        with zipfile.ZipFile(self.archive) as original, zipfile.ZipFile(bad, 'w') as modified:
            for item in original.infolist():
                data = original.read(item.filename)
                if item.filename.endswith('kitted-harness-plan/SKILL.md'):
                    data += b'\nchanged after packing\n'
                modified.writestr(item, data)
        output = self.apm('install', bad, '--target', 'codex', success=False)
        self.assertIn('hash', output.lower())
        self.assertFalse((self.project / '.agents').exists())

    def test_bundle_preserves_local_edits(self):
        self.apm('install', self.archive, '--target', 'codex')
        path = self.project / '.agents/skills/kitted-harness-plan/SKILL.md'
        path.write_text('my local edits')
        self.apm('install', self.archive, '--target', 'codex')
        self.assertEqual(path.read_text(), 'my local edits')
        self.assertFalse((self.project / '.claude/skills').exists())

    def test_installed_template_helper_is_explicit_and_repeatable(self):
        self.apm('install', self.archive, '--target', 'codex')
        (self.project / 'README.md').write_text('existing project')
        helper = self.project / '.agents/skills' / RESOURCE / 'scripts/init_project.py'
        for extra in (['--dry-run'], [], []):
            subprocess.run([sys.executable, str(helper), '--project', str(self.project), *extra],
                           check=True, capture_output=True, text=True)
            if extra:
                self.assertFalse((self.project / 'AGENTS.md').exists())
        self.assertEqual((self.project / 'README.md').read_text(), 'existing project')
        self.assertTrue((self.project / 'AGENTS.md').is_file())
        self.assertIn('{{PROJECT_NAME}}', (self.project / 'AGENTS.md').read_text())

    def test_build_rejects_tag_mismatch(self):
        with self.assertRaisesRegex(ValueError, 'match kit/apm.yml'):
            builder.build('v999.0.0', self.project / 'dist')
        self.assertFalse((self.project / 'dist').exists())

    def test_automatic_release_version_is_staged_and_installable(self):
        source = (ROOT / 'kit/apm.yml').read_bytes()
        tag = builder.release_tag(self.version, 42)
        archive = builder.build(tag, self.project / 'dist', run_number=42)
        self.assertEqual((ROOT / 'kit/apm.yml').read_bytes(), source)
        self.assertEqual(archive.name, f'agent-kit-{tag[1:]}.zip')
        with zipfile.ZipFile(archive) as bundle:
            metadata = json.loads(bundle.read(f'agent-kit-{tag[1:]}/plugin.json'))
            self.assertEqual(metadata['version'], tag[1:])
        self.apm('install', archive, '--target', 'codex')
        self.check_install(['codex'])

    def test_template_helper_rejects_symlink_parents_before_writes(self):
        outside = self.project / 'outside'
        outside.mkdir()
        (self.project / 'docs').symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'unsafe template destination'):
            initializer.initialize(self.project)
        self.assertFalse((self.project / 'AGENTS.md').exists())
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
