import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from intentbench.sandbox import Rejected, check_source, command, bounded_process, verify, MAX_SOURCE

IMAGE = 'intentbench/dafny@sha256:' + 'a' * 64
NAME = 'intentbench-' + 'b' * 32


class SandboxTests(unittest.TestCase):
    def test_source_policy(self):
        check_source(b'method f() ensures true {}')
        for source in [
            b'',
            b'x' * (MAX_SOURCE + 1),
            b'\xff',
            b'\x00',
            b'include "secret"',
            b'assume false;',
            b'expect true;',
            b'method {:verify false} f() {}',
            b'decreases *',
            b'// assume is conservatively rejected',
        ]:
            with self.subTest(source=source[:40]), self.assertRaises(Rejected):
                check_source(source)

    def test_immutable_image(self):
        for image in ['dafny:latest', IMAGE + ';id', '-x', 'sha256:' + 'a' * 64]:
            with self.assertRaises(Rejected):
                command(image, '/tmp/input', NAME)

    def test_isolation_command(self):
        argv = command(IMAGE, '/tmp/input', NAME)
        for flag in [
            '--network=none',
            '--read-only',
            '--cap-drop=ALL',
            '--security-opt=no-new-privileges:true',
            '--pids-limit=128',
            '--memory=1g',
            '--memory-swap=1g',
            '--cpus=1',
            '--pull=never',
            '--user=65534:65534',
            '--log-driver=none',
        ]:
            self.assertIn(flag, argv)
        self.assertEqual(argv.count('--mount'), 1)
        # The mount source is the resolved path (on macOS /tmp is /private/tmp).
        self.assertIn(f'type=bind,src={os.path.realpath("/tmp/input")},dst=/input,readonly', argv)
        self.assertNotIn('--privileged', argv)
        self.assertNotIn('--allow-warnings', argv)

    def test_output_limit_real_process(self):
        r = bounded_process([sys.executable, '-c', 'print("x"*1000000)'], output_limit=100)
        self.assertEqual(r['reason'], 'output_limit')
        self.assertEqual(len(r['output']), 100)

    def test_timeout_real_process(self):
        r = bounded_process([sys.executable, '-c', 'import time; time.sleep(10)'], wall_seconds=0.1)
        self.assertEqual(r['reason'], 'wall_timeout')

    def test_clean_exit_real_process(self):
        r = bounded_process([sys.executable, '-c', 'print("ok")'])
        self.assertEqual(r, {'returncode': 0, 'reason': None, 'output': 'ok\n'})

    def test_no_host_fallback(self):
        with (
            patch('intentbench.sandbox.shutil.which', return_value=None),
            patch('intentbench.sandbox.bounded_process') as runner,
        ):
            r = verify(b'method f() {}', IMAGE)
        runner.assert_not_called()
        self.assertEqual(r['status'], 'sandbox_unavailable')
        self.assertFalse(r['benchmark_accepted'])

    def test_lifecycle_and_never_benchmark_accepts(self):
        results = [
            {
                'returncode': 0,
                'reason': None,
                'output': 'Dafny program verifier finished with 1 verified, 0 errors',
            },
            {'returncode': 0, 'reason': None, 'output': NAME},
        ]
        with (
            patch('intentbench.sandbox.shutil.which', return_value='/usr/bin/docker'),
            patch('intentbench.sandbox.bounded_process', side_effect=results) as runner,
        ):
            r = verify(b'method f() {}', IMAGE)
        self.assertEqual(r['status'], 'verified_candidate_only')
        self.assertFalse(r['benchmark_accepted'])
        self.assertEqual(runner.call_args_list[1].args[0][-3:-1], ['rm', '--force'])
        mount = runner.call_args_list[0].args[0]
        staging = mount[mount.index('--mount') + 1].split('src=')[1].split(',')[0]
        self.assertFalse(Path(staging).exists())

    def test_cleanup_failure_overrides_success(self):
        results = [
            {
                'returncode': 0,
                'reason': None,
                'output': 'Dafny program verifier finished with 1 verified, 0 errors',
            },
            {'returncode': 1, 'reason': None, 'output': 'daemon failed'},
        ]
        with (
            patch('intentbench.sandbox.shutil.which', return_value='/usr/bin/docker'),
            patch('intentbench.sandbox.bounded_process', side_effect=results),
        ):
            r = verify(b'method f() {}', IMAGE)
        self.assertEqual(r['status'], 'infrastructure_cleanup_unconfirmed')

    def test_zero_obligations_not_verified(self):
        results = [
            {
                'returncode': 0,
                'reason': None,
                'output': 'Dafny program verifier finished with 0 verified, 0 errors',
            },
            {'returncode': 0, 'reason': None, 'output': ''},
        ]
        with (
            patch('intentbench.sandbox.shutil.which', return_value='/usr/bin/docker'),
            patch('intentbench.sandbox.bounded_process', side_effect=results),
        ):
            self.assertEqual(verify(b'// empty', IMAGE)['status'], 'unrecognized_verifier_result')
