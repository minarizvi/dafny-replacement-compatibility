"""Export saved Inspect logs and checker receipts. Offline: no model or checker calls."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from inspect_ai.log import read_eval_log

TOKENS = (
    'input_tokens',
    'output_tokens',
    'total_tokens',
    'input_tokens_cache_read',
    'input_tokens_cache_write',
    'reasoning_tokens',
)
SUMMARY = [
    'run_id',
    'trial_id',
    'model',
    'protocol',
    'condition',
    'suite',
    'token_budget_policy',
    'exploration_token_budget',
    'final_turn_reason',
    'truncated_responses',
    'task',
    'family',
    'expected_kind',
    'variant',
    'epoch',
    'status',
    'solved',
    'full_pass',
    'full_pass_expanded',
    'e1_full_pass',
    'e1_full_pass_expanded',
    'checks',
    'submission_kind',
    'receipt_status',
    'replacement_status',
    'replacement_passed',
    'replacement_total',
    'replacement_fraction',
    'boundary_status',
    'boundary_passed',
    'boundary_total',
    'boundary_fraction',
    'model_turns',
    'model_calls',
    'model_seconds',
    'participant_seconds',
    'local_check_seconds',
    'final_grading_seconds',
    'total_seconds',
    *TOKENS,
    'observed_api_cost_usd',
    'costed_calls',
    'cost_complete',
    'providers',
    'returned_models',
    'stop_reason',
    'error',
    'token_limit_usage',
    'token_limit',
    'token_limit_exceeded',
    'prompt_sha256',
    'submission_sha256',
    'submission_hash_ok',
    'receipt_hash_ok',
    'trial_dir',
    'log_file',
]
CALLS = [
    'run_id',
    'trial_id',
    'task',
    'epoch',
    'event_index',
    'requested_model',
    'returned_model',
    'provider',
    'response_id',
    'system_fingerprint',
    'service_tier',
    'seconds',
    'error',
    'retries',
    'stop_reason',
    'api_cost_usd',
    *TOKENS,
]
PROBES = [
    'run_id',
    'trial_id',
    'task',
    'epoch',
    'panel',
    'panel_status',
    'probe_id',
    'status',
    'established_compatible',
    'receipt_file',
]
CHECKS = [
    'run_id',
    'trial_id',
    'task',
    'epoch',
    'check',
    'kind',
    'status',
    'seconds',
    'sha256',
    'source_file',
    'receipt_file',
]
REVIEWS = ['trial_id', 'task', 'epoch', 'reviewer', 'labels', 'evidence', 'confidence', 'notes']


def read_json(path):
    return json.loads(path.read_text()) if path.is_file() else {}


def write_csv(path, rows, fields):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ''


def export(logs, folder):
    folder = Path(folder).resolve()
    config = read_json(folder / 'run-config.json')
    dataset_root = Path(__file__).resolve().parent / 'dataset'
    manifest = read_json(dataset_root / 'manifest.json')
    expected = {r['id']: r for r in manifest.get('tasks', [])}
    rows, calls, probes, checks, issues = [], [], [], [], []
    planned = set()
    for task_id in config.get('task_ids', []):
        planned.update((task_id, e) for e in range(1, config.get('epochs', 1) + 1))
    for log in logs:
        d = log.model_dump(mode='json') if hasattr(log, 'model_dump') else log
        ev = d.get('eval', {})
        if not config.get('task_ids'):
            planned.update(
                (t, e)
                for t in ev.get('dataset', {}).get('sample_ids', [])
                for e in range(1, (ev.get('config', {}).get('epochs') or 1) + 1)
            )
        for s in d.get('samples') or []:
            meta = s.get('metadata') or {}
            # Run folders are portable; old absolute paths refer to the original machine.
            trial = folder / Path(meta.get('trial_dir') or f'{s["id"]}-epoch-{s["epoch"]}').name
            metrics = {**meta, **read_json(trial / 'trial-metrics.json')}
            receipt = read_json(trial / 'final-receipt.json')
            score = next(iter((s.get('scores') or {}).values()), {})
            receipt = receipt or score.get('metadata') or {}
            submission = read_json(trial / 'submission.json')
            ident = dict(run_id=folder.name, trial_id=trial.name, task=s['id'], epoch=s['epoch'])
            sample_calls = []
            for index, event in enumerate(s.get('events') or []):
                if event.get('event') != 'model':
                    continue
                api = event.get('call') or {}
                response = api.get('response') or {}
                if not isinstance(response, dict):
                    response = {}
                output = event.get('output') or {}
                usage = output.get('usage') or {}
                api_usage = response.get('usage') or {}
                choices = output.get('choices') or [{}]
                call = {
                    **ident,
                    'event_index': index,
                    'requested_model': event.get('model'),
                    'returned_model': response.get('model') or output.get('model'),
                    'provider': response.get('provider'),
                    'response_id': response.get('id'),
                    'system_fingerprint': response.get('system_fingerprint'),
                    'service_tier': response.get('service_tier'),
                    'seconds': api.get('time') or event.get('working_time'),
                    'error': event.get('error') or api.get('error'),
                    'retries': event.get('retries'),
                    'stop_reason': choices[0].get('stop_reason'),
                    'api_cost_usd': api_usage.get('cost'),
                    **{k: usage.get(k) for k in TOKENS},
                }
                sample_calls.append(call)
            calls.extend(sample_calls)
            costs = [
                c['api_cost_usd']
                for c in sample_calls
                if isinstance(c['api_cost_usd'], (int, float))
            ]
            error = s.get('error')
            error_message = (
                (error.get('message') or str(error)) if isinstance(error, dict) else error
            )
            row = {
                **ident,
                'model': ev.get('model'),
                'protocol': metrics.get('protocol', config.get('protocol', '')),
                'condition': metrics.get('condition', config.get('condition', '')),
                'suite': expected.get(s['id'], {}).get('suite', ''),
                'token_budget_policy': config.get('token_budget_policy', ''),
                **{
                    k: metrics.get(k)
                    for k in (
                        'exploration_token_budget',
                        'final_turn_reason',
                        'truncated_responses',
                    )
                },
                'family': expected.get(s['id'], {}).get('family_id', s['id'].split('-')[0]),
                'expected_kind': (
                    'proof'
                    if expected[s['id']]['reference_expected_to_satisfy']
                    else 'counterexample'
                )
                if s['id'] in expected
                else '',
                'variant': metrics.get('input_variant', config.get('variant', '')),
                'status': 'sample_error' if error else receipt.get('outcome', 'unscored'),
                'solved': ''
                if error or not receipt
                else int(receipt.get('benchmark_accepted') is True),
                'checks': metrics.get('checks_used', len(list(trial.glob('check-[0-9]*.txt')))),
                'submission_kind': submission.get('kind'),
                'receipt_status': receipt.get('status'),
                'model_turns': metrics.get('model_turns', s.get('turn_count')),
                'model_calls': len(sample_calls),
                'model_seconds': sum(c['seconds'] or 0 for c in sample_calls)
                if sample_calls
                else None,
                **{
                    k: metrics.get(k)
                    for k in ('participant_seconds', 'local_check_seconds', 'final_grading_seconds')
                },
                'total_seconds': s.get('total_time'),
                'observed_api_cost_usd': sum(costs) if costs else None,
                'costed_calls': len(costs),
                'cost_complete': bool(sample_calls)
                and len(costs) == len(sample_calls)
                and not error
                and not any(c['error'] for c in sample_calls),
                'providers': ';'.join(
                    sorted({c['provider'] for c in sample_calls if c['provider']})
                ),
                'returned_models': ';'.join(
                    sorted({c['returned_model'] for c in sample_calls if c['returned_model']})
                ),
                'stop_reason': metrics.get('stop_reason', (s.get('limit') or {}).get('type', '')),
                'error': error_message,
                'token_limit_usage': s.get('token_limit_usage'),
                'token_limit': s.get('token_limit'),
                'token_limit_exceeded': (s.get('token_limit_usage') > s.get('token_limit'))
                if s.get('token_limit_usage') is not None and s.get('token_limit') is not None
                else None,
                'prompt_sha256': digest(trial / 'prompt.txt'),
                'submission_sha256': digest(trial / 'submission.txt'),
                'trial_dir': trial.name,
                'log_file': d.get('_source_file')
                or d.get('location')
                or ';'.join(
                    str(p.relative_to(folder)) for p in sorted((folder / 'logs').glob('*.eval'))
                ),
            }
            usages = list((s.get('model_usage') or {}).values())
            for key in TOKENS:
                values = [u[key] for u in usages if u.get(key) is not None]
                row[key] = sum(values) if values else None
            row['submission_hash_ok'] = (
                (row['submission_sha256'] == submission['sha256'])
                if submission.get('sha256')
                else None
            )
            receipt_hash = (receipt.get('operator_receipt') or {}).get('candidate_sha256')
            row['receipt_hash_ok'] = (
                (receipt_hash == row['submission_sha256']) if receipt_hash else None
            )
            witness_hash = (receipt.get('operator_receipt') or {}).get('witness_sha256')
            if witness_hash and (trial / 'submission.txt').is_file():
                try:
                    witness_data = json.loads((trial / 'submission.txt').read_text())
                    row['receipt_hash_ok'] = (
                        witness_hash
                        == hashlib.sha256(
                            json.dumps(witness_data, sort_keys=True).encode()
                        ).hexdigest()
                    )
                except ValueError:
                    row['receipt_hash_ok'] = False
            if row['submission_hash_ok'] is False or row['receipt_hash_ok'] is False:
                issues.append(f'Hash mismatch: {trial.name}')
            for key in ('full_pass', 'full_pass_expanded', 'e1_full_pass', 'e1_full_pass_expanded'):
                has = row['solved'] != '' and key in receipt
                row[key] = int(receipt[key] is True) if has else ''
            for name, key in [('replacement', 'flexibility'), ('boundary', 'boundary_flexibility')]:
                panel = receipt.get(key) or {}
                row.update(
                    {
                        f'{name}_status': panel.get('status'),
                        f'{name}_passed': panel.get('compatible_established'),
                        f'{name}_total': panel.get('probe_count'),
                        f'{name}_fraction': panel.get('verified_compatibility_fraction'),
                    }
                )
                # Every replacement is listed once, with the panel file it comes from.
                listed = (
                    receipt.get('operator_replacement_receipts') if name == 'replacement' else None
                )
                for p in listed or receipt.get('operator_' + key + '_receipts', []):
                    probes.append(
                        {
                            **ident,
                            'panel': p.get('panel_file', name),
                            'panel_status': panel.get('status'),
                            'probe_id': p.get('probe_id'),
                            'status': p.get('status'),
                            'established_compatible': p.get('benchmark_accepted') is True,
                            'receipt_file': f'{trial.name}/final-receipt.json',
                        }
                    )
            for p in sorted(trial.glob('check-[0-9]*.txt')):
                index = int(p.stem.split('-')[1])
                cm = read_json(trial / f'check-{index}-meta.json')
                cr = read_json(p.with_suffix('.json'))
                checks.append(
                    {
                        **ident,
                        'check': index,
                        'kind': cm.get('kind'),
                        'status': cr.get('status'),
                        'seconds': cm.get('seconds'),
                        'sha256': digest(p),
                        'source_file': f'{trial.name}/{p.name}',
                        'receipt_file': f'{trial.name}/{p.with_suffix(".json").name}',
                    }
                )
            rows.append(row)
    observed = [(r['task'], r['epoch']) for r in rows]
    if len(set(observed)) != len(observed):
        issues.append('Duplicate task/epoch in this run: investigate before aggregation.')
    missing = sorted(planned - set(observed))
    for task_id, epoch in missing:
        rows.append(
            dict(
                run_id=folder.name,
                trial_id=f'{task_id}-missing-epoch-{epoch}',
                model=config.get('model'),
                task=task_id,
                epoch=epoch,
                variant=config.get('variant'),
                status='missing_sample',
            )
        )
    for filename, table, fields in [
        ('summary.csv', rows, SUMMARY),
        ('model-calls.csv', calls, CALLS),
        ('probes.csv', probes, PROBES),
        ('checks.csv', checks, CHECKS),
    ]:
        write_csv(folder / filename, table, fields)
    review_path = folder / 'review.csv'
    reviews = []
    if review_path.exists():
        with review_path.open() as f:
            reviews = list(csv.DictReader(f))
    reviewed_ids = {r['trial_id'] for r in reviews}
    reviews.extend(
        {k: r.get(k, '') for k in ('trial_id', 'task', 'epoch')}
        for r in rows
        if r['trial_id'] not in reviewed_ids
    )
    write_csv(review_path, reviews, REVIEWS)
    notes = {
        'sample_rows': len(rows),
        'missing_samples': len(missing),
        'model_calls': len(calls),
        'costed_calls': sum(c['api_cost_usd'] is not None for c in calls),
        'observed_api_cost_usd': sum(
            c['api_cost_usd'] for c in calls if isinstance(c['api_cost_usd'], (int, float))
        )
        if any(isinstance(c['api_cost_usd'], (int, float)) for c in calls)
        else None,
        'issues': issues,
        'notes': [
            'Missing values stay blank; they are not zeros.',
            'API cost is response usage.cost, not Inspect price estimates. Missing or interrupted responses can hide billed usage; reconcile with the provider dashboard.',
            'Reasoning tokens are a subset of output tokens; do not add them again. Inspect total_tokens includes its cached-input accounting.',
            'False established_compatible means no proof was established, not semantic incompatibility.',
            'Review labels are preserved on re-export. Model API requests/responses, prompts and transcript events remain in the original .eval log.',
        ],
    }
    (folder / 'export-notes.json').write_text(json.dumps(notes, indent=2) + '\n')
    return rows


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('run_dir', type=Path)
    args = parser.parse_args()
    paths = sorted((args.run_dir / 'logs').glob('*.eval'))
    if not paths:
        parser.error('No .eval logs found in run_dir/logs.')
    logs = [
        {
            **read_eval_log(p).model_dump(mode='json'),
            '_source_file': str(p.relative_to(args.run_dir)),
        }
        for p in paths
    ]
    export(logs, args.run_dir)
    print(f'Offline export saved to {args.run_dir}')


if __name__ == '__main__':
    main()
