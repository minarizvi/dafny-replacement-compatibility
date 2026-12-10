"""Report semantics: missing evidence must not become a pass, a zero cost or a zero score."""

import csv
import json
import tempfile
import unittest
from pathlib import Path
from export_results import export


class ExportTests(unittest.TestCase):
    def fixture(self, folder, *, error=None, cost=0.012, panel_status='finite_panel'):
        trial = folder / 'F08-batch_ids-test'
        trial.mkdir(exist_ok=True)
        receipt = {
            'status': 'formal_contract_accepted',
            'outcome': 'solved',
            'benchmark_accepted': True,
            'flexibility': {
                'status': panel_status,
                'compatible_established': 1,
                'probe_count': 1,
                'verified_compatibility_fraction': 1 if panel_status == 'finite_panel' else None,
            },
            'operator_flexibility_receipts': [
                {'probe_id': 'p', 'status': 'formal_contract_accepted', 'benchmark_accepted': True}
            ],
        }
        (trial / 'final-receipt.json').write_text(json.dumps(receipt))
        return [
            {
                'eval': {
                    'model': 'test/model',
                    'dataset': {'sample_ids': ['F08-batch_ids']},
                    'config': {'epochs': 1},
                },
                'samples': [
                    {
                        'id': 'F08-batch_ids',
                        'epoch': 1,
                        'metadata': {'trial_dir': '/old/machine/F08-batch_ids-test'},
                        'error': error,
                        'events': [
                            {
                                'event': 'model',
                                'output': {'usage': {'output_tokens': 10, 'reasoning_tokens': 3}},
                                'call': {
                                    'response': {
                                        'model': 'returned/model',
                                        'provider': 'test',
                                        'usage': {'cost': cost},
                                    }
                                },
                            }
                        ],
                        'model_usage': {
                            'test/model': {
                                'input_tokens': 5,
                                'output_tokens': 10,
                                'total_tokens': 15,
                                'reasoning_tokens': 3,
                            }
                        },
                    }
                ],
            }
        ]

    def test_portable_paths_actual_cost_and_no_reasoning_double_count(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            rows = export(self.fixture(folder), folder)
            self.assertEqual(rows[0]['solved'], 1)
            self.assertEqual(rows[0]['observed_api_cost_usd'], 0.012)
            self.assertEqual(rows[0]['total_tokens'], 15)
            self.assertTrue(rows[0]['cost_complete'])
            with (folder / 'probes.csv').open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 1)

    def test_missing_cost_and_inconclusive_panel_stay_missing(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            row = export(self.fixture(folder, cost=None, panel_status='inconclusive'), folder)[0]
            self.assertIsNone(row['observed_api_cost_usd'])
            self.assertFalse(row['cost_complete'])
            self.assertIsNone(row['replacement_fraction'])
            self.assertEqual(row['solved'], 1)

    def test_sample_error_and_unstarted_slots_are_not_zero_scores(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / 'run-config.json').write_text(
                json.dumps({'task_ids': ['F08-batch_ids'], 'epochs': 2})
            )
            rows = export(
                self.fixture(folder, error={'message': 'API unavailable'}, cost=None), folder
            )
            self.assertEqual(rows[0]['solved'], '')
            self.assertEqual(rows[0]['error'], 'API unavailable')
            self.assertEqual(rows[1]['status'], 'missing_sample')
            self.assertNotIn('solved', rows[1])

    def test_review_is_preserved_and_bad_hash_is_flagged(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            logs = self.fixture(folder)
            trial = folder / 'F08-batch_ids-test'
            (trial / 'submission.txt').write_text('actual')
            (trial / 'submission.json').write_text(json.dumps({'kind': 'proof', 'sha256': 'wrong'}))
            export(logs, folder)
            review = folder / 'review.csv'
            review.write_text(
                review.read_text().replace(
                    'F08-batch_ids,1,,,,,', 'F08-batch_ids,1,Me,unclear,evidence,low,note'
                )
            )
            before = review.read_text()
            self.assertIn('Me,unclear,evidence,low,note', before)
            export(logs, folder)
            self.assertEqual(review.read_text(), before)
            self.assertTrue(json.loads((folder / 'export-notes.json').read_text())['issues'])


if __name__ == '__main__':
    unittest.main()
