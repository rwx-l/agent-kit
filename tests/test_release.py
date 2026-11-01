"""Verify automatic versions and publication recovery without remote writes."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('builder', ROOT / 'scripts/build_release.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class VersionTests(unittest.TestCase):
    def test_run_numbers_produce_distinct_versions_and_stable_reruns(self):
        self.assertEqual(builder.release_tag('0.2.0', 42), 'v0.2.42')
        self.assertEqual(builder.release_tag('0.2.0', 43), 'v0.2.43')
        self.assertEqual(builder.release_tag('0.2.0', 42), 'v0.2.42')
        self.assertEqual(builder.release_tag('1.0.0', 42), 'v1.0.42')
        self.assertEqual(builder.release_tag('0.2.5', 42), 'v0.2.47')

    def test_invalid_version_or_run_number_is_rejected(self):
        for version in ['1.0', '1.0.0-beta', '01.0.0', '../bad', '1.0.0\n']:
            with self.assertRaises(ValueError):
                builder.release_tag(version, 1)
        for run in [0, -1, True, '42', 1.5]:
            with self.assertRaises(ValueError):
                builder.release_tag('0.2.0', run)


# Stateful stand-in for GitHub: record commands and simulate publication failures.
FAKE_GH = r'''
import json, os, sys
from pathlib import Path
path = Path(os.environ['TEST_GH_STATE'])
state = json.loads(path.read_text())
args = sys.argv[1:]
state['calls'].append(args)
def finish(code=0, value=None):
    path.write_text(json.dumps(state))
    if value is not None:
        print(json.dumps(value) if not isinstance(value, str) else value)
    sys.exit(code)
if args[0] == 'api':
    if 'matching-refs' in args[1]:
        finish(value=[{'ref': 'refs/tags/v0.2.42'}] if state.get('tag_sha') else [])
    finish(value=state.get('tag_sha', 'missing'))
if args[:2] == ['release', 'view']:
    if not state.get('release'):
        finish(1)
    finish(value=state['release'])
if args[:2] == ['release', 'create']:
    state['release'] = {'isDraft': True, 'targetCommitish': args[args.index('--target') + 1]}
    finish()
if args[:2] == ['release', 'upload']:
    if state.get('fail_upload'):
        finish(1)
    state['assets'] = [Path(p).name for p in args[3:] if p != '--clobber']
    finish()
if args[:2] == ['release', 'edit']:
    state['release']['isDraft'] = False
    state['tag_sha'] = state['release']['targetCommitish']
    finish()
finish(2)
'''


class PublicationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.state_path = self.root / 'state.json'
        self.state_path.write_text(json.dumps({'calls': []}))
        binary = self.root / 'gh'
        binary.write_text(f'#!{sys.executable}\n' + FAKE_GH)
        binary.chmod(0o755)
        dist = self.root / 'dist'
        dist.mkdir()
        artifact = dist / 'agent-kit-0.2.42.zip'
        artifact.write_bytes(b'test artifact')
        digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        (dist / 'SHA256SUMS').write_text(f'{digest}  {artifact.name}\n')
        self.env = dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ['PATH'],
                        TEST_GH_STATE=str(self.state_path), GH_REPO='test/repo',
                        RELEASE_TAG='v0.2.42', RELEASE_SHA='a' * 40)

    def state(self):
        return json.loads(self.state_path.read_text())

    def configure(self, **values):
        self.state_path.write_text(json.dumps(dict(self.state(), **values)))

    def publish(self, success=True):
        result = subprocess.run(['bash', str(ROOT / 'scripts/publish_release.sh')],
                                cwd=self.root, env=self.env, capture_output=True, text=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return self.state()

    def test_create_upload_publish_and_rerun_without_replacing_assets(self):
        state = self.publish()
        self.assertFalse(state['release']['isDraft'])
        self.assertEqual(state['tag_sha'], self.env['RELEASE_SHA'])
        self.assertEqual(state['assets'], ['agent-kit-0.2.42.zip', 'SHA256SUMS'])
        mutations = [c[:2] for c in state['calls'] if c[:2] in
                     [['release', 'create'], ['release', 'upload'], ['release', 'edit']]]
        self.assertEqual(mutations, [['release', 'create'], ['release', 'upload'], ['release', 'edit']])
        self.configure(calls=[])
        rerun = self.publish()
        self.assertFalse(any(c[:2] in mutations for c in rerun['calls']))

    def test_upload_failure_stays_draft_and_rerun_resumes(self):
        self.configure(fail_upload=True)
        failed = self.publish(success=False)
        self.assertTrue(failed['release']['isDraft'])
        self.configure(fail_upload=False, calls=[])
        resumed = self.publish()
        self.assertFalse(resumed['release']['isDraft'])
        self.assertNotIn(['release', 'create'], [c[:2] for c in resumed['calls']])

    def test_wrong_tag_or_draft_commit_fails_without_mutations(self):
        for state in [dict(tag_sha='b' * 40),
                      dict(tag_sha=None, release={'isDraft': True, 'targetCommitish': 'b' * 40})]:
            with self.subTest(state=state):
                self.configure(calls=[], **state)
                failed = self.publish(success=False)
                self.assertFalse(any(c[:2] in [['release', 'create'], ['release', 'upload'],
                                               ['release', 'edit']] for c in failed['calls']))

    def test_bad_checksum_prevents_all_remote_calls(self):
        (self.root / 'dist/agent-kit-0.2.42.zip').write_bytes(b'tampered')
        self.assertEqual(self.publish(success=False)['calls'], [])


if __name__ == '__main__':
    unittest.main()
