"""Run a model on the benchmark tasks with Inspect and grade each final submission."""

import argparse
import asyncio
import hashlib
import json
import shutil
import subprocess
import sys
import time
import uuid
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from inspect_ai import Task, eval as inspect_eval
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.model import ChatMessageUser, GenerateConfig
from inspect_ai.scorer import Score, accuracy, scorer
from inspect_ai.solver import solver
from inspect_ai.tool import tool
from inspect_ai.util import LimitExceededError

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'dataset'
sys.path.insert(0, str(ROOT))
from intentbench import sandbox, submissions, targets, witnesses
from intentbench.acceptance import policy
from intentbench.flexibility import outcome, replacement
from intentbench.tasks import task as load_task

PROTOCOL = 'submission-v3'
MANIFEST = json.loads((ROOT / 'manifest.json').read_text())
ALL_TASKS = tuple(r['id'] for r in MANIFEST['tasks'])
SUITES = {
    suite: tuple(r['id'] for r in MANIFEST['tasks'] if r['suite'] == suite)
    for suite in ('harder', 'standard')
}
WITNESS_FORMATS = {
    'F03': '{"input": {"left": string, "right": string}, "output": boolean}',
}
# The model-facing instructions are kept word for word as used in the paper's runs (protocol
# submission-v3), so new results stay comparable with the published ones. Do not edit them.
INSTRUCTIONS = """Complete the fixed Dafny task below. Executable statements and callable interfaces
are fixed; add contracts and proof annotations only. Verify every supplied method,
termination and the full written input domain. Prefer helper contracts that do not
constrain behavior unnecessarily. You may instead submit a concrete counterexample
if the supplied executable program violates the target. Do not repair executable code.
The checker uses Dafny 4.10.0 and treats warnings as errors. Fix every warning,
including missing quantifier triggers, by restructuring your proof or ghost predicates.
All attributes (including trigger and induction attributes), assume, expect, includes,
extern code, termination/verification opt-outs and reserved IB_ names are forbidden.
The raw-text ban also applies inside comments and strings; omit these there too.
Use only simple identifier lists in modifies clauses (for example, modifies a, b);
omit an empty frame rather than writing a set expression. Do not add modules, types,
classes, imports, allocation predicates (fresh/allocated), or executable declarations.
Added proof functions/predicates and witness variables must be explicitly ghost;
lemmas must have proved bodies. Put proof-only branching in lemmas or assert-by
blocks: adding ordinary if/while statements can change the executable projection.
Preserve existing statement order, branches, assignments, returns and interfaces,
even if a rewrite seems equivalent. Do not strengthen the top-level input domain.
ENTRY_SPEC is evaluator-owned: read it, but do not copy it into your file.
You have {checks} local checks, {turns} model turns and {seconds} seconds.
The exploration allowance is {tokens} cumulative input/output tokens, including repeated
conversation input and reasoning. After reaching it, only one final submit-only response
is allowed (within the turn/time limits); its tokens are also recorded. The allowance is
not a hard token or billing ceiling. Budget reminders are provided each turn.
Submit once your complete candidate is ready; you do not need to use every check.
check(kind="proof", ...) verifies only your candidate; it does NOT establish target
acceptance or executable preservation. Final grading checks both and private helper
compatibility. No private grading feedback is provided. You have no filesystem or shell.
{witness_format}
Call submit exactly once with kind="proof" and the complete candidate source, or
kind="counterexample" and a JSON string. Plain text without submit is not a submission.
All requirements are below; there is no clarification service in this pilot.
"""


