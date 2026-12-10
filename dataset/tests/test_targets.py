import concurrent.futures
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from intentbench.tasks import task
from intentbench.core import QueryError
from intentbench.flexibility import header, obligation, replacement, summarize, outcome
from intentbench.structure import declarations
from intentbench.sandbox import Rejected
from intentbench.targets import reserve, evaluate, sealed
from intentbench.submissions import checker_fingerprint

ROOT = Path(__file__).resolve().parents[1]
IMAGE = 'intentbench/dafny@sha256:' + 'a' * 64


class WrittenTargetTests(unittest.TestCase):
    def test_every_task_loads_with_its_recorded_hashes(self):
        m = json.loads((ROOT / 'manifest.json').read_text())
        self.assertEqual(m['task_count'], len(m['tasks']))
        self.assertEqual(m['task_count'], len(list((ROOT / 'tasks').iterdir())))
        for row in m['tasks']:
            r, t = task(ROOT, row['id'])
            self.assertIn('unconstrained', t['scope_policy'])
            self.assertEqual(
                hashlib.sha256((ROOT / 'tasks' / r['id'] / 'program.dfy').read_bytes()).hexdigest(),
                r['program_sha256'],
            )

    def test_unknown_task_is_rejected(self):
        with self.assertRaises(QueryError):
            task(ROOT, 'F99-missing')

    def test_source_changed_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d)
            (r / 'manifest.json').write_bytes((ROOT / 'manifest.json').read_bytes())
            p = r / 'tasks/F08-batch_ids'
            p.mkdir(parents=True)
            (p / 'task.json').write_text('{}')
            with self.assertRaises(QueryError):
                task(r, 'F08-batch_ids')


