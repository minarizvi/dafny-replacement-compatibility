import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from intentbench.acceptance import tokens, executable_tokens, policy
from intentbench.sandbox import Rejected
from intentbench.submissions import (
    evaluate,
    load_capsule,
    participant_result,
    checker_fingerprint,
    run_isolated,
)

ROOT = Path(__file__).resolve().parents[1]
IMAGE = 'intentbench/dafny@sha256:' + 'a' * 64


class AcceptanceTests(unittest.TestCase):
    def test_comments_and_strings(self):
        self.assertEqual(
            tokens('x /* nested /* inner */ end */ := "//x";'), ['x', ':=', '"//x"', ';']
        )
        self.assertNotEqual(tokens('"a b"'), tokens('"ab"'))
        self.assertNotEqual(tokens('x == y'), tokens('x = = y'))

    def test_unclosed_input(self):
        for s in ['/*', '"oops', "'oops"]:
            with self.assertRaises(Rejected):
                tokens(s)

    def test_unsupported_lexical_forms(self):
        for s in ['@"abc"', 'α', '#pragma']:
            with self.assertRaises(Rejected):
                tokens(s)

    def test_frame_erasure(self):
        self.assertEqual(
            executable_tokens('method f(a: array<int>) modifies a { a[0] := 1; }'),
            executable_tokens('method f(a: array<int>) { a[0] := 1; }'),
        )
        with self.assertRaises(Rejected):
            executable_tokens('method f() modifies if true then a else b {}')

    def test_comment_separated_optouts(self):
        for s in ['method f() decreases /* gap */ * {}', 'method { /* gap */ : axiom } f() {}']:
            with self.assertRaises(Rejected):
                policy(s.encode())

    def test_reserved_namespace_and_types(self):
        for s in ['ghost predicate IB_Foo() { true }', 'type int = bool', 'module Sneaky {}']:
            with self.assertRaises(Rejected):
                policy(s.encode())

    def test_normal_ghost_proof_allowed(self):
        policy(b'lemma Help() ensures true {} method f() { assert true; }')

    def test_all_capsules_hash_bound(self):
        manifest = json.loads((ROOT / 'grading/acceptance/manifest.json').read_text())
        self.assertEqual(len(manifest['capsules']), 28)
        for record in manifest['capsules']:
            capsule = load_capsule(ROOT, record['id'])
            self.assertEqual(set(capsule), {'baseline.dfy', 'harness.dfy', 'bridge_harness.dfy'})
            self.assertNotIn('reference_candidate.dfy', capsule)
            self.assertIn(b'IB_CheckIntent', capsule['harness.dfy'])

    def test_unknown_capsule(self):
        with self.assertRaises(Rejected):
            load_capsule(ROOT, '../../etc/passwd')

    def test_missing_deployment_gate_never_launches(self):
        with patch('intentbench.submissions.bounded_process') as launch:
            r = evaluate(b'method f() {}', ROOT, 'F08-w1-full', IMAGE, {})
        launch.assert_not_called()
        self.assertEqual(r['status'], 'deployment_not_validated')
        self.assertFalse(r['benchmark_accepted'])

    def test_stale_deployment_gate_never_launches(self):
        for image, fingerprint in [(IMAGE, 'stale'), ('wrong', checker_fingerprint(ROOT))]:
            with patch('intentbench.submissions.bounded_process') as launch:
                r = evaluate(
                    b'method f() {}',
                    ROOT,
                    'F08-w1-full',
                    IMAGE,
                    {
                        'all_checks_passed': True,
                        'live_container_test': True,
                        'image': image,
                        'checker_fingerprint': fingerprint,
                    },
                )
            launch.assert_not_called()
            self.assertFalse(r['benchmark_accepted'])

    def test_no_docker_fails_closed(self):
        with patch('intentbench.submissions.shutil.which', return_value=None):
            r = run_isolated(b'method f() {}', load_capsule(ROOT, 'F08-w1-full'), IMAGE)
        self.assertEqual(r['status'], 'sandbox_unavailable')

    def test_private_diagnostics_never_in_participant_result(self):
        r = participant_result(
            {
                'benchmark_accepted': False,
                'capsule': 'secret',
                'operator_worker_receipt': {'stages': {'proof': {'output': 'hidden spec'}}},
            }
        )
        self.assertEqual(r, {'benchmark_accepted': False, 'status': 'not_accepted'})

    def test_worker_receipt_content_binding(self):
        fixture = {
            'returncode': 0,
            'reason': None,
            'output': json.dumps({'formal_acceptance': True, 'status': 'formal_contract_accepted'}),
        }
        cleanup = {'returncode': 0, 'reason': None, 'output': ''}
        with (
            patch('intentbench.submissions.shutil.which', return_value='/usr/bin/docker'),
            patch('intentbench.submissions.bounded_process', side_effect=[fixture, cleanup]),
        ):
            r = run_isolated(b'method f() {}', load_capsule(ROOT, 'F08-w1-full'), IMAGE)
        self.assertFalse(r['benchmark_accepted'])
        self.assertEqual(r['status'], 'worker_identity_mismatch')

    def test_valid_receipt_and_cleanup_required(self):
        data = b'method f() {}'
        capsule = load_capsule(ROOT, 'F08-w1-full')
        inner = {
            'formal_acceptance': True,
            'status': 'formal_contract_accepted',
            'candidate_sha256': hashlib.sha256(data).hexdigest(),
            'worker_sha256': hashlib.sha256(
                (ROOT / 'intentbench/acceptance.py').read_bytes()
            ).hexdigest(),
            'sandbox_sha256': hashlib.sha256(
                (ROOT / 'intentbench/sandbox.py').read_bytes()
            ).hexdigest(),
        }
        for key, name in [
            ('baseline_sha256', 'baseline.dfy'),
            ('harness_sha256', 'harness.dfy'),
            ('bridge_harness_sha256', 'bridge_harness.dfy'),
        ]:
            inner[key] = hashlib.sha256(capsule[name]).hexdigest()
        for cleanup_code in [0, 1]:
            outputs = [
                {'returncode': 0, 'reason': None, 'output': json.dumps(inner)},
                {'returncode': cleanup_code, 'reason': None, 'output': ''},
            ]
            with (
                patch('intentbench.submissions.shutil.which', return_value='/usr/bin/docker'),
                patch('intentbench.submissions.bounded_process', side_effect=outputs),
            ):
                r = run_isolated(data, capsule, IMAGE)
            self.assertEqual(r['benchmark_accepted'], cleanup_code == 0)

    def test_wrong_worker_code_rejected(self):
        data = b'method f() {}'
        capsule = load_capsule(ROOT, 'F08-w1-full')
        inner = {
            'formal_acceptance': True,
            'status': 'formal_contract_accepted',
            'candidate_sha256': hashlib.sha256(data).hexdigest(),
        }
        for key, name in [
            ('baseline_sha256', 'baseline.dfy'),
            ('harness_sha256', 'harness.dfy'),
            ('bridge_harness_sha256', 'bridge_harness.dfy'),
        ]:
            inner[key] = hashlib.sha256(capsule[name]).hexdigest()
        outputs = [
            {'returncode': 0, 'reason': None, 'output': json.dumps(inner)},
            {'returncode': 0, 'reason': None, 'output': ''},
        ]
        with (
            patch('intentbench.submissions.shutil.which', return_value='/usr/bin/docker'),
            patch('intentbench.submissions.bounded_process', side_effect=outputs),
        ):
            r = run_isolated(data, capsule, IMAGE)
        self.assertEqual(r['status'], 'worker_code_mismatch')
        self.assertFalse(r['benchmark_accepted'])
