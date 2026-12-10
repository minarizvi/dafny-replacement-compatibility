"""Live test of the checker image: isolation, acceptance, counterexamples and flexibility panels."""

import argparse
import json
from pathlib import Path
import sys
import tempfile
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from intentbench.sandbox import verify, command, bounded_process, docker_cli
from intentbench.submissions import checker_fingerprint, load_capsule, run_isolated
from intentbench.witnesses import prepare
from intentbench.flexibility import obligation, replacement


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--image', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    report = {
        'live_container_test': True,
        'all_checks_passed': False,
        'image': args.image,
        'checker_fingerprint': checker_fingerprint(root),
    }
    report['valid_proof'] = verify(
        b'method f(x: int) returns (y: int) ensures y == x+1 { y := x+1; }', args.image
    )
    if report['valid_proof']['status'] == 'verified_candidate_only':
        report['invalid_proof'] = verify(
            b'method f(x: int) returns (y: int) ensures y == x+2 { y := x+1; }', args.image
        )
        # Probe with trusted shell code; participant submissions cannot select it.
        with tempfile.TemporaryDirectory(prefix='intentbench-probe-') as stage:
            Path(stage).chmod(0o755)
            name = 'intentbench-' + uuid.uuid4().hex
            argv = command(args.image, stage, name)
            argv[argv.index('--entrypoint=/opt/dafny/dafny')] = '--entrypoint=/bin/sh'
            argv = argv[: argv.index(args.image) + 1] + [
                '-c',
                'test "$(id -u)" = 65534 && '
                'test ! -e /var/run/docker.sock && '
                'test ! -e /workspace && '
                '! touch /input/write_probe && '
                '! touch /root_write_probe && '
                'touch /tmp/write_probe && '
                # No network interface may be up except loopback. (Docker Desktop's kernel
                # also lists tunnel devices that stay down under --network=none, and a plain file.)
                '(for i in /sys/class/net/*; do [ "${i##*/}" = lo ] || '
                '[ ! -d "$i" ] || [ "$(cat "$i/operstate")" = down ] || exit 1; done) && '
                'grep -q "^NoNewPrivs:[[:space:]]*1$" /proc/self/status && '
                'grep -q "^Seccomp:[[:space:]]*2$" /proc/self/status && '
                'test "$(cat /sys/fs/cgroup/memory.max)" = 1073741824 && '
                'test "$(cat /sys/fs/cgroup/pids.max)" = 128 && '
                'test "$(cat /sys/fs/cgroup/cpu.max)" = "100000 100000"',
            ]
            try:
                report['isolation_probe'] = bounded_process(argv, wall_seconds=20)
            finally:
                report['probe_cleanup'] = bounded_process(
                    [*docker_cli(), 'rm', '--force', name],
                    wall_seconds=10,
                )
        report['all_checks_passed'] = (
            report['invalid_proof']['status'] == 'verification_failed_or_resource_limit'
            and 'postcondition could not be proved' in report['invalid_proof'].get('output', '')
            and report['isolation_probe']['returncode'] == 0
            and report['isolation_probe']['reason'] is None
            and report['probe_cleanup']['returncode'] == 0
            and report['probe_cleanup']['reason'] is None
        )
    if report['all_checks_passed']:
        capsule = load_capsule(root, 'F08-w1-full')
        candidate = (root / 'grading/acceptance/F08-w1-full/reference_candidate.dfy').read_bytes()
        report['acceptance_positive'] = run_isolated(candidate, capsule, args.image)
        entry = b'method CombineUnique(left: seq<int>, right: seq<int>) returns (out: seq<int>)'
        assert candidate.count(entry) == 1
        bad = candidate.replace(entry, entry + b'\nrequires false')
        report['acceptance_vacuous'] = run_isolated(bad, capsule, args.image)
        report['all_checks_passed'] = (
            report['acceptance_positive'].get('benchmark_accepted') is True
            and report['acceptance_vacuous'].get('status') == 'proof_or_intent_obligation_failed'
            and report['acceptance_vacuous'].get('benchmark_accepted') is False
        )
    if report['all_checks_passed']:
        # Grader control: world w3 of family F03 asks for true exactly when the strings are not
        # anagrams. The program returns true for the anagrams "ab" and "ba", a real counterexample.
        witness = {'input': {'left': 'ab', 'right': 'ba'}, 'output': True}
        prepared = prepare(root, 'F03', 'w3', witness)
        report['negative_valid'] = run_isolated(prepared['source'], prepared['capsule'], args.image)
        # Claiming false is an output the target permits, so it can never be a counterexample.
        report['negative_permitted'] = prepare(root, 'F03', 'w3', {**witness, 'output': False})
        report['negative_certificate_smoke_passed'] = (
            report['negative_valid'].get('benchmark_accepted') is True
            and report['negative_permitted'].get('witness_valid') is False
        )
        report['all_checks_passed'] = report['negative_certificate_smoke_passed']
    if report['all_checks_passed']:
        folder = root / 'grading/flexibility/F08-batch_ids'
        probes = json.loads((folder / 'probes.json').read_text())
        capsule = load_capsule(root, 'F08-w1-full')
        # Both proofs are accepted, but the strict one forces Choose to return xs[0],
        # so only the flexible one admits returning 2 for [-3, 2, -3].
        for name in ['flexible', 'strict']:
            source = (folder / (name + '.dfy')).read_bytes()
            dynamic = {
                **capsule,
                'harness.dfy': capsule['harness.dfy'] + obligation(source.decode(), probes[1]),
                'bridge_harness.dfy': b'',
            }
            report['helper_' + name] = run_isolated(source, dynamic, args.image)
        report['helper_flexibility_smoke_passed'] = (
            report['helper_flexible'].get('benchmark_accepted') is True
            and report['helper_strict'].get('benchmark_accepted') is False
            and report['helper_strict'].get('status') == 'proof_or_intent_obligation_failed'
        )
        report['all_checks_passed'] = report['helper_flexibility_smoke_passed']
    if report['all_checks_passed']:
        fixture = json.loads((folder / 'replacements.json').read_text())[0]
        for name in ['flexible', 'strict']:
            source = (folder / (name + '.dfy')).read_bytes()
            dynamic = {
                **capsule,
                'harness.dfy': capsule['harness.dfy'] + replacement(source.decode(), fixture),
                'bridge_harness.dfy': b'',
            }
            report['replacement_' + name] = run_isolated(source, dynamic, args.image)
        report['replacement_smoke_passed'] = (
            report['replacement_flexible'].get('benchmark_accepted') is True
            and report['replacement_strict'].get('status') == 'proof_or_intent_obligation_failed'
        )
        report['all_checks_passed'] = report['replacement_smoke_passed']
    args.output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    return 0 if report['all_checks_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
