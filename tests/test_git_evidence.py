import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from platform_support import require_symlinks

SCRIPT = Path(__file__).resolve().parents[1] / 'skill/codex-copilot/tools/git_evidence.py'


class GitEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git('init', '-q')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'Test')
        for name in ('staged', 'unstaged', 'both', 'clean'):
            (self.root / name).write_text('base')
        self.git('add', '.')
        self.git('commit', '-qm', 'baseline')

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.root), *args], check=True, capture_output=True)

    def evidence(self, *args):
        result = subprocess.run([sys.executable, str(SCRIPT), '--repo', str(self.root), *args],
                                check=True, capture_output=True, text=True)
        return json.loads(result.stdout)

    def assert_unavailable(self, reason):
        result = subprocess.run([sys.executable, str(SCRIPT), '--repo', str(self.root)],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        failure = json.loads(result.stdout)
        self.assertEqual(failure['error'], 'evidence unavailable')
        self.assertIn(reason, failure['limitations'][0])

    def test_filters_never_receive_worktree_data(self):
        # With the same size but a different mtime, status can invoke a driver
        # to compare content even when optional index writes are disabled.
        path = self.root / 'clean'
        path.write_bytes(b'edit')
        os.utime(path, (1600000000, 1600000000))
        (self.root / '.gitattributes').write_text('clean filter=Demo.driver\n')
        for kind in ('clean', 'process'):
            with self.subTest(kind=kind):
                key = 'filter.Demo.driver.' + kind
                marker = self.root / ('invoked-' + kind)
                self.git('config', key, f'echo invoked > {marker.name}; exit 1')
                try:
                    self.assert_unavailable('filter')
                    self.assertFalse(marker.exists())
                finally:
                    self.git('config', '--unset', key)

    def test_unused_global_filter_does_not_block_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / 'global'
            config.write_text('[filter "lfs"]\n clean = unused\n process = unused\n required = true\n')
            with patch.dict(os.environ, {'GIT_CONFIG_GLOBAL': str(config)}):
                (self.root / 'clean').write_bytes(b'edit')
                self.assertEqual(self.evidence()['entries']['clean']['statuses'], [' M'])

    def test_gitlink_does_not_claim_complete_submodule_evidence(self):
        head = self.git('rev-parse', 'HEAD').stdout.decode().strip()
        self.git('update-index', '--add', '--cacheinfo', '160000,' + head + ',nested')
        self.assert_unavailable('submodule')

    def test_post_acceptance_records_are_separate_from_reviewed_changes(self):
        task = self.root / '.codex-copilot' / 'tasks' / 'example'
        task.mkdir(parents=True)
        (task / 'plan.md').write_text('D1')
        (self.root / 'both').write_text('candidate')
        with tempfile.TemporaryDirectory() as tmp:
            snapshot = Path(tmp) / 'candidate.json'
            snapshot.write_text(json.dumps(self.evidence()))

            def comparison():
                return self.evidence('--compare', str(snapshot))['comparison']

            reviewed = comparison()
            self.assertFalse(reviewed['new_dirty'] or reviewed['drifted_preexisting'])
            self.assertEqual(comparison(), reviewed)
            notes = [task / name for name in ('handoff.md', 'review.md')]
            for note in notes:
                note.write_text('After acceptance of candidate A')
            after = comparison()
            self.assertEqual(after['new_dirty'], [p.relative_to(self.root).as_posix() for p in notes])
            self.assertEqual(after['unchanged_preexisting'], reviewed['unchanged_preexisting'])
            (self.root / 'both').write_text('later changes')
            self.assertEqual(comparison()['drifted_preexisting'], ['both'])

    def test_dirty_and_same_status_drift_and_identity(self):
        for name in ('staged', 'both'):
            (self.root / name).write_text('index')
        self.git('add', 'staged', 'both')
        for name in ('unstaged', 'both', 'new'):
            (self.root / name).write_text('first')
        first = self.evidence()
        self.assertEqual({k: v['statuses'] for k, v in first['entries'].items()},
                         {'both': ['MM'], 'new': ['??'], 'staged': ['M '], 'unstaged': [' M']})
        baseline = self.root.parent / (self.root.name + '.json')
        self.addCleanup(baseline.unlink, missing_ok=True)
        baseline.write_text(json.dumps(first))
        (self.root / 'unstaged').write_text('second')
        (self.root / 'new').write_text('second')
        (self.root / 'clean').write_text('new dirty')
        self.git('checkout', '-qb', 'other')
        second = self.evidence('--compare', str(baseline))
        self.assertTrue(second['comparison']['identity_changed'])
        self.assertEqual(second['comparison']['drifted_preexisting'], ['new', 'unstaged'])
        self.assertEqual(second['comparison']['unchanged_preexisting'], ['both', 'staged'])
        self.assertEqual(second['comparison']['new_dirty'], ['clean'])
        self.assertEqual((self.root / 'both').read_text(), 'first')
        self.git('add', 'clean')
        self.git('commit', '-qm', 'new head')
        self.assertNotEqual(first['head'], self.evidence()['head'])

    def test_invalid_baseline_and_incomplete_not_unchanged(self):
        (self.root / 'new').write_text('data')
        first = self.evidence()
        first['entries']['new']['worktree'] = {'error': 'unreadable'}
        baseline = self.root.parent / (self.root.name + '.json')
        self.addCleanup(baseline.unlink, missing_ok=True)
        baseline.write_text(json.dumps(first))
        comparison = self.evidence('--compare', str(baseline))['comparison']
        self.assertEqual(comparison['incomplete_paths'], ['new'])
        self.assertNotIn('new', comparison['unchanged_preexisting'])
        baseline.write_text('[]')
        result = subprocess.run([sys.executable, str(SCRIPT), '--repo', str(self.root),
                                 '--compare', str(baseline)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout)['error'], 'evidence unavailable')

    def test_symlink_fingerprint(self):
        require_symlinks(self, self.root)
        os.symlink('missing', self.root / 'link')
        self.assertEqual(self.evidence()['entries']['link']['worktree']['kind'], 'symlink')
        (self.root / 'clean').unlink()
        os.symlink('missing', self.root / 'clean')
        baseline = self.root.parent / (self.root.name + '.json')
        self.addCleanup(baseline.unlink, missing_ok=True)
        for expected in (' T', 'T '):
            if expected == 'T ':
                self.git('add', 'clean')
            first = self.evidence()
            self.assertEqual(first['entries']['clean']['statuses'], [expected])
            baseline.write_text(json.dumps(first))
            self.assertIn('clean', self.evidence('--compare', str(baseline))['comparison']['unchanged_preexisting'])

    def test_staged_deletion_and_untracked_same_path(self):
        self.git('rm', '--cached', 'clean')
        first = self.evidence()
        self.assertEqual(first['entries']['clean']['statuses'], ['D ', '??'])
        baseline = self.root.parent / (self.root.name + '.json')
        self.addCleanup(baseline.unlink, missing_ok=True)
        baseline.write_text(json.dumps(first))
        self.assertIn('clean', self.evidence('--compare', str(baseline))['comparison']['unchanged_preexisting'])
        self.git('add', 'clean')
        self.assertIn('clean', self.evidence('--compare', str(baseline))['comparison']['no_longer_dirty'])

    def test_index_only_drift(self):
        (self.root / 'both').write_text('first')
        self.git('add', 'both')
        (self.root / 'both').write_text('worktree')
        first = self.evidence()
        baseline = self.root.parent / (self.root.name + '.json')
        self.addCleanup(baseline.unlink, missing_ok=True)
        baseline.write_text(json.dumps(first))
        (self.root / 'both').write_text('second')
        self.git('add', 'both')
        (self.root / 'both').write_text('worktree')
        comparison = self.evidence('--compare', str(baseline))['comparison']
        self.assertEqual(comparison['drifted_preexisting'], ['both'])

    def test_malformed_baselines(self):
        (self.root / 'new').write_text('data')
        first = self.evidence()
        baseline = self.root.parent / (self.root.name + '.json')
        self.addCleanup(baseline.unlink, missing_ok=True)
        for field, value in [('version', True), ('root', ''), ('head', 'abc'),
                             ('branch', 1), ('entries', {'new': {'worktree': {}}})]:
            bad = dict(first, **{field: value})
            baseline.write_text(json.dumps(bad))
            result = subprocess.run([sys.executable, str(SCRIPT), '--repo', str(self.root),
                                     '--compare', str(baseline)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, field)
            self.assertEqual(json.loads(result.stdout)['error'], 'evidence unavailable')

    def test_non_git(self):
        with tempfile.TemporaryDirectory() as other:
            p = subprocess.run([sys.executable, str(SCRIPT), '--repo', other], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(json.loads(p.stdout)['error'], 'evidence unavailable')


if __name__ == '__main__':
    unittest.main()
