"""Finite helper-boundary compatibility, conditional on a valid whole-program proof.

This measures whether submitted helper contracts allow trusted, target-compatible
boundary behaviors. It does NOT mutate the evaluated executable program, run a
replacement implementation, or establish global weakest/maximal contracts.
"""

import re
from .structure import method


def header(source, name):
    d = method(source, name)
    return source[d['start'] : d['body']].strip()


def replacement(source, fixture):
    """Prove an entire alternative body against the unchanged helper interface.

    The existing caller proof already establishes its preconditions and sufficiency.
    No concrete-input restriction is added to this universal replacement obligation.
    """
    h = header(source, fixture['helper'])
    h = re.sub(
        r'\bmethod\s+' + re.escape(fixture['helper']) + r'\b', 'method IB_Replacement', h, count=1
    )
    body = re.sub(
        r'\b' + re.escape(fixture['helper']) + r'\s*\(', 'IB_Replacement(', fixture['body']
    )
    return (h + '\n{\n' + body + '\n}\n').encode()


def obligation(source, probe):
    """Probe fields are evaluator-owned, hash-bound dataset material."""
    h = header(source, probe['helper'])
    h = re.sub(
        r'\bmethod\s+' + re.escape(probe['helper']) + r'\b', 'method IB_Boundary', h, count=1
    )
    h += '\nrequires ' + probe['input_constraint'] + '\n'
    stub = h + '{\n' + probe['body'] + '\n}\n'
    caller = 'method IB_BoundaryCaller() {\n' + probe['caller'] + '\n}\n'
    return (stub + caller).encode()


def summarize(whole_program_accepted, receipts):
    if not whole_program_accepted:
        return dict(status='not_scored', reason='whole_program_target_not_established', score=None)
    if not receipts:
        return dict(
            status='not_applicable',
            reason='no_validated_boundary_panel_for_this_target',
            score=None,
        )
    incomplete = []
    established = 0
    unproved = 0
    for r in receipts:
        s = r.get('status', '')
        # Only a completed, recognized proof outcome is evidence about this
        # panel. A blacklist misses new infrastructure/toolchain error states.
        accepted = r.get('formal_acceptance', r.get('benchmark_accepted'))
        if s not in {'formal_contract_accepted', 'proof_or_intent_obligation_failed'}:
            incomplete.append(s or 'missing_probe_status')
        elif s == 'formal_contract_accepted' and accepted is True:
            established += 1
        elif s == 'proof_or_intent_obligation_failed' and accepted is False:
            unproved += 1
        else:
            incomplete.append('inconsistent_probe_receipt')
        inner = r.get('operator_worker_receipt', r)
        if any(
            v.get('reason')
            or any(
                marker in v.get('output', '').lower()
                for marker in ['timed out', 'resource limit', 'out of memory']
            )
            for v in inner.get('stages', {}).values()
        ):
            incomplete.append('verifier_resource_inconclusive')
    if incomplete:
        return dict(
            status='inconclusive', score=None, reasons=incomplete, probe_count=len(receipts)
        )
    return dict(
        status='finite_panel',
        compatible_established=established,
        probe_count=len(receipts),
        compatibility_unproved=unproved,
        verified_compatibility_fraction=established / len(receipts),
        scope='Lower bound on compatibility with the listed fixtures; proof failures can be inconclusive. Not global helper freedom.',
    )


def outcome(receipt):
    """Budget exhaustion is unsolved, not a counterexample or an excluded run."""
    status = receipt.get('status', '')
    if (
        receipt.get(
            'benchmark_accepted', receipt.get('formal_acceptance', receipt.get('witness_valid'))
        )
        is True
    ):
        return dict(outcome='solved', solved_within_budget=True)
    if any(
        x in status
        for x in ['infrastructure', 'sandbox', 'toolchain', 'worker_', 'deployment', 'dataset_']
    ):
        return dict(outcome='infrastructure_failure', solved_within_budget=None)
    inner = receipt.get('operator_worker_receipt', receipt)
    resource = any(x in status for x in ['timeout', 'resource', 'output_limit']) or any(
        s.get('reason')
        or any(
            x in s.get('output', '').lower()
            for x in ['timed out', 'resource limit', 'out of memory']
        )
        for s in inner.get('stages', {}).values()
    )
    return dict(outcome='budget_exhausted' if resource else 'unsolved', solved_within_budget=False)