class FlexibilityTests(unittest.TestCase):
    def test_probe_retains_helper_obligations(self):
        s = 'method h(x:int) returns (y:int) requires x>0 ensures y>x { y:=x+1; }'
        p = dict(helper='h', input_constraint='x==2', body='y:=3;', caller='var y:=IB_Boundary(2);')
        o = obligation(s, p).decode()
        self.assertIn('requires x>0', o)
        self.assertIn('ensures y>x', o)
        self.assertIn('requires x==2', o)
        self.assertNotIn('y:=x+1', o)

    def test_unsupported_header_fails_closed(self):
        for s in ['method h() ensures true', 'method h() ensures true {}\nmethod h() {}']:
            with self.assertRaises(Rejected):
                header(s, 'h')

    def test_complete_header_with_collection_literals_and_nested_comments(self):
        h = 'method h(x:int) returns (y:int)\nensures {y} == {x}\nensures map[0 := {y}][0] == {x}\n/* outer /* method fake() { } */ nested */\nensures y == x'
        self.assertEqual(header(h + '\n{ y:=x; }', 'h'), h)

    def test_replacement_preserves_every_contract_clause_without_fixing_inputs(self):
        s = 'method h(x:int) returns(y:int) requires x>0 ensures y>=x ensures {y}!={} {y:=x;}'
        result = replacement(s, dict(helper='h', body='y:=x+1;')).decode()
        self.assertIn('requires x>0', result)
        self.assertIn('ensures {y}!={}', result)
        self.assertIn('y:=x+1;', result)
        self.assertNotIn('requires x==', result)

    def test_budget_failure_is_unsolved_and_infrastructure_is_unscored(self):
        self.assertEqual(outcome({'status': 'wall_timeout'})['solved_within_budget'], False)
        self.assertEqual(outcome({'status': 'toolchain_mismatch'})['solved_within_budget'], None)
        self.assertEqual(
            outcome({'status': 'formal_contract_accepted', 'benchmark_accepted': True})[
                'solved_within_budget'
            ],
            True,
        )

    def test_scaffolds_retain_bodies_but_remove_helper_contracts(self):
        for row in json.loads((ROOT / 'manifest.json').read_text())['tasks']:
            path = ROOT / 'tasks' / row['id'] / 'contract_inference.dfy'
            if not path.exists():
                continue
            ref = (
                ROOT / 'grading/acceptance' / row['capsule'] / 'reference_candidate.dfy'
            ).read_text()
            scaffold = path.read_text()
            sd = {d['name']: d for d in declarations(scaffold)}
            for d in declarations(ref):
                other = sd[d['name']]
                self.assertEqual(ref[d['body'] : d['end']], scaffold[other['body'] : other['end']])
                if d['kind'] == 'method' and d['name'] != row['entry']:
                    self.assertNotRegex(
                        header(scaffold, d['name']), r'\b(requires|ensures|modifies|decreases)\b'
                    )

    def test_only_development_example_is_public(self):
        for p in (ROOT / 'grading/flexibility').glob('*/probes.json'):
            probes = json.loads(p.read_text())
            development = [r for r in probes if r['split'] == 'development']
            self.assertLessEqual(len(development), 1)
            if probes:
                self.assertTrue(any(r['split'] == 'held_out' for r in probes))
            public_path = ROOT / 'tasks' / p.parent.name / 'FREEDOM_EXAMPLE.json'
            if development:
                self.assertEqual(json.loads(public_path.read_text()), development[0])
            else:
                self.assertFalse(public_path.exists())

    def test_correctness_is_required_before_freedom(self):
        self.assertEqual(summarize(False, [{'formal_acceptance': True}])['status'], 'not_scored')

    def test_finite_fraction_not_global_maximality(self):
        r = summarize(
            True,
            [
                {'status': 'formal_contract_accepted', 'formal_acceptance': True},
                {'status': 'proof_or_intent_obligation_failed', 'formal_acceptance': False},
            ],
        )
        self.assertEqual(r['verified_compatibility_fraction'], 0.5)
        self.assertIn('Not global', r['scope'])
        self.assertEqual(r['compatibility_unproved'], 1)

    def test_unrecognized_probe_outcomes_are_inconclusive(self):
        for status in [
            'toolchain_mismatch',
            'worker_code_mismatch',
            'candidate_resolution_failed',
            'baseline_resolution_failed',
            'projection_missing_or_oversized',
            'soundness_audit_failed',
            'rejected',
            'future_unknown_status',
            '',
        ]:
            with self.subTest(status=status):
                r = summarize(True, [{'status': status, 'formal_acceptance': False}])
                self.assertEqual(r['status'], 'inconclusive')
                self.assertIsNone(r['score'])

    def test_inconsistent_probe_status_and_acceptance_are_inconclusive(self):
        for status, accepted in [
            ('formal_contract_accepted', False),
            ('proof_or_intent_obligation_failed', True),
            ('formal_contract_accepted', None),
        ]:
            with self.subTest(status=status, accepted=accepted):
                self.assertEqual(
                    summarize(True, [{'status': status, 'formal_acceptance': accepted}])['status'],
                    'inconclusive',
                )

    def test_embedded_solver_resource_diagnostic_is_inconclusive(self):
        for diagnostic in ['resource limit exceeded', 'out of memory', 'timed out']:
            with self.subTest(diagnostic=diagnostic):
                receipt = {
                    'status': 'proof_or_intent_obligation_failed',
                    'formal_acceptance': False,
                    'stages': {'proof': {'reason': None, 'output': diagnostic}},
                }
                self.assertEqual(summarize(True, [receipt])['status'], 'inconclusive')

    def test_isolated_receipt_acceptance_field_supported(self):
        r = summarize(True, [{'status': 'formal_contract_accepted', 'benchmark_accepted': True}])
        self.assertEqual(r['compatible_established'], 1)
        self.assertEqual(r['compatibility_unproved'], 0)

    def test_resource_and_unsupported_failures_unscored(self):
        for s in ['sandbox_unavailable', 'wall_timeout', 'unsupported_helper_contract_fragment']:
            self.assertEqual(summarize(True, [{'status': s}])['status'], 'inconclusive')

    def test_no_panel_is_not_zero_freedom(self):
        self.assertEqual(summarize(True, [])['status'], 'not_applicable')


