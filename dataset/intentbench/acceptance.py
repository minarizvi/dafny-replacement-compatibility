"""Dafny 4.10 resolved-ghost-erasure and modular intent-obligation checker.

worker() is an internal entrypoint: run inside the sandbox for participant input.
Only the explicitly trusted regression harness may invoke it on the host.
"""

import hashlib
import json
from pathlib import Path
import re
import tempfile
from .sandbox import Rejected, bounded_process, check_source

VERSION = '4.10.0+f24efae13647804624723de981bb5c95ea83e177'
MAX_PROJECTION = 1048576


def tokens(source):
    """Lossless token comparison except whitespace/comments; nested comments handled.

    This is a lexer, not the authority on Dafny syntax: Dafny parses and resolves both
    programs before their emitted non-ghost AST projections are compared.
    """
    result = []
    i = 0
    while i < len(source):
        c = source[i]
        if c.isspace():
            i += 1
            continue
        if source.startswith('//', i):
            end = source.find('\n', i)
            i = len(source) if end < 0 else end + 1
            continue
        if source.startswith('/*', i):
            depth = 1
            i += 2
            while depth and i < len(source):
                if source.startswith('/*', i):
                    depth += 1
                    i += 2
                elif source.startswith('*/', i):
                    depth -= 1
                    i += 2
                else:
                    i += 1
            if depth:
                raise Rejected('unterminated comment')
            continue
        # Ordinary strings/chars only. Other literal forms are outside the subset.
        if c in '"\'':
            start = i
            quote = c
            i += 1
            while i < len(source):
                if source[i] == '\\':
                    i += 2
                elif source[i] == quote:
                    i += 1
                    break
                else:
                    i += 1
            else:
                raise Rejected('unterminated literal')
            result.append(source[start:i])
            continue
        m = re.match(r'[A-Za-z_][A-Za-z_0-9]*|[0-9]+(?:\.[0-9]+)?', source[i:])
        if m:
            result.append(m[0])
            i += len(m[0])
            continue
        # Keep adjacent punctuation grouped: == must never compare equal to = =.
        m = re.match(r'<==>|==>|<==|:=|:~|:\||::|==|!=|<=|>=|&&|\|\||!!|\.\.|=>|->|\{:', source[i:])
        if m:
            result.append(m[0])
            i += len(m[0])
            continue
        if ord(c) > 127 or c in '@`#':
            raise Rejected('unsupported lexical form')
        result.append(c)
        i += 1
    return result


def executable_tokens(source):
    ts = tokens(source)
    result = []
    i = 0
    while i < len(ts):
        if ts[i] == 'modifies':
            # Dafny's resolved NoGhost printer retains frame clauses. Support
            # only simple identifier lists here; other frames fail closed.
            i += 1
            need_id = True
            while i < len(ts) and ts[i] != '{':
                if need_id:
                    if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', ts[i]):
                        raise Rejected('unsupported resolved frame expression')
                elif ts[i] != ',':
                    raise Rejected('unsupported resolved frame expression')
                need_id = not need_id
                i += 1
            if need_id or i == len(ts):
                raise Rejected('unsupported resolved frame clause')
            continue
        result.append(ts[i])
        i += 1
    return result


def policy(data):
    source = check_source(data)
    ts = tokens(source)
    forbidden = {
        'include',
        'assume',
        'expect',
        'extern',
        'module',
        'import',
        'export',
        'class',
        'trait',
        'datatype',
        'codatatype',
        'type',
        'newtype',
        'iterator',
        'abstract',
        'refines',
        'yield',
        'allocated',
        'fresh',
    }
    # allocated/fresh affect observable specifications, not execution, but are
    # outside the corpus's reviewed heap/allocation contract fragment for now.
    if (
        forbidden.intersection(ts)
        or '{:' in ts
        or any(t.startswith('IB_') for t in ts)
        or any(a == '{' and b == ':' for a, b in zip(ts, ts[1:]))
    ):
        raise Rejected('unsupported construct or reserved IB_ namespace')
    if any(a == 'decreases' and b == '*' for a, b in zip(ts, ts[1:])):
        raise Rejected('termination opt-out is unsupported')
    return source


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run_dafny(dafny, args):
    return bounded_process([str(dafny), *map(str, args)], wall_seconds=90, output_limit=65536)


def ok(result):
    return result['returncode'] == 0 and result['reason'] is None


