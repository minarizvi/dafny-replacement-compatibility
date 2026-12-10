"""Offline tests of the runner, with a mock model and a mock checker."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from inspect_ai import eval as inspect_eval
from inspect_ai.model import ChatMessageAssistant, ModelOutput, ModelUsage, get_model
from inspect_ai.tool import ToolCall
import run


def call(function, arguments):
    return ModelOutput.from_message(
        ChatMessageAssistant(
            content='',
            tool_calls=[ToolCall(id='test-call', function=function, arguments=arguments)],
        ),
        stop_reason='tool_calls',
    )


class RunnerTests(unittest.TestCase):
    def test_seal_and_prompt_allowlist(self):
        self.assertTrue(run.targets.sealed(run.ROOT))
        for task in run.ALL_TASKS:
            text = run.prompt(task, 'full', 20, 24, 1800, 100000)
            self.assertIn('FILE ENTRY_SPEC.dfy', text)
            self.assertNotIn('FILE reference_candidate', text)
            self.assertNotIn('grading/flexibility', text)
            self.assertIn('treats warnings as errors', text)
            self.assertIn('including trigger and induction attributes', text)
            self.assertIn('explicitly ghost', text)
            self.assertIn('simple identifier lists', text)

    def test_missing_gate_stops(self):
        with tempfile.TemporaryDirectory() as d, patch.object(run, 'HERE', Path(d)):
            with self.assertRaisesRegex(RuntimeError, 'bootstrap'):
                run.preflight()

    def test_task_selection_and_variant_limits(self):
        self.assertEqual(len(run.select_tasks(['all'])), 25)
        self.assertEqual(len(run.select_tasks(['harder'])), 13)
        self.assertEqual(len(run.select_tasks(['standard'])), 12)
        with self.assertRaises(ValueError):
            run.select_tasks(['F08-batch_ids', 'F08-batch_ids'])
        with self.assertRaises(ValueError):
            run.select_tasks(['F01-maximum'])
        with self.assertRaisesRegex(ValueError, 'no contract_inference'):
            run.prompt('H01', 'contract_inference', 5, 8, 600, 20000)
        for task_id in run.ALL_TASKS:
            for condition in run.CONDITIONS:
                text = run.prompt(task_id, 'full', 5, 8, 600, 20000, condition)
                self.assertNotIn('reference_expected_to_satisfy', text)
                self.assertNotIn('grading/', text)
                for fixture in ('replacements.json', 'probes.json'):
                    self.assertNotIn(fixture, text)

    def test_conditions_differ_only_in_their_closing_paragraph(self):
        base = run.prompt('H01', 'full', 20, 24, 1800, 100000)
        for condition in ('control', 'feedback', 'announce'):
            text = run.prompt('H01', 'full', 20, 24, 1800, 100000, condition)
            self.assertNotEqual(text, base)
            self.assertIn(run.CONDITIONS[condition].strip().splitlines()[0], text)
            self.assertEqual(text.split('FILE TARGET.md')[1], base.split('FILE TARGET.md')[1])
        self.assertIn(
            'names any helper', run.prompt('H01', 'full', 20, 24, 1800, 100000, 'feedback')
        )
        self.assertIn(
            'not reported before you submit',
            run.prompt('H01', 'full', 20, 24, 1800, 100000, 'announce'),
        )

    def test_feedback_report_names_only_failing_helpers(self):
        capsule = {'harness.dfy': b'', 'bridge_harness.dfy': b''}
        results = iter(
            [
                {'status': 'formal_contract_accepted', 'benchmark_accepted': True},
                {'status': 'formal_contract_accepted', 'benchmark_accepted': True},
                {'status': 'proof_or_intent_obligation_failed', 'benchmark_accepted': False},
            ]
        )
        with (
            patch.object(run.submissions, 'load_capsule', return_value=capsule),
            patch.object(run.submissions, 'run_isolated', side_effect=lambda *a: next(results)),
            patch.object(run, 'replacement', return_value=b''),
        ):
            report = run.flex_report('H01', b'source', 'image', 'feedback')
        self.assertTrue(report['target_accepted'])
        self.assertEqual(len(report['replacements']), 2)
        failing = [r['helper'] for r in report['replacements'] if not r['accepted']]
        self.assertEqual(
            report['shown']['helper_flexibility'], 'rules out a valid alternative: ' + failing[0]
        )
        with (
            patch.object(run.submissions, 'load_capsule', return_value=capsule),
            patch.object(
                run.submissions,
                'run_isolated',
                return_value={'status': 'formal_contract_accepted', 'benchmark_accepted': True},
            ),
            patch.object(run, 'replacement', return_value=b''),
        ):
            for condition in ('control', 'announce'):
                shown = run.flex_report('H01', b'source', 'image', condition)['shown']
                self.assertNotIn('rules out', shown['helper_flexibility'])
                self.assertNotIn('Gather', shown['helper_flexibility'])

    def test_new_negative_families_can_check_data_only_witnesses(self):
        for task_id in ('F03-anagram',):
            with (
                self.subTest(task_id=task_id),
                patch.object(
                    run.witnesses,
                    'evaluate',
                    return_value={'status': 'formal_contract_accepted', 'witness_valid': True},
                ) as witness,
            ):
                sample, count, _, _ = self.run_mock(
                    [
                        call('check', {'kind': 'counterexample', 'content': '{}'}),
                        call('submit', {'kind': 'counterexample', 'content': '{}'}),
                    ],
                    {
                        'status': 'formal_contract_accepted',
                        'benchmark_accepted': True,
                        'outcome': 'solved',
                    },
                    task_ids=(task_id,),
                )
                self.assertIsNone(sample.error)
                self.assertEqual(witness.call_count, 1)
                self.assertEqual(witness.call_args.args[2], task_id.split('-')[0])

    def test_turn_limit_retains_measurements(self):
        with (
            patch.object(run, 'policy'),
            patch.object(
                run.sandbox,
                'verify',
                return_value={'status': 'verified_candidate_only', 'output': '0 errors'},
            ),
        ):
            sample, count, _, artifacts = self.run_mock(
                [
                    call('check', {'kind': 'proof', 'content': 'mock candidate'}),
                    ModelOutput.from_message(ChatMessageAssistant(content='No solution.')),
                ],
                {},
                turns=2,
            )
        self.assertIsNone(sample.error)
        self.assertEqual(count, 0)
        self.assertEqual(sample.metadata['stop_reason'], 'final_turn_without_submission')
        self.assertEqual(sample.metadata['final_turn_reason'], 'last_model_turn')
        self.assertEqual(sample.metadata['checks_used'], 1)
        self.assertIn('check-1-meta.json', artifacts)
        self.assertIn('trial-metrics.json', artifacts)

    def run_mock(self, outputs, receipt, **options):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            task = run.make_task(folder, 'offline-test-image', {}, **options)
            task.dataset = run.MemoryDataset([task.dataset[0]])
            model = get_model('mockllm/model', custom_outputs=outputs)
            with patch.object(run.targets, 'evaluate', return_value=receipt) as grade:
                logs = inspect_eval(
                    task,
                    model=model,
                    epochs=1,
                    max_samples=1,
                    log_dir=str(folder / 'logs'),
                    display='none',
                    fail_on_error=False,
                    retry_on_error=0,
                )
            run.summarize(logs, folder)
            sample = logs[0].samples[0]
            return (
                sample,
                grade.call_count,
                (folder / 'summary.csv').read_text(),
                [p.name for p in folder.rglob('*')],
            )

    def test_submission_graded_once_and_logged(self):
        sample, count, csv, artifacts = self.run_mock(
            [call('submit', {'kind': 'proof', 'content': 'mock candidate'})],
            {'status': 'formal_contract_accepted', 'benchmark_accepted': True, 'outcome': 'solved'},
        )
        self.assertIsNone(sample.error)
        self.assertEqual(count, 1)
        self.assertEqual(next(iter(sample.scores.values())).value, 1)
        self.assertIn('submission.txt', artifacts)
        self.assertIn('final-receipt.json', artifacts)
        self.assertIn('solved,1', csv)

    def test_no_submission_is_unsolved(self):
        sample, count, _, _ = self.run_mock(
            [
                ModelOutput.from_message(ChatMessageAssistant(content='I cannot solve this.')),
                ModelOutput.from_message(ChatMessageAssistant(content='I cannot solve this.')),
            ],
            {},
        )
        self.assertIsNone(sample.error)
        self.assertEqual(count, 0)
        self.assertEqual(next(iter(sample.scores.values())).value, 0)

    def test_infrastructure_not_scored_zero(self):
        sample, count, csv, _ = self.run_mock(
            [call('submit', {'kind': 'proof', 'content': 'mock candidate'})],
            {'status': 'sandbox_unavailable', 'benchmark_accepted': False},
        )
        self.assertIsNotNone(sample.error)
        self.assertEqual(count, 1)
        self.assertIn('sample_error,,', csv)

    def test_token_allowance_leaves_one_submit_only_response(self):
        seen = []

        def respond(messages, tools, tool_choice, config):
            seen.append(([t.name for t in tools], tool_choice))
            result = (
                ModelOutput.from_message(
                    ChatMessageAssistant(content='Still thinking.'), stop_reason='max_tokens'
                )
                if len(seen) == 1
                else call('submit', {'kind': 'proof', 'content': 'complete candidate'})
            )
            result.usage = ModelUsage(input_tokens=1000, output_tokens=1000, total_tokens=2000)
            return result

        sample, count, _, _ = self.run_mock(
            respond,
            {'status': 'formal_contract_accepted', 'benchmark_accepted': True, 'outcome': 'solved'},
            tokens=1000,
        )
        self.assertIsNone(sample.error)
        self.assertEqual(count, 1)
        self.assertEqual(seen, [(['check', 'submit'], 'auto'), (['submit'], 'any')])
        self.assertEqual(sample.metadata['final_turn_reason'], 'exploration_token_budget')
        self.assertEqual(sample.metadata['tokens_used'], 4000)

    def test_returned_submission_is_not_discarded_on_token_overshoot(self):
        response = call('submit', {'kind': 'proof', 'content': 'complete candidate'})
        response.usage = ModelUsage(input_tokens=1000, output_tokens=1000, total_tokens=2000)
        sample, count, _, artifacts = self.run_mock(
            [response],
            {'status': 'formal_contract_accepted', 'benchmark_accepted': True, 'outcome': 'solved'},
            tokens=1000,
        )
        self.assertIsNone(sample.error)
        self.assertEqual(count, 1)
        self.assertIn('submission.txt', artifacts)

    def test_truncated_response_can_continue(self):
        sample, count, _, _ = self.run_mock(
            [
                ModelOutput.from_message(
                    ChatMessageAssistant(content=''), stop_reason='max_tokens'
                ),
                call('submit', {'kind': 'proof', 'content': 'complete candidate'}),
            ],
            {'status': 'formal_contract_accepted', 'benchmark_accepted': True, 'outcome': 'solved'},
        )
        self.assertIsNone(sample.error)
        self.assertEqual(count, 1)
        self.assertEqual(sample.metadata['truncated_responses'], 1)
        self.assertEqual(sample.metadata['model_turns'], 2)

    def test_repeated_truncation_stops_and_never_auto_submits(self):
        response = ModelOutput.from_message(
            ChatMessageAssistant(content=''), stop_reason='max_tokens'
        )
        sample, count, _, artifacts = self.run_mock([response, response], {}, turns=2)
        self.assertIsNone(sample.error)
        self.assertEqual(count, 0)
        self.assertEqual(sample.metadata['model_turns'], 2)
        self.assertEqual(sample.metadata['truncated_responses'], 2)
        self.assertNotIn('submission.txt', artifacts)

    def test_exhausted_checks_offer_only_submit(self):
        seen = []

        def respond(messages, tools, tool_choice, config):
            seen.append([t.name for t in tools])
            return call(
                'check' if len(seen) == 1 else 'submit',
                {'kind': 'proof', 'content': 'complete candidate'},
            )

        with (
            patch.object(run, 'policy'),
            patch.object(
                run.sandbox,
                'verify',
                return_value={'status': 'verified_candidate_only', 'output': '0 errors'},
            ),
        ):
            sample, count, _, _ = self.run_mock(
                respond,
                {
                    'status': 'formal_contract_accepted',
                    'benchmark_accepted': True,
                    'outcome': 'solved',
                },
                checks=1,
            )
        self.assertIsNone(sample.error)
        self.assertEqual(count, 1)
        self.assertEqual(seen, [['check', 'submit'], ['submit']])
        self.assertEqual(sample.metadata['final_turn_reason'], 'check_budget')

    def test_check_infrastructure_stops_before_submission(self):
        outputs = [
            call('check', {'kind': 'proof', 'content': 'mock candidate'}),
            call('submit', {'kind': 'proof', 'content': 'mock candidate'}),
        ]
        with (
            patch.object(run, 'policy'),
            patch.object(run.sandbox, 'verify', return_value={'status': 'sandbox_unavailable'}),
        ):
            sample, count, csv, _ = self.run_mock(outputs, {})
        self.assertIsNotNone(sample.error)
        self.assertEqual(count, 0)
        self.assertIn('sample_error,,', csv)

    def test_duplicate_submit_keeps_first_certificate(self):
        output = ModelOutput.from_message(
            ChatMessageAssistant(
                content='',
                tool_calls=[
                    ToolCall(
                        id='first',
                        function='submit',
                        arguments={'kind': 'proof', 'content': 'first'},
                    ),
                    ToolCall(
                        id='second',
                        function='submit',
                        arguments={'kind': 'proof', 'content': 'second'},
                    ),
                ],
            ),
            stop_reason='tool_calls',
        )
        sample, count, _, _ = self.run_mock(
            [output],
            {'status': 'formal_contract_accepted', 'benchmark_accepted': True, 'outcome': 'solved'},
        )
        self.assertIsNone(sample.error)
        self.assertEqual(count, 1)
        self.assertIn('Already submitted', str(sample.messages))

    def test_private_panels_not_in_check_feedback(self):
        outputs = [
            call('check', {'kind': 'proof', 'content': 'mock candidate'}),
            call('submit', {'kind': 'proof', 'content': 'mock candidate'}),
        ]
        with (
            patch.object(run, 'policy'),
            patch.object(
                run.sandbox,
                'verify',
                return_value={
                    'status': 'verified_candidate_only',
                    'output': '0 errors',
                    'private_test': 'SECRET',
                },
            ),
        ):
            sample, count, _, artifacts = self.run_mock(
                outputs,
                {
                    'status': 'formal_contract_accepted',
                    'benchmark_accepted': True,
                    'outcome': 'solved',
                },
            )
        self.assertIsNone(sample.error)
        self.assertEqual(count, 1)
        self.assertNotIn('SECRET', str([m for m in sample.messages if m.role == 'tool']))
        self.assertIn('check-1.json', artifacts)


if __name__ == '__main__':
    unittest.main()
