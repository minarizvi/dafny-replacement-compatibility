"""Data-only negative certificates checked against fixed source and target clauses.

The generated caller asserts the actual result and negates the copied target
postcondition. It reuses the existing verified program; no solver code is executed
and no new algorithmic proof is used. Only trusted fixtures may run on the host.
"""

import hashlib
import json
from pathlib import Path
import re
from .core import QueryError, behavior
from .sandbox import Rejected
from .submissions import checker_fingerprint, load_capsule, run_isolated


def sha(data):
    return hashlib.sha256(data).hexdigest()


def string(value):
    # Numeric char casts avoid source injection and language-specific escaping.
    return '[' + ', '.join(f'({ord(c)} as char)' for c in value) + ']'


def prepare(root, family_id, world_id, witness):
    root = Path(root).resolve()
    if family_id != 'F03':
        raise QueryError('counterexamples are supported only for F03')
    if not isinstance(witness, dict) or set(witness) != {'input', 'output'}:
        raise QueryError('a witness has exactly input and output fields')
    catalog = json.loads((root / 'grading/worlds' / family_id / 'catalog.json').read_text())
    worlds = {w['id']: w for w in catalog['worlds']}
    if world_id not in worlds:
        raise QueryError('unknown evaluator-selected world')
    answer = behavior(worlds[world_id], witness['input'], witness['output'])
    if answer['status'] in {'unknown', 'outside_domain'}:
        return {'status': answer['status'], 'reason': answer.get('reason'), 'witness_valid': False}
    inputs, output = witness['input'], witness['output']
    if any(len(v) > 64 for v in inputs.values()):
        return {'status': 'unsupported', 'reason': 'witness_resource_limit', 'witness_valid': False}
    # This fast rejection can reject a bug due to an oracle error, but cannot accept
    # one: all acceptance is by the generated Dafny obligation below.
    if answer['status'] == 'allowed':
        return {
            'status': 'witness_not_demonstrated',
            'reason': 'reported_output_permitted',
            'witness_valid': False,
        }
    target_id = f'{family_id}-{world_id}-neutral'
    capsule = load_capsule(root, target_id)
    manifest = json.loads((root / 'grading/acceptance/manifest.json').read_text())
    record = next(r for r in manifest['capsules'] if r['id'] == f'{family_id}-w1-neutral')
    source = (root / record['directory'] / 'reference_candidate.dfy').read_bytes()
    if sha(source) != record['files']['reference_candidate.dfy']:
        raise Rejected('changed trusted fixed-code reference')
    base = load_capsule(root, record['id'])['baseline.dfy']
    if base != capsule['baseline.dfy']:
        raise Rejected('target has different executable baseline')
    declarations, separator, method = (
        capsule['harness.dfy'].decode().partition('method IB_CheckIntent')
    )
    header, brace, tail = method.partition('\n{')
    if not separator or not brace:
        raise Rejected('unsupported trusted target shape')
    markers = list(re.finditer(r'\b(requires|ensures|modifies|reads|decreases)\b', header))
    clauses = [
        header[m.end() : markers[i + 1].start() if i + 1 < len(markers) else len(header)].strip()
        for i, m in enumerate(markers)
        if m[1] == 'ensures'
    ]
    if not clauses:
        raise Rejected('target has no postcondition')
    expression = ' && '.join('(' + s + ')' for s in clauses)
    bindings = f'var v000: string := {string(inputs["left"])}; var v003: string := {string(inputs["right"])}; var v004 := f002(v000,v003);'
    equality = 'v004 == ' + ('true' if output else 'false')
    obligation = (
        declarations
        + '\nmethod IB_CheckWitness() {\n  '
        + bindings
        + '\n  assert '
        + equality
        + ';\n  assert !('
        + expression
        + ');\n}\n'
    ).encode()
    dynamic = {'baseline.dfy': base, 'harness.dfy': obligation, 'bridge_harness.dfy': b''}
    return {
        'status': 'prepared',
        'source': source,
        'capsule': dynamic,
        'witness_valid': False,
        'target_capsule': target_id,
        'witness_sha256': sha(json.dumps(witness, sort_keys=True).encode()),
        'target_harness_sha256': sha(capsule['harness.dfy']),
    }


def evaluate(witness, root, family_id, world_id, image, deployment_receipt):
    """Production path; operator owns root/world/image/receipt, solver supplies data."""
    prepared = prepare(root, family_id, world_id, witness)
    if prepared['status'] != 'prepared':
        return prepared
    identity = {
        'target_capsule': prepared['target_capsule'],
        'witness_sha256': prepared['witness_sha256'],
        'target_harness_sha256': prepared['target_harness_sha256'],
        'witness_valid': False,
    }
    fp = checker_fingerprint(Path(root))
    if (
        not isinstance(deployment_receipt, dict)
        or deployment_receipt.get('all_checks_passed') is not True
        or deployment_receipt.get('live_container_test') is not True
        or deployment_receipt.get('image') != image
        or deployment_receipt.get('checker_fingerprint') != fp
        or deployment_receipt.get('negative_certificate_smoke_passed') is not True
    ):
        return {**identity, 'status': 'deployment_not_validated'}
    r = run_isolated(prepared['source'], prepared['capsule'], image)
    return {
        **identity,
        'status': r['status'],
        'witness_valid': r.get('benchmark_accepted') is True,
        'operator_receipt': r,
    }
