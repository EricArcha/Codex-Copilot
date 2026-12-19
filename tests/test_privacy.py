import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import tarfile
import unittest
from unittest.mock import patch

from codex_copilot import cli
from scripts import check_privacy


class PrivacyTests(unittest.TestCase):
    def test_share_filters_and_failures(self):
        private = '/Users/' + 'sensitive/person@example.com'
        result = {'ok': False, 'installation_state': 'incomplete', 'warnings': [private],
                  'checks': [{'name': 'config', 'ok': False, 'detail': private},
                             {'name': private, 'ok': True}], 'codex_runtime': private}
        for flag in ([], ['--json']):
            out, err = io.StringIO(), io.StringIO()
            with patch.object(cli, 'doctor', return_value=result) as doctor, contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(cli.main(['doctor', '--share', '--skip-quota', *flag]), 1)
            doctor.assert_called_once_with(skip_quota=True)
            self.assertNotIn(private, out.getvalue() + err.getvalue())
        with patch.object(cli, 'doctor', side_effect=ValueError(private)), contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(cli.main(['doctor', '--share']), 1)
        self.assertNotIn(private, err.getvalue())

    def test_interrupt_and_warning_are_safe(self):
        private = '/Users/' + 'private/diagnostic'
        def interrupted(**kwargs):
            print(private)
            print(private, file=__import__('sys').stderr)
            raise KeyboardInterrupt(private)
        out, err = io.StringIO(), io.StringIO()
        with patch.object(cli, 'doctor', side_effect=interrupted), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(cli.main(['doctor', '--share', '--json']), 130)
        self.assertEqual(out.getvalue(), '')
        self.assertEqual(err.getvalue(), 'Diagnostic interrupted.\n')
        result = {'ok': True, 'installation_state': 'complete', 'checks': [
            {'name': 'path', 'ok': False, 'severity': 'warning', 'detail': private}]}
        for flags in ([], ['--json']):
            out = io.StringIO()
            with patch.object(cli, 'doctor', return_value=result), contextlib.redirect_stdout(out):
                self.assertEqual(cli.main(['doctor', '--share', *flags]), 0)
            if flags:
                self.assertEqual(json.loads(out.getvalue())['checks']['path'], 'WARNING')
            else:
                self.assertIn('[WARNING] path', out.getvalue())
            self.assertNotIn(private, out.getvalue())

    def test_custom_dirs_and_skipped_quota(self):
        with tempfile.TemporaryDirectory() as temp:
            env = {key: str(Path(temp) / key) for key in ('CODEX_HOME', 'CODEX_COPILOT_SKILLS_HOME',
                   'CODEX_COPILOT_BIN_DIR', 'CODEX_COPILOT_SHARE_DIR', 'CODEX_COPILOT_STATE_DIR')}
            with patch.dict(os.environ, env), patch.object(cli.shutil, 'which', return_value=None), \
                 patch.object(cli, 'get_quota', side_effect=AssertionError('quota read')), \
                 contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                cli.main(['doctor', '--share', '--skip-quota', '--json'])
            self.assertNotIn(temp, out.getvalue() + err.getvalue())
            self.assertNotIn('\"quota\"', out.getvalue())

    def test_staged_only_and_safe_findings(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            def git(*args):
                subprocess.run(['git', *args], cwd=root, check=True, capture_output=True)
            git('init', '-q')
            path = root / 'sample.txt'
            secret = 'person' + '@private.test'
            path.write_text(secret + '\n')
            git('add', 'sample.txt')
            path.write_text('clean working tree\n')
            with patch.object(check_privacy, 'ROOT', root):
                findings = check_privacy.scan_staged()
            self.assertTrue(any('email' in f and 'line 1' in f for f in findings))
            self.assertNotIn(secret, str(findings))
            self.assertEqual(check_privacy.scan_line('person' + '@example.com', 'file', 1), [])
            self.assertEqual(check_privacy.scan_line('person' + '@example.invalid', 'file', 1), [])
            path.write_text('safe staged\n')
            git('add', 'sample.txt')
            path.write_text(secret + '\n')
            with patch.object(check_privacy, 'ROOT', root):
                self.assertEqual(check_privacy.scan_staged(), [])

    def test_tracked_clean_checkout_and_private_names(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            def git(*args):
                subprocess.run(['git', *args], cwd=root, check=True, capture_output=True)

            git('init', '-q')
            private = 'private' + '@private.test'
            (root / 'note').write_text('safe\n' + private)
            (root / private).write_text('safe')
            (root / 'image').write_bytes(b'\0' + private.encode())
            git('add', '.')
            git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                'commit', '-qm', 'fixture')
            (root / 'untracked').write_text(private)
            with patch.object(check_privacy, 'ROOT', root), patch('sys.argv', ['scan', '--tracked']), \
                 contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(check_privacy.scan_staged(), [])
                self.assertEqual(check_privacy.main(), 1)
                self.assertEqual(out.getvalue().count('email:'), 2)
                self.assertIn('name, line 1', out.getvalue())
                self.assertIn('line 2', out.getvalue())
                self.assertNotIn(private, out.getvalue())
                git('rm', '-q', private, 'note')
                self.assertEqual(check_privacy.main(), 0)

    def test_package_and_failure_are_safe(self):
        with patch.object(check_privacy, 'scan_package', side_effect=OSError('private detail')), \
             patch('sys.argv', ['check_privacy.py', '--package']), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(check_privacy.main(), 1)
        self.assertNotIn('private detail', out.getvalue())

    def test_package_finding(self):
        secret = 'npm_' + 'abcdefghijklmnopqrst'
        def pack(command, **kwargs):
            directory = Path(command[-1])
            content = secret.encode()
            with tarfile.open(directory / 'package.tgz', 'w:gz') as archive:
                info = tarfile.TarInfo('package/file.txt')
                info.size = len(content)
                archive.addfile(info, io.BytesIO(content))
        with patch.object(check_privacy.subprocess, 'run', side_effect=pack):
            findings = check_privacy.scan_package()
        self.assertTrue(any('credential' in item and 'line 1' in item for item in findings))
        self.assertNotIn(secret, str(findings))

    def test_package_member_name_finding(self):
        private = 'person' + '@private.test'
        def pack(command, **kwargs):
            with tarfile.open(Path(command[-1]) / 'package.tgz', 'w:gz') as archive:
                info = tarfile.TarInfo('package/' + private)
                content = b'clean'
                info.size = len(content)
                archive.addfile(info, io.BytesIO(content))
        with patch.object(check_privacy.subprocess, 'run', side_effect=pack):
            findings = check_privacy.scan_package()
        self.assertTrue(any('email' in item and 'name' in item for item in findings))
        self.assertNotIn(private, str(findings))

    def test_patterns(self):
        for value in ('/Users/' + 'private/file', 'a' + '@private.test',
                      '12345678-' + '1234-1234-1234-123456789abc',
                      'ghp_' + 'abcdefghijklmnopqrst', 'npm_' + 'abcdefghijklmnopqrst',
                      'C:\\Users\\' + 'private\\file'):
            self.assertTrue(check_privacy.scan_line(value, 'file', 1))


if __name__ == '__main__':
    unittest.main()