class LifecycleTests(unittest.TestCase):
    def test_scored_replacements_and_held_out_probes_are_separate(self):
        deployment = dict(
            all_checks_passed=True,
            live_container_test=True,
            image=IMAGE,
            checker_fingerprint=checker_fingerprint(ROOT),
            helper_flexibility_smoke_passed=True,
            replacement_smoke_passed=True,
        )
        accepted = dict(status='formal_contract_accepted', benchmark_accepted=True)
        source = (ROOT / 'grading/flexibility/F08-batch_ids/flexible.dfy').read_bytes()
        with (
            tempfile.TemporaryDirectory() as d,
            patch('intentbench.targets.sealed', return_value=True),
            patch('intentbench.submissions.evaluate', return_value=accepted),
            patch('intentbench.submissions.run_isolated', return_value=accepted),
        ):
            r = evaluate(
                ROOT,
                'F08-batch_ids',
                'proof',
                source,
                IMAGE,
                deployment,
                'test',
                str(Path(d) / 'journal'),
                variant='contract_inference',
            )
        self.assertEqual(r['input_variant'], 'contract_inference')
        self.assertEqual(r['flexibility']['compatible_established'], 3)
        self.assertEqual(r['boundary_flexibility']['probe_count'], 7)
        self.assertTrue(r['solved_within_budget'])

    def test_full_pass_on_every_panel(self):
        deployment = dict(
            all_checks_passed=True,
            live_container_test=True,
            image=IMAGE,
            checker_fingerprint=checker_fingerprint(ROOT),
            helper_flexibility_smoke_passed=True,
            replacement_smoke_passed=True,
        )
        accepted = dict(status='formal_contract_accepted', benchmark_accepted=True)
        rejected = dict(status='proof_or_intent_obligation_failed', benchmark_accepted=False)
        source = (ROOT / 'grading/acceptance/H01-full/reference_candidate.dfy').read_bytes()

        def body(folder, replacement_id):
            path = ROOT / 'grading' / folder / 'H01/replacements.json'
            return next(r for r in json.loads(path.read_text()) if r['id'] == replacement_id)[
                'body'
            ]

        def grade(rejected_body=None):
            calls = []

            def checker(data, capsule, image):
                calls.append(capsule['harness.dfy'])
                if rejected_body and rejected_body.encode() in capsule['harness.dfy']:
                    return rejected
                return accepted

            with (
                tempfile.TemporaryDirectory() as d,
                patch('intentbench.targets.sealed', return_value=True),
                patch('intentbench.submissions.evaluate', return_value=accepted),
                patch('intentbench.submissions.run_isolated', side_effect=checker),
            ):
                r = evaluate(
                    ROOT, 'H01', 'proof', source, IMAGE, deployment, 'test', str(Path(d) / 'j')
                )
            return r, len(calls)

        r, calls = grade()
        self.assertEqual(calls, 5)  # each distinct replacement is checked once
        self.assertEqual(
            {k: len(v['replacements']) for k, v in r['panels'].items()},
            {'original': 4, 'expanded': 5, 'e1': 2, 'e1_expanded': 3},
        )
        self.assertTrue(
            all(
                r[k]
                for k in (
                    'full_pass',
                    'full_pass_expanded',
                    'e1_full_pass',
                    'e1_full_pass_expanded',
                )
            )
        )
        r, _ = grade(body('expanded', 'keep_max'))
        self.assertEqual(
            [
                r['full_pass'],
                r['full_pass_expanded'],
                r['e1_full_pass'],
                r['e1_full_pass_expanded'],
            ],
            [True, False, True, False],
        )
        r, _ = grade(body('feedback', 'same_batch'))
        self.assertEqual(
            [
                r['full_pass'],
                r['full_pass_expanded'],
                r['e1_full_pass'],
                r['e1_full_pass_expanded'],
            ],
            [False, False, True, True],
        )

    def test_panel_io_failure_preserves_accepted_proof(self):
        deployment = dict(
            all_checks_passed=True,
            live_container_test=True,
            image=IMAGE,
            checker_fingerprint=checker_fingerprint(ROOT),
            helper_flexibility_smoke_passed=True,
            replacement_smoke_passed=True,
        )
        source = (ROOT / 'grading/flexibility/F08-batch_ids/flexible.dfy').read_bytes()
        with (
            tempfile.TemporaryDirectory() as d,
            patch('intentbench.targets.sealed', return_value=True),
            patch(
                'intentbench.submissions.evaluate',
                return_value=dict(status='formal_contract_accepted', benchmark_accepted=True),
            ),
            patch(
                'intentbench.submissions.run_isolated',
                side_effect=OSError('fixture infrastructure failure'),
            ),
        ):
            r = evaluate(
                ROOT,
                'F08-batch_ids',
                'proof',
                source,
                IMAGE,
                deployment,
                'test',
                str(Path(d) / 'journal'),
            )
        self.assertTrue(r['benchmark_accepted'])
        self.assertTrue(r['solved_within_budget'])
        self.assertEqual(r['flexibility']['status'], 'inconclusive')
        self.assertEqual(r['boundary_flexibility']['status'], 'inconclusive')
        self.assertFalse(r['full_pass'])

    def test_old_receipt_without_replacement_smoke_is_rejected(self):
        deployment = dict(
            all_checks_passed=True,
            live_container_test=True,
            image=IMAGE,
            checker_fingerprint=checker_fingerprint(ROOT),
            helper_flexibility_smoke_passed=True,
        )
        with (
            patch('intentbench.targets.sealed', return_value=True),
            patch('intentbench.submissions.run_isolated') as launch,
        ):
            r = evaluate(
                ROOT, 'F08-batch_ids', 'proof', b'method f(){}', IMAGE, deployment, 'r', '/unused'
            )
        launch.assert_not_called()
        self.assertEqual(r['status'], 'deployment_not_validated')

    def test_atomic_single_attempt(self):
        with tempfile.TemporaryDirectory() as d:
            p = str(Path(d) / 'journal.sqlite')
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                outcomes = list(pool.map(lambda _: reserve(p, 'run-1', 'task-1'), range(8)))
            self.assertEqual(sum(outcomes), 1)

    def test_missing_deployment_never_launches(self):
        with (
            patch('intentbench.targets.sealed', return_value=True),
            patch('intentbench.submissions.run_isolated') as launch,
        ):
            r = evaluate(ROOT, 'F08-batch_ids', 'proof', b'method f(){}', IMAGE, {}, 'r', '/unused')
        launch.assert_not_called()
        self.assertEqual(r['status'], 'deployment_not_validated')

    def test_old_receipt_without_flex_smoke_rejected(self):
        d = dict(
            all_checks_passed=True,
            live_container_test=True,
            image=IMAGE,
            checker_fingerprint=checker_fingerprint(ROOT),
        )
        with (
            patch('intentbench.targets.sealed', return_value=True),
            patch('intentbench.submissions.run_isolated') as launch,
        ):
            r = evaluate(ROOT, 'F08-batch_ids', 'proof', b'method f(){}', IMAGE, d, 'r', '/unused')
        launch.assert_not_called()
        self.assertEqual(r['status'], 'deployment_not_validated')

    def test_unsealed_dataset_not_used(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(sealed(d))

    def test_seal_detects_modified_file(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d)
            (r / 'x').write_text('original')
            (r / 'DATASET_SHA256SUMS.json').write_text(
                json.dumps({'x': hashlib.sha256(b'original').hexdigest()})
            )
            self.assertTrue(sealed(r))
            (r / 'x').write_text('modified')
            self.assertFalse(sealed(r))
