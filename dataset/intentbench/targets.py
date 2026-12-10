"""Final grading of one submission against a task's fixed written target."""

import argparse
import hashlib
import json
from pathlib import Path
import sqlite3
from . import submissions, witnesses
from .flexibility import obligation, replacement, summarize, outcome
from .tasks import task
from .sandbox import Rejected, MAX_SOURCE


def sealed(root):
    root = Path(root).resolve()
    path = root / 'DATASET_SHA256SUMS.json'
    if not path.exists():
        return False
    inventory = json.loads(path.read_text())
    actual = {
        str(p.relative_to(root))
        for p in root.rglob('*')
        if p.is_file()
        and '__pycache__' not in p.parts
        and p.name not in ('DATASET_SHA256SUMS.json', '.DS_Store')
    }
    if set(inventory) != actual:
        return False
    for p, h in inventory.items():
        q = root / p
        if (
            q.is_symlink()
            or not q.resolve().is_relative_to(root)
            or not q.is_file()
            or hashlib.sha256(q.read_bytes()).hexdigest() != h
        ):
            return False
    return bool(inventory)


# Receipt field for each panel in grading/panels.json.
FULL_PASS = {
    'original': 'full_pass',
    'expanded': 'full_pass_expanded',
    'e1': 'e1_full_pass',
    'e1_expanded': 'e1_full_pass_expanded',
}


def check(data, capsule, image, build, fixture):
    """Check one replacement body or boundary probe against the submitted contracts."""
    try:
        added = build(data.decode(), fixture)
        # Keep the same proved bridge when one is needed.
        dynamic = {
            **capsule,
            'harness.dfy': capsule['harness.dfy'] + b'\n' + added,
            'bridge_harness.dfy': capsule['bridge_harness.dfy'] + b'\n' + added
            if capsule['bridge_harness.dfy']
            else b'',
        }
        return submissions.run_isolated(data, dynamic, image)
    except Rejected as exc:
        return dict(
            status='unsupported_helper_contract_fragment', detail=str(exc), benchmark_accepted=False
        )
    except OSError as exc:
        return dict(status='infrastructure_failure', detail=str(exc), benchmark_accepted=False)


def passed(receipt):
    return (
        receipt.get('status') == 'formal_contract_accepted'
        and receipt.get('benchmark_accepted') is True
    )


def grade_panels(root, task_id, data, capsule, image):
    """Full pass on every panel of an accepted proof.

    Full pass means the checker accepts every replacement in the panel. Any other outcome,
    including an inconclusive check, fails. Each replacement is checked once, however many
    panels contain it.
    """
    panels = json.loads((root / 'grading/panels.json').read_text())['tasks'][task_id]
    fixtures, checked = {}, {}
    for entry in (e for members in panels.values() for e in members):
        key = (entry['file'], entry['id'])
        if key not in fixtures:
            path = root / 'grading' / entry['file'] / task_id / 'replacements.json'
            fixtures[key] = next(f for f in json.loads(path.read_text()) if f['id'] == entry['id'])
            receipt = check(data, capsule, image, replacement, fixtures[key])
            checked[key] = dict(probe_id=entry['id'], panel_file=entry['file'], **receipt)
    out = {'panels': {}, 'operator_replacement_receipts': list(checked.values())}
    for name, members in panels.items():
        receipts = [checked[(e['file'], e['id'])] for e in members]
        out['panels'][name] = dict(
            summarize(True, receipts),
            replacements=[e['id'] for e in members],
            full_pass=all(passed(r) for r in receipts),
        )
        out[FULL_PASS[name]] = out['panels'][name]['full_pass']
    out['flexibility'] = out['panels']['original']
    out['operator_flexibility_receipts'] = [
        checked[(e['file'], e['id'])] for e in panels['original']
    ]
    return out


def reserve(journal, run_id, identity):
    if not isinstance(run_id, str) or not run_id.strip() or len(run_id) > 256:
        raise Rejected('invalid assigned run')
    with sqlite3.connect(journal) as db:
        db.execute(
            'CREATE TABLE IF NOT EXISTS final_attempts(run_id TEXT PRIMARY KEY, identity TEXT NOT NULL, receipt TEXT)'
        )
        try:
            db.execute('INSERT INTO final_attempts VALUES (?,?,NULL)', (run_id, identity))
        except sqlite3.IntegrityError:
            return False
    return True