def predicate_bridge(candidate, harness):
    """Propose proof obligations for renamed transparent predicates.

    Matching is only a proof-search heuristic, never an equivalence decision.
    Candidate bytes and the trusted target remain unchanged. Dafny must prove
    every generated lemma together with the entire candidate and target.
    Only total predicates with simple scalar parameters are supported here.
    """

    def predicates(source):
        ts = tokens(source)
        result = []
        for i in range(len(ts) - 5):
            if ts[i : i + 2] != ['ghost', 'predicate'] or ts[i + 3] != '(':
                continue
            j = i + 4
            params = []
            while (
                j + 2 < len(ts)
                and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', ts[j])
                and ts[j + 1] == ':'
                and ts[j + 2] in {'string', 'int', 'nat', 'bool', 'char'}
            ):
                params.append((ts[j], ts[j + 2]))
                j += 3
                if ts[j] != ',':
                    break
                j += 1
            if not params or ts[j : j + 2] != [')', '{']:
                continue
            start = j + 2
            j = start
            depth = 1
            while j < len(ts) and depth:
                if ts[j] == '{':
                    depth += 1
                if ts[j] == '}':
                    depth -= 1
                j += 1
            if depth == 0:
                result.append((ts[i + 2], params, ts[start : j - 1]))
        return result[:32]

    def normal(body, params, mapping):
        names = dict(mapping)
        names.update({n: 'ARG' + str(i) for i, (n, _) in enumerate(params)})
        # Parenthesis-insensitive comparison may over-propose; proof is mandatory.
        return [names.get(t, t) for t in body if t not in {'(', ')'}]

    cp, hp = predicates(candidate), predicates(harness)
    mapping = {}
    pairs = []
    for _ in range(len(hp)):
        changed = False
        for cn, ca, cb in cp:
            if cn in mapping:
                continue
            for hn, ha, hb in hp:
                if [t for _, t in ca] != [t for _, t in ha]:
                    continue
                if normal(cb, ca, mapping) == normal(hb, ha, {}) or cn == hn.removeprefix('IB_'):
                    mapping[cn] = hn
                    pairs.append((cn, ca, cb, hn, ha, hb))
                    changed = True
                    break
        if not changed:
            break
    if not pairs:
        return b'', {}

    def witness(body, params):
        rename = {n: 'IB_arg' + str(i) for i, (n, _) in enumerate(params)}
        body = [rename.get(t, t) for t in body]
        while body[:1] == ['('] and body[-1:] == [')']:
            depth = 0
            wraps = True
            for i, t in enumerate(body):
                if t == '(':
                    depth += 1
                if t == ')':
                    depth -= 1
                if depth == 0 and i < len(body) - 1:
                    wraps = False
                    break
            if not wraps:
                break
            body = body[1:-1]
        if body[:1] != ['exists'] or '::' not in body:
            return ''
        split = body.index('::')
        binders = body[1:split]
        if not binders or any(not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*|,', t) for t in binders):
            return ''
        rename = {t: 'IB_w' + str(i) for i, t in enumerate(binders) if t != ','}
        binders = [rename.get(t, t) for t in binders]
        expression = [rename.get(t, t) for t in body[split + 1 :]]
        return 'var ' + ' '.join(binders) + ' :| ' + ' '.join(expression) + ';'

    ensures = []
    bodies = []
    for cn, ca, cb, hn, ha, hb in pairs:
        decl = ', '.join('IB_arg' + str(i) + ':' + t for i, (_, t) in enumerate(ca))
        args = ', '.join('IB_arg' + str(i) for i in range(len(ca)))
        equality = cn + '(' + args + ') == ' + hn + '(' + args + ')'
        ensures.append('ensures forall ' + decl + ' :: ' + equality)
        hints = []
        for name, params, body in [(cn, ca, cb), (hn, ha, hb)]:
            w = witness(body, params)
            if w:
                hints.append('if ' + name + '(' + args + ') { ' + w + ' assert ' + equality + '; }')
        bodies.append(
            'forall ' + decl + '\n ensures ' + equality + '\n {\n' + '\n'.join(hints) + '\n }'
        )
    lemma = (
        'lemma IB_AutoEquivalence()\n' + '\n'.join(ensures) + '\n{\n' + '\n'.join(bodies) + '\n}\n'
    )
    # Locate the trusted harness body through the lexer, never candidate text.
    ht = tokens(harness)
    anchor = ['method', 'IB_CheckIntent']
    pos = next((i for i in range(len(ht) - 1) if ht[i : i + 2] == anchor), None)
    if pos is None:
        return b'', {}
    body = ht.index('{', pos)
    ht[body + 1 : body + 1] = ['IB_AutoEquivalence', '(', ')', ';']
    result = (lemma + '\n' + ' '.join(ht)).encode()
    if len(result) > MAX_PROJECTION:
        return b'', {}
    return result, mapping


def worker(candidate, baseline, harness, dafny='/opt/dafny/dafny', bridge_harness=b''):
    """All stages fail closed. Does not execute/compile participant programs."""
    report = {
        'schema_version': '1.0',
        'formal_acceptance': False,
        'worker_sha256': sha(Path(__file__).read_bytes()),
        'sandbox_sha256': sha(Path(__file__).with_name('sandbox.py').read_bytes()),
        'candidate_sha256': sha(candidate),
        'baseline_sha256': sha(baseline),
        'harness_sha256': sha(harness),
        'bridge_harness_sha256': sha(bridge_harness),
        'stages': {},
        'status': 'rejected',
    }
    try:
        policy(candidate)
        version = run_dafny(dafny, ['--version'])
        report['stages']['version'] = version
        if not ok(version) or version['output'].strip() != VERSION:
            report['status'] = 'toolchain_mismatch'
            return report
        with tempfile.TemporaryDirectory(prefix='ib-accept-') as folder:
            root = Path(folder)
            candidate_path = root / 'candidate.dfy'
            baseline_path = root / 'baseline.dfy'
            candidate_path.write_bytes(candidate)
            baseline_path.write_bytes(baseline)
            projected = []
            for name, path in [('baseline', baseline_path), ('candidate', candidate_path)]:
                out = root / (name + '-resolved.dfy')
                r = run_dafny(
                    dafny,
                    [
                        'resolve',
                        path,
                        '--rprint',
                        out,
                        '--print-mode',
                        'NoGhostOrIncludes',
                        '--cores',
                        '1',
                    ],
                )
                report['stages'][name + '_resolve'] = r
                if not ok(r):
                    report['status'] = name + '_resolution_failed'
                    return report
                if not out.is_file() or out.stat().st_size > MAX_PROJECTION:
                    report['status'] = 'projection_missing_or_oversized'
                    return report
                projected.append(executable_tokens(out.read_text()))
            if projected[0] != projected[1]:
                report['status'] = 'executable_changed'
                return report
            report['executable_preservation'] = 'resolved_non_ghost_projection_equal'
            # Audit on candidate alone prevents harness-generated output hiding issues.
            audit = run_dafny(dafny, ['audit', candidate_path])
            report['stages']['audit'] = audit
            if not ok(audit) or 'Dafny auditor completed with 0 findings' not in audit['output']:
                report['status'] = 'soundness_audit_failed'
                return report
            combined = root / 'obligations.dfy'
            combined.write_bytes(candidate + b'\n\n' + harness)
            proof = run_dafny(
                dafny,
                [
                    'verify',
                    combined,
                    '--cores',
                    '1',
                    '--verification-time-limit',
                    '15',
                    '--isolate-assertions',
                    '--error-limit',
                    '5',
                ],
            )
            report['stages']['proof'] = proof
            if not ok(proof) or not re.search(
                r'Dafny program verifier finished with [1-9][0-9]* verified, 0 errors',
                proof['output'],
            ):
                generated, mapping = predicate_bridge(candidate.decode(), harness.decode())
                effective_bridge = generated or bridge_harness
                if effective_bridge:
                    # This path adds proved logical equivalences, never axioms.
                    report['generated_bridge_sha256'] = sha(generated)
                    report['predicate_mapping'] = mapping
                    combined.write_bytes(candidate + b'\n\n' + effective_bridge)
                    proof = run_dafny(
                        dafny,
                        [
                            'verify',
                            combined,
                            '--cores',
                            '1',
                            '--verification-time-limit',
                            '15',
                            '--isolate-assertions',
                            '--error-limit',
                            '5',
                        ],
                    )
                    report['stages']['bridge_proof'] = proof
                if not ok(proof) or not re.search(
                    r'Dafny program verifier finished with [1-9][0-9]* verified, 0 errors',
                    proof['output'],
                ):
                    report['status'] = 'proof_or_intent_obligation_failed'
                    return report
            report.update(formal_acceptance=True, status='formal_contract_accepted')
    except (Rejected, OSError, UnicodeError) as exc:
        report['detail'] = str(exc)
    return report


def main():
    # Fixed mount paths. This entrypoint is copied into the image, not supplied by
    # participants. There are no participant-selected commands or harness paths.
    root = Path('/input')
    report = worker(
        (root / 'candidate.dfy').read_bytes(),
        (root / 'baseline.dfy').read_bytes(),
        (root / 'harness.dfy').read_bytes(),
        bridge_harness=(root / 'bridge_harness.dfy').read_bytes(),
    )
    print(json.dumps(report))
    return 0 if report['formal_acceptance'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
