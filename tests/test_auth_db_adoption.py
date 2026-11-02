"""Integration checks for Auth/DB pack adoption and semantic triage boundaries.

These prove resolver/checker behavior, not an agent's interpretation of a task.
"""
import datetime
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / 'kit/skills'
SCRIPTS = SKILLS / 'kitted-guardrail-checks/scripts'
sys.path.insert(0, str(SCRIPTS))
import resolve
import check


class AuthDbAdoptionTests(unittest.TestCase):
    def test_nested_stacks_and_adopted_override_reach_both_phases(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            (root / 'backend').mkdir()
            (root / 'backend/pyproject.toml').write_text('[project]\nname="fixture"\n')
            (root / 'frontend').mkdir()
            (root / 'frontend/tsconfig.json').write_text('{}')
            self.assertEqual(resolve.detect_stacks(str(root)), [])
            (root / '.kitted').mkdir()
            # A consuming monorepo explicitly opts into its nested stack packs
            # and its own stricter readability policy; the kit owns no app profile.
            sources = resolve.GENERAL_PACKS + ['stack-python', 'stack-typescript']
            config = 'sources:\n' + ''.join(f'  - pack: {p}\n' for p in sources)
            config += ('overrides:\n  - id: ADB-004\n    severity: MUST\n'
                       '    reason: Fixture project adopts explanatory model comments.\n')
            (root / '.kitted/guardrails.yaml').write_text(config)
            for phase in ('plan', 'review'):
                out = resolve.resolve(phase, ['backend/models.py'], str(root), datetime.date.today())
                self.assertFalse(out['warnings'])
                self.assertTrue(set(resolve.GENERAL_PACKS) <= set(out['sources']))
                self.assertTrue({'stack-python', 'stack-typescript'} <= set(out['sources']))
                rules = {r['id']: r for r in out['rules']}
                self.assertTrue({'ADB-001', 'ADB-002', 'ADB-003', 'ADB-005'} <= rules.keys())
                if phase == 'review':
                    self.assertEqual(rules['ADB-004']['severity'], 'MUST')
                    self.assertIn('stack-python', rules['TYPE-001']['patterns'])
                else:
                    self.assertNotIn('ADB-004', rules)

    def test_unrelated_copy_triage_is_na_without_deep_auth_work(self):
        with tempfile.TemporaryDirectory() as root:
            out = resolve.resolve('review', ['frontend/banner.txt'], root, datetime.date.today())
            adb = {'phase': 'review', 'files': out['files'],
                   'rules': [r for r in out['rules'] if r['id'].startswith('ADB-')]}
            self.assertEqual(len(adb['rules']), 5)
            # Applicability is semantic triage, not an unreliable file-name filter.
            triage = [{'id': r['id'], 'triage': 'N/A',
                       'reason': 'Only banner wording changes; no selector, models, token storage or maintenance.'}
                      for r in adb['rules']]
            result = check.check_triage(adb, triage, [])
            self.assertTrue(result['valid'])
            self.assertEqual(result['deep'], [])
            self.assertEqual(len(result['not_applicable']), 5)

    def test_selection_constraint_can_be_injected_without_other_adb_work(self):
        with tempfile.TemporaryDirectory() as root:
            out = resolve.resolve('plan', ['backend/dispatch.py'], root, datetime.date.today())
            adb = {'phase': 'plan', 'rules': [r for r in out['rules'] if r['id'].startswith('ADB-')]}
            triage = [{'id': r['id'], 'triage': 'APPLIES'} if r['id'] == 'ADB-001' else
                      {'id': r['id'], 'triage': 'N/A', 'reason': 'Only app selector changes.'}
                      for r in adb['rules']]
            result = check.check_triage(adb, triage, ['ADB-001'])
            self.assertTrue(result['valid'])
            self.assertEqual(result['deep'], ['ADB-001'])


if __name__ == '__main__':
    unittest.main()