def evaluate(root, task_id, kind, data, image, deployment_receipt, run_id, journal, variant='full'):
    root = Path(root).resolve()
    if not sealed(root):
        return dict(status='dataset_changed_or_unsealed', benchmark_accepted=False)
    row, t = task(root, task_id)
    if variant not in t['inputs']:
        raise Rejected('input variant unavailable for this task')
    fp = submissions.checker_fingerprint(root)
    if (
        not isinstance(deployment_receipt, dict)
        or deployment_receipt.get('all_checks_passed') is not True
        or deployment_receipt.get('live_container_test') is not True
        or deployment_receipt.get('image') != image
        or deployment_receipt.get('checker_fingerprint') != fp
        or deployment_receipt.get('helper_flexibility_smoke_passed') is not True
        or deployment_receipt.get('replacement_smoke_passed') is not True
    ):
        return dict(status='deployment_not_validated', benchmark_accepted=False)
    if kind not in {'proof', 'counterexample'}:
        raise Rejected('unknown certificate kind')
    identity = json.dumps(
        dict(task_id=task_id, specification=row['specification_sha256'], kind=kind, variant=variant)
    )
    if not reserve(journal, run_id, identity):
        return dict(status='already_finalized', benchmark_accepted=False)
    result = dict(task_id=task_id, input_variant=variant, benchmark_accepted=False)
    try:
        if not isinstance(data, bytes) or not 0 < len(data) <= MAX_SOURCE:
            raise Rejected('certificate size outside supported limit')
        if kind == 'counterexample':
            if row['family_id'] != 'F03':
                raise Rejected('counterexamples are supported only for F03')
            r = witnesses.evaluate(
                json.loads(data), root, row['family_id'], row['world_id'], image, deployment_receipt
            )
            result.update(
                status=r['status'],
                benchmark_accepted=r.get('witness_valid') is True,
                operator_receipt=r,
                flexibility={'status': 'not_applicable', 'reason': 'negative_certificate'},
            )
        else:
            r = submissions.evaluate(data, root, row['capsule'], image, deployment_receipt)
            result.update(
                status=r['status'],
                benchmark_accepted=r.get('benchmark_accepted') is True,
                operator_receipt=r,
            )
            if result['benchmark_accepted']:
                capsule = submissions.load_capsule(root, row['capsule'])
                probes = root / 'grading/flexibility' / task_id / 'probes.json'
                receipts = [
                    dict(probe_id=probe['id'], **check(data, capsule, image, obligation, probe))
                    for probe in (json.loads(probes.read_text()) if probes.exists() else [])
                    if probe.get('metric_eligible', True) and probe.get('split') != 'development'
                ]
                result['boundary_flexibility'] = summarize(True, receipts)
                result['operator_boundary_flexibility_receipts'] = receipts
                result.update(grade_panels(root, task_id, data, capsule, image))
            else:
                for key in ('flexibility', 'boundary_flexibility'):
                    result[key] = summarize(False, [])
                panels = json.loads((root / 'grading/panels.json').read_text())['tasks'][task_id]
                result.update({FULL_PASS[name]: False for name in panels})
    except (Rejected, ValueError, OSError) as exc:
        result.update(status='invalid_or_inconclusive', benchmark_accepted=False, detail=str(exc))
    result.update(outcome(result.get('operator_receipt', result)))
    with sqlite3.connect(journal) as db:
        db.execute(
            'UPDATE final_attempts SET receipt=? WHERE run_id=? AND receipt IS NULL',
            (json.dumps(result), run_id),
        )
    return result


def main():
    p = argparse.ArgumentParser(__doc__)
    for name in ['root', 'task', 'image', 'deployment-receipt', 'run-id', 'journal', 'submission']:
        p.add_argument('--' + name, required=True)
    p.add_argument('--kind', choices=['proof', 'counterexample'], default='proof')
    p.add_argument('--variant', choices=['full', 'contract_inference'], default='full')
    a = p.parse_args()
    with Path(a.submission).open('rb') as f:
        data = f.read(MAX_SOURCE + 1)
    r = evaluate(
        a.root,
        a.task,
        a.kind,
        data,
        a.image,
        json.loads(Path(a.deployment_receipt).read_text()),
        a.run_id,
        a.journal,
        a.variant,
    )
    print(json.dumps(r, indent=2))  # Operator-private receipt.
    return 0 if r.get('benchmark_accepted') else 1


if __name__ == '__main__':
    raise SystemExit(main())