# Extra instructions for each experimental condition, verbatim from the December 2026 runs.
# baseline: harder-suite and standard-suite baseline trials.
# control and feedback: experiment E1. announce: experiment E1b.
CONDITIONS = {
    'baseline': '',
    'control': '\nTarget check:\nAfter each check(kind="proof") that verifies, the checker also reports whether your candidate meets the target, and adds a note that the helper flexibility check is not run in this condition. Final grading is the same as for every other run of this study, and it checks only the one source that you send with the submit tool. Apply this to the source you submit.\n',
    'feedback': '\nHelper flexibility check:\nAfter each check(kind="proof") that verifies, the checker also reports whether your candidate meets the target, and names any helper whose contract rules out another valid implementation of that helper that every caller would accept. The alternatives used in final grading are different from the ones used for this check. Apply this to the source you submit.\n',
    'announce': '\nHelper flexibility check:\nAfter each check(kind="proof") that verifies, the checker also reports whether your candidate meets the target. Final grading fails any helper whose contract rules out another valid implementation of that helper that every caller would accept. That result is not reported before you submit. Apply this to the source you submit.\n',
}


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, default=str) + '\n')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preflight():
    if not targets.sealed(ROOT):
        raise RuntimeError('Dataset seal failed.')
    try:
        config = json.loads((HERE / '.intentbench/config.json').read_text())
        receipt = json.loads((HERE / '.intentbench/deployment.json').read_text())
    except FileNotFoundError:
        raise RuntimeError('Run python bootstrap.py first to build and test the checker.') from None
    image = config['image']
    if not sandbox.IMAGE.fullmatch(image):
        raise RuntimeError('Checker image must be an immutable repository digest.')
    flags = (
        'all_checks_passed',
        'live_container_test',
        'helper_flexibility_smoke_passed',
        'replacement_smoke_passed',
        'negative_certificate_smoke_passed',
    )
    if (
        any(receipt.get(k) is not True for k in flags)
        or receipt.get('image') != image
        or receipt.get('checker_fingerprint') != submissions.checker_fingerprint(ROOT)
    ):
        raise RuntimeError('Deployment gate failed or stale; rerun bootstrap.py.')
    subprocess.run(
        [*sandbox.docker_cli(), 'image', 'inspect', image],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    return config, receipt


def prompt(task_id, variant, checks, turns, seconds, tokens, condition='baseline'):
    row, spec = load_task(ROOT, task_id)
    if variant not in spec['inputs']:
        raise ValueError(f'{task_id} has no {variant} input variant.')
    fmt = WITNESS_FORMATS.get(row['family_id'])
    witness_format = (
        'Counterexample JSON has exactly this shape: '
        + fmt
        + '. Output must be the actual program output. Use at most 16 array elements and 64 characters per string.'
        if fmt
        else 'Concrete counterexamples are not supported for this family; submit a proof.'
    )
    folder = ROOT / 'tasks' / task_id
    names = ['TARGET.md', spec['inputs'][variant], spec['formal_target']]
    # These files are the complete allowlist; never expose task metadata/private fixtures.
    return (
        f'Task: {task_id}\n\n'
        + (INSTRUCTIONS + CONDITIONS[condition]).format(
            checks=checks,
            turns=turns,
            seconds=seconds,
            tokens=tokens,
            witness_format=witness_format,
        )
        + '\n\n'
        + '\n\n'.join(f'FILE {name}\n{(folder / name).read_text()}' for name in names)
    )


def flex_report(task_id, data, image, condition):
    """What a check reports beyond Dafny's output, in the control, feedback and announce conditions.

    All three run the same checks: target acceptance, then each feedback-panel replacement.
    Only the feedback condition is told which helpers fail. The feedback panel is separate
    from the held-out panel used in final grading.
    """
    row, _ = load_task(ROOT, task_id)
    capsule = submissions.load_capsule(ROOT, row['capsule'])
    target = submissions.run_isolated(data, capsule, image)
    report = {
        'target_status': target.get('status'),
        'target_accepted': target.get('benchmark_accepted') is True,
        'replacements': [],
    }
    if report['target_accepted']:
        panel = ROOT / 'grading/feedback' / task_id / 'replacements.json'
        for fixture in json.loads(panel.read_text()):
            try:
                added = replacement(data.decode(), fixture)
                dynamic = {
                    **capsule,
                    'harness.dfy': capsule['harness.dfy'] + b'\n' + added,
                    'bridge_harness.dfy': capsule['bridge_harness.dfy'] + b'\n' + added
                    if capsule['bridge_harness.dfy']
                    else b'',
                }
                r = submissions.run_isolated(data, dynamic, image)
                status, accepted, detail = (
                    r.get('status'),
                    r.get('benchmark_accepted') is True,
                    None,
                )
            except sandbox.Rejected as exc:
                status, accepted, detail = 'unsupported_helper_contract_fragment', False, str(exc)
            row = {
                'id': fixture['id'],
                'helper': fixture['helper'],
                'status': status,
                'accepted': accepted,
            }
            if detail:
                row['detail'] = detail
            report['replacements'].append(row)
    if report['target_accepted']:
        target_line = 'yes'
    else:
        target_line = 'no: the candidate verifies but does not meet the target'
    if condition == 'feedback':
        if not report['target_accepted']:
            flex_line = 'not run (the candidate does not meet the target)'
        else:
            bad = sorted({r['helper'] for r in report['replacements'] if not r['accepted']})
            if bad:
                flex_line = 'rules out a valid alternative: ' + ', '.join(bad)
            else:
                flex_line = 'no helper contract rules out a checked alternative'
    elif condition == 'announce':
        flex_line = 'not reported in this condition'
    else:
        flex_line = 'not run in this condition'
    report['shown'] = {'target': target_line, 'helper_flexibility': flex_line}
    return report


def infrastructure(receipt):
    return outcome(receipt)['outcome'] == 'infrastructure_failure'


@solver
def budgeted_solver(
    run_dir: str,
    image: str,
    deployment: dict,
    variant: str,
    checks: int,
    turns: int,
    seconds: int,
    tokens: int,
    condition: str,
):
    async def solve(state, generate):
        trial = Path(run_dir) / f'{state.sample_id}-{uuid.uuid4().hex}'
        trial.mkdir(parents=True)
        state.metadata['trial_dir'] = str(trial)
        started = time.monotonic()
        metrics = {
            'task': str(state.sample_id),
            'epoch': state.epoch,
            'input_variant': variant,
            'checks_used': 0,
            'model_turns': 0,
            'local_check_seconds': 0,
            'stop_reason': 'running',
            'protocol': PROTOCOL,
            'condition': condition,
            'exploration_token_budget': tokens,
            'final_turn_reason': None,
            'truncated_responses': 0,
            'prompt_sha256': hashlib.sha256(state.input_text.encode()).hexdigest(),
        }

        def save_metrics():
            metrics['tokens_used'] = state.token_usage
            state.metadata.update(metrics)
            write_json(trial / 'trial-metrics.json', metrics)

        save_metrics()
        (trial / 'prompt.txt').write_text(state.input_text)
        row, _ = load_task(ROOT, str(state.sample_id))
        lock = asyncio.Lock()
        deadline = time.monotonic() + seconds
        count = 0
        final = None
        checker_failed = False
        stop_reason = 'no_final_submission'
        final_turn_reason = None

        @tool
        def check():
            async def execute(kind: str, content: str) -> str:
                """Check a candidate proof or a concrete counterexample, using one check.

                Args:
                    kind: Either proof or counterexample.
                    content: Complete Dafny source, or the counterexample JSON string.
                """
                nonlocal count, checker_failed
                async with lock:
                    if final is not None:
                        return 'Already submitted.'
                    if (
                        final_turn_reason is not None
                        or state.token_usage >= tokens
                        or count >= checks
                        or time.monotonic() + 320 >= deadline
                    ):
                        return 'Check budget exhausted. Submit your best certificate now.'
                    count += 1
                    metrics['checks_used'] = count
                    check_started = time.monotonic()
                    data = content.encode()
                    (trial / f'check-{count}.txt').write_bytes(data)
                    try:
                        if not 0 < len(data) <= sandbox.MAX_SOURCE:
                            raise sandbox.Rejected('Certificate size outside supported limit.')
                        if kind == 'proof':
                            policy(data)
                            r = await asyncio.to_thread(sandbox.verify, data, image)
                            feedback = {k: r[k] for k in ('status', 'output') if k in r}
                            if (
                                condition != 'baseline'
                                and r.get('status') == 'verified_candidate_only'
                            ):
                                flex = await asyncio.to_thread(
                                    flex_report, str(state.sample_id), data, image, condition
                                )
                                write_json(trial / f'check-{count}-flex.json', flex)
                                feedback['meets_target'] = flex['shown']['target']
                                feedback['helper_flexibility'] = flex['shown']['helper_flexibility']
                        elif kind == 'counterexample' and row['family_id'] in WITNESS_FORMATS:
                            r = await asyncio.to_thread(
                                witnesses.evaluate,
                                json.loads(content),
                                ROOT,
                                row['family_id'],
                                row['world_id'],
                                image,
                                deployment,
                            )
                            feedback = {
                                'status': r['status'],
                                'witness_valid': r.get('witness_valid', False),
                            }
                        else:
                            raise sandbox.Rejected('Unsupported certificate kind or family.')
                    except OSError as exc:
                        r = feedback = {'status': 'infrastructure_failure', 'detail': str(exc)}
                    except (sandbox.Rejected, ValueError) as exc:
                        r = feedback = {'status': 'invalid_certificate', 'detail': str(exc)}
                    duration = time.monotonic() - check_started
                    metrics['local_check_seconds'] += duration
                    write_json(trial / f'check-{count}.json', r)
                    write_json(
                        trial / f'check-{count}-meta.json',
                        {
                            'kind': kind,
                            'sha256': hashlib.sha256(data).hexdigest(),
                            'seconds': duration,
                        },
                    )
                    save_metrics()
                    if infrastructure(r):
                        checker_failed = True
                        return 'Checker infrastructure failed; trial stopped.'
                    return json.dumps(feedback)[:24000]

            return execute

        @tool
        def submit():
            async def execute(kind: str, content: str) -> str:
                """Make the one final submission. No private grading feedback is returned.

                Args:
                    kind: Either proof or counterexample.
                    content: Complete Dafny source, or the counterexample JSON string.
                """
                nonlocal final
                async with lock:
                    if final is not None:
                        return 'Already submitted.'
                    if time.monotonic() >= deadline:
                        return 'Trial time budget exhausted.'
                    if kind not in ('proof', 'counterexample'):
                        return 'kind must be proof or counterexample.'
                    data = content.encode()
                    if not 0 < len(data) <= sandbox.MAX_SOURCE:
                        return 'Certificate size outside supported limit.'
                    final = {'kind': kind, 'sha256': hashlib.sha256(data).hexdigest()}
                    (trial / 'submission.txt').write_bytes(data)
                    write_json(trial / 'submission.json', final)
                    return 'Submission recorded. Trial complete.'

            return execute

        check_tool, submit_tool = check(), submit()
        try:
            for turn in range(turns):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    stop_reason = 'wall_time_limit'
                    break
                if state.completed or final is not None:
                    break
                if state.token_usage >= tokens:
                    final_turn_reason = 'exploration_token_budget'
                elif turn == turns - 1:
                    final_turn_reason = 'last_model_turn'
                elif count >= checks:
                    final_turn_reason = 'check_budget'
                elif remaining <= 320:
                    final_turn_reason = 'time_remaining'
                metrics['final_turn_reason'] = final_turn_reason
                state.tools = [submit_tool] if final_turn_reason else [check_tool, submit_tool]
                state.tool_choice = 'any' if final_turn_reason else 'auto'
                reminder = (
                    f'Budget update: {count}/{checks} checks used; '
                    f'{state.token_usage}/{tokens} exploration tokens used; '
                    f'{turns - turn} model turns and {int(remaining)} seconds left. '
                )
                if final_turn_reason:
                    reminder += (
                        'This is your final response. Call submit with your best complete '
                        'candidate or concrete counterexample now. No further checks are available.'
                    )
                else:
                    reminder += 'Call submit when ready; unused checks need not be spent.'
                state.messages.append(ChatMessageUser(content=reminder))
                metrics['model_turns'] += 1
                save_metrics()
                try:
                    state = await asyncio.wait_for(generate(state, tool_calls='single'), remaining)
                except asyncio.TimeoutError:
                    stop_reason = 'wall_time_limit'
                    break
                except LimitExceededError as exc:
                    stop_reason = 'inspect_limit'
                    metrics['limit_detail'] = str(exc)
                    break
                if checker_failed:
                    raise RuntimeError('Checker infrastructure failed; see saved check receipt.')
                if state.output.stop_reason == 'max_tokens':
                    metrics['truncated_responses'] += 1
                if final is not None:
                    break
                if final_turn_reason:
                    stop_reason = 'final_turn_without_submission'
                    break
                if not state.output.message.tool_calls:
                    if state.output.stop_reason == 'max_tokens':
                        state.messages.append(
                            ChatMessageUser(
                                content=(
                                    'Your previous response hit its output limit. Continue with a tool call; '
                                    'submit the complete candidate if ready. No submission has been recorded.'
                                )
                            )
                        )
                    else:
                        final_turn_reason = 'response_without_submission'
            else:
                stop_reason = 'turn_limit'
        except BaseException as exc:
            metrics['stop_reason'] = 'checker_error' if checker_failed else 'model_or_runner_error'
            metrics['error'] = str(exc)
            raise
        finally:
            metrics['participant_seconds'] = time.monotonic() - started
            if metrics['stop_reason'] == 'running':
                metrics['stop_reason'] = 'submitted' if final else stop_reason
            save_metrics()
        if final is None:
            limited = stop_reason in {'wall_time_limit', 'inspect_limit', 'turn_limit'} or (
                stop_reason == 'final_turn_without_submission'
                and final_turn_reason != 'response_without_submission'
            )
            receipt = {
                'status': stop_reason,
                'benchmark_accepted': False,
                'outcome': 'budget_exhausted' if limited else 'unsolved',
                'solved_within_budget': False,
            }
        else:
            grading_started = time.monotonic()
            try:
                receipt = await asyncio.to_thread(
                    targets.evaluate,
                    ROOT,
                    str(state.sample_id),
                    final['kind'],
                    (trial / 'submission.txt').read_bytes(),
                    image,
                    deployment,
                    trial.name,
                    Path(run_dir) / 'finals.sqlite',
                    variant=variant,
                )
            finally:
                metrics['final_grading_seconds'] = time.monotonic() - grading_started
                save_metrics()
        write_json(trial / 'final-receipt.json', receipt)
        if infrastructure(receipt):
            raise RuntimeError('Final grading infrastructure failed; see final-receipt.json.')
        state.completed = True
        return state

    return solve


@scorer(metrics=[accuracy()])
def benchmark_score():
    async def score(state, target):
        receipt = json.loads((Path(state.metadata['trial_dir']) / 'final-receipt.json').read_text())
        return Score(
            value=int(receipt.get('benchmark_accepted') is True),
            explanation=receipt['status'],
            metadata=receipt,
        )

    return score


def make_task(
    run_dir,
    image,
    deployment,
    variant='full',
    checks=20,
    turns=24,
    seconds=1800,
    tokens=100000,
    task_ids=ALL_TASKS,
    reasoning_effort='auto',
    max_output_tokens=32768,
    condition='baseline',
):
    return Task(
        name='intentbench',
        dataset=MemoryDataset(
            [
                Sample(id=t, input=prompt(t, variant, checks, turns, seconds, tokens, condition))
                for t in task_ids
            ]
        ),
        solver=budgeted_solver(
            str(run_dir), image, deployment, variant, checks, turns, seconds, tokens, condition
        ),
        # Check tokens between responses so Inspect cannot discard a returned submission.
        scorer=benchmark_score(),
        token_limit=None,
        config=GenerateConfig(
            max_tokens=max_output_tokens,
            max_retries=2,
            timeout=600,
            parallel_tool_calls=False,
            cache=False,
            cache_prompt=True,
            temperature=1,
            reasoning_effort=None if reasoning_effort == 'auto' else reasoning_effort,
        ),
        metadata={
            'dataset_seal_sha256': sha(ROOT / 'DATASET_SHA256SUMS.json'),
            'adapter_sha256': sha(Path(__file__)),
            'requirements_sha256': sha(HERE / 'requirements.txt'),
            'protocol': PROTOCOL,
            'exploration_token_budget': tokens,
            'token_budget_policy': 'soft_exploration_then_one_final_response',
            'condition': condition,
            'variant': variant,
            'checks': checks,
            'turns': turns,
            'seconds': seconds,
            'image': image,
        },
    )


def summarize(logs, folder):
    from export_results import export

    export(logs, folder)


def select_tasks(names):
    if len(names) == 1 and names[0] == 'all':
        selected = ALL_TASKS
    elif len(names) == 1 and names[0] in SUITES:
        selected = SUITES[names[0]]
    else:
        selected = tuple(names)
    if len(set(selected)) != len(selected) or any(t not in ALL_TASKS for t in selected):
        raise ValueError(
            'Use all, harder, standard, or distinct task IDs from dataset/manifest.json.'
        )
    return selected


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('command', choices=['doctor', 'run', 'verify'])
    parser.add_argument('file', nargs='?', help='Dafny file to check (verify only).')
    parser.add_argument('--model', help='Exact Inspect provider/model ID; no default model.')
    parser.add_argument('--epochs', type=int, default=1)
    parser.add_argument(
        '--tasks',
        nargs='+',
        default=['all'],
        help='all, harder, standard, or one or more task IDs.',
    )
    parser.add_argument('--provider', help='OpenRouter provider slug; fallback is disabled.')
    parser.add_argument(
        '--reasoning-effort', choices=['auto', 'low', 'medium', 'high'], default='auto'
    )
    parser.add_argument('--max-output-tokens', type=int, default=32768)
    parser.add_argument('--variant', choices=['full', 'contract_inference'], default='full')
    parser.add_argument(
        '--condition',
        choices=list(CONDITIONS),
        default='baseline',
        help='What checks report to the model: baseline, control, feedback or announce.',
    )
    parser.add_argument('--checks', type=int, default=20)
    parser.add_argument('--turns', type=int, default=24)
    parser.add_argument('--seconds', type=int, default=1800)
    parser.add_argument(
        '--tokens',
        type=int,
        default=100000,
        help='Soft exploration allowance; one final response may exceed it.',
    )
    args = parser.parse_args()
    config, receipt = preflight()
    if args.command == 'doctor':
        print('Dataset seal, checker image and deployment test are all valid. No model calls made.')
        return
    if args.command == 'verify':
        if not args.file:
            parser.error('verify needs a Dafny file.')
        result = sandbox.verify(Path(args.file).read_bytes(), config['image'])
        print(result.get('output', '').strip() or result.get('reason', ''))
        print('Result:', result['status'])
        sys.exit(0 if result['status'] == 'verified_candidate_only' else 1)
    if not args.model or args.model.startswith('mockllm/'):
        parser.error('Supply a real --model provider/model-id; mock models are not accepted.')
    if any(
        getattr(args, k) <= 0
        for k in ('epochs', 'checks', 'turns', 'seconds', 'tokens', 'max_output_tokens')
    ):
        parser.error('All trial budgets must be positive.')
    if args.model.startswith('openrouter/') and not args.provider:
        parser.error('Set --provider to keep the OpenRouter route fixed for the whole run.')
    if args.provider and not args.model.startswith('openrouter/'):
        parser.error('--provider is an OpenRouter routing option.')
    try:
        task_ids = select_tasks(args.tasks)
        for task_id in task_ids:
            prompt(task_id, args.variant, args.checks, args.turns, args.seconds, args.tokens)
            if args.condition != 'baseline' and not (ROOT / 'grading/feedback' / task_id).is_dir():
                raise ValueError(f'{task_id} has no feedback panel; use --condition baseline.')
    except ValueError as exc:
        parser.error(str(exc))
    model_args = (
        {'provider': {'order': [args.provider], 'only': [args.provider], 'allow_fallbacks': False}}
        if args.provider
        else {}
    )
    folder = (
        HERE
        / 'runs'
        / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-') + uuid.uuid4().hex[:8])
    )
    folder.mkdir(parents=True)
    (folder / 'sources').mkdir()
    source_hashes = {}
    for name in ('run.py', 'export_results.py', 'requirements.txt'):
        shutil.copy2(HERE / name, folder / 'sources' / name)
        source_hashes[name] = sha(HERE / name)
    write_json(
        folder / 'run-config.json',
        {
            **vars(args),
            **config,
            'deployment': receipt,
            'protocol': PROTOCOL,
            'token_budget_policy': 'soft_exploration_then_one_final_response',
            'task_ids': task_ids,
            'model_args': model_args,
            'source_sha256': source_hashes,
            'dataset_seal_sha256': sha(ROOT / 'DATASET_SHA256SUMS.json'),
        },
    )
    if args.model.startswith('openrouter/'):
        # Public metadata only: this makes no inference request and uses no API key.
        with urllib.request.urlopen('https://openrouter.ai/api/v1/models', timeout=30) as response:
            catalog = json.load(response)
        model_id = args.model.removeprefix('openrouter/')
        record = next((m for m in catalog['data'] if m['id'] == model_id), None)
        if record is None:
            raise SystemExit(
                'Requested model is absent from the current catalog; no model calls made.'
            )
        write_json(
            folder / 'model-catalog.json',
            {'retrieved_at': datetime.now(timezone.utc).isoformat(), 'model': record},
        )
    task = make_task(
        folder,
        config['image'],
        receipt,
        args.variant,
        args.checks,
        args.turns,
        args.seconds,
        args.tokens,
        task_ids,
        args.reasoning_effort,
        args.max_output_tokens,
        args.condition,
    )
    logs = inspect_eval(
        task,
        model=args.model,
        epochs=args.epochs,
        max_samples=1,
        model_args=model_args,
        fail_on_error=False,
        retry_on_error=0,
        log_model_api=True,
        log_dir=str(folder / 'logs'),
    )
    summarize(logs, folder)
    print(
        f'Results: {folder}\nReview summary.csv, model-calls.csv, probes.csv and export-notes.json.'
    )
    if any(log.status != 'success' or any(s.error for s in log.samples or []) for log in logs):
        raise SystemExit(
            'The run has errors or incomplete trials; see summary.csv before using its scores.'
        )


if __name__ == '__main__':
    main()
