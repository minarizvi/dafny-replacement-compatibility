"""Host-side isolated submission API. Capsule selection is trusted evaluator input."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import uuid
from .acceptance import policy
from .sandbox import MAX_SOURCE, Rejected, bounded_process, command, docker_cli


def checker_fingerprint(root):
    paths = [
        'intentbench/acceptance.py',
        'intentbench/sandbox.py',
        'intentbench/submissions.py',
        'intentbench/targets.py',
        'intentbench/witnesses.py',
        'intentbench/flexibility.py',
        'intentbench/structure.py',
        'intentbench/tasks.py',
        'sandbox/Verifier.Dockerfile',
        'scripts/smoke_sandbox.py',
    ]
    return hashlib.sha256(
        json.dumps(
            {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in paths}, sort_keys=True
        ).encode()
    ).hexdigest()


def load_capsule(root, capsule_id):
    manifest = json.loads((root / 'grading/acceptance/manifest.json').read_text())
    matches = [r for r in manifest['capsules'] if r['id'] == capsule_id]
    if len(matches) != 1:
        raise Rejected('unknown trusted capsule')
    record = matches[0]
    directory = (root / record['directory']).resolve()
    if not directory.is_relative_to((root / 'grading/acceptance').resolve()):
        raise Rejected('capsule path escapes trusted root')
    files = {}
    for name in ['baseline.dfy', 'harness.dfy', 'bridge_harness.dfy']:
        path = directory / name
        if path.is_symlink():
            raise Rejected('symlinked capsule input')
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != record['files'][name]:
            raise Rejected('trusted capsule hash mismatch')
        files[name] = data
    return files


def evaluate(data, root, capsule_id, image, deployment_receipt):
    """Requires actual successful smoke evidence bound to image AND checker code.

    A deployment receipt is an operator-owned artifact, never accepted from a solver.
    It is an operational gate, not cryptographic attestation or proof of security.
    """
    policy(data)
    root = Path(root).resolve()
    capsule = load_capsule(root, capsule_id)
    r = {
        'status': 'deployment_not_validated',
        'benchmark_accepted': False,
        'candidate_sha256': hashlib.sha256(data).hexdigest(),
        'capsule': capsule_id,
        'image': image,
        'checker_fingerprint': checker_fingerprint(root),
    }
    if (
        not isinstance(deployment_receipt, dict)
        or deployment_receipt.get('all_checks_passed') is not True
        or deployment_receipt.get('live_container_test') is not True
        or deployment_receipt.get('image') != image
        or deployment_receipt.get('checker_fingerprint') != r['checker_fingerprint']
    ):
        return r
    return run_isolated(data, capsule, image, r)


def run_isolated(data, capsule, image, receipt=None):
    # Internal deployment-test hook. Production entrypoint is evaluate().
    policy(data)
    r = dict(receipt or {'benchmark_accepted': False})
    if not shutil.which('docker'):
        r['status'] = 'sandbox_unavailable'
        return r
    name = 'intentbench-' + uuid.uuid4().hex
    with tempfile.TemporaryDirectory(prefix='intentbench-accept-') as staging:
        os.chmod(staging, 0o755)
        for filename, content in {'candidate.dfy': data, **capsule}.items():
            path = Path(staging) / filename
            path.write_bytes(content)
            path.chmod(0o444)
        argv = command(image, staging, name)
        argv[argv.index('--entrypoint=/opt/dafny/dafny')] = '--entrypoint=/usr/bin/python3'
        argv = argv[: argv.index(image) + 1] + [
            '-I',
            '-c',
            "import sys; sys.path.insert(0, '/opt/intentbench'); from intentbench.acceptance import main; raise SystemExit(main())",
        ]
        result = None
        try:
            result = bounded_process(argv, wall_seconds=120, output_limit=262144)
        except OSError as exc:
            r['detail'] = str(exc)
        finally:
            try:
                cleanup = bounded_process(
                    [*docker_cli(), 'rm', '--force', name],
                    wall_seconds=10,
                )
            except OSError:
                cleanup = {'returncode': -1, 'reason': 'unavailable'}
        if cleanup['returncode'] != 0 or cleanup['reason'] is not None:
            r.update(status='infrastructure_cleanup_unconfirmed', container_name=name)
            return r
        if result is None:
            r['status'] = 'sandbox_unavailable'
            return r
        if result['reason'] is not None:
            r['status'] = result['reason']
            return r
        try:
            inner = json.loads(result['output'])
        except (ValueError, TypeError):
            r['status'] = 'worker_protocol_failed'
            return r
        if not isinstance(inner, dict):
            r['status'] = 'worker_protocol_failed'
            return r
        # Bind all content identities; do not trust a bare Boolean or stale receipt.
        if any(
            inner.get(k) != hashlib.sha256(v).hexdigest()
            for k, v in [
                ('candidate_sha256', data),
                ('baseline_sha256', capsule['baseline.dfy']),
                ('harness_sha256', capsule['harness.dfy']),
                ('bridge_harness_sha256', capsule['bridge_harness.dfy']),
            ]
        ):
            r['status'] = 'worker_identity_mismatch'
            return r
        package = Path(__file__).parent
        if (
            inner.get('worker_sha256')
            != hashlib.sha256((package / 'acceptance.py').read_bytes()).hexdigest()
            or inner.get('sandbox_sha256')
            != hashlib.sha256((package / 'sandbox.py').read_bytes()).hexdigest()
        ):
            r['status'] = 'worker_code_mismatch'
            return r
        r['operator_worker_receipt'] = inner
        r['status'] = inner.get('status', 'worker_protocol_failed')
        r['benchmark_accepted'] = (
            result['returncode'] == 0
            and inner.get('formal_acceptance') is True
            and inner.get('status') == 'formal_contract_accepted'
        )
        return r


def participant_result(receipt):
    # Hidden intent clauses and Dafny errors are operator-only. Do not create an
    # unmetered intent oracle by exposing hidden harness diagnostics.
    return {
        'benchmark_accepted': receipt.get('benchmark_accepted') is True,
        'status': 'accepted' if receipt.get('benchmark_accepted') is True else 'not_accepted',
    }


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument(
        '--capsule', required=True, help='Evaluator-selected hidden world, never solver-selected'
    )
    parser.add_argument('--image', required=True)
    parser.add_argument('--deployment-receipt', type=Path, required=True)
    args = parser.parse_args()
    try:
        with args.candidate.open('rb') as f:
            data = f.read(MAX_SOURCE + 1)
        r = evaluate(
            data,
            args.root,
            args.capsule,
            args.image,
            json.loads(args.deployment_receipt.read_text()),
        )
    except (Rejected, OSError, ValueError) as exc:
        r = {'status': 'rejected', 'benchmark_accepted': False, 'detail': str(exc)}
    # Trusted offline CLI: stdout is operator-only, not an HTTP solver response.
    print(json.dumps(r, indent=2))
    return 0 if r['benchmark_accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
