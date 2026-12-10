"""Isolated verification diagnostic, deliberately NOT a benchmark acceptance oracle.

Configuration and Docker daemon are trusted administrator inputs. Candidate bytes
are untrusted. Never mount the dataset, gold references, credentials or socket.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import shutil
import signal
import subprocess
import tempfile
import time
import uuid

MAX_SOURCE = 262144
MAX_OUTPUT = 65536
IMAGE = re.compile(r'[a-zA-Z0-9][a-zA-Z0-9./:_-]*@sha256:[0-9a-f]{64}\Z')


class Rejected(ValueError):
    pass


def check_source(data):
    if not isinstance(data, bytes) or not 0 < len(data) <= MAX_SOURCE:
        raise Rejected('source must contain 1..262144 bytes')
    try:
        source = data.decode('utf-8')
    except UnicodeDecodeError as exc:
        raise Rejected('source must be UTF-8') from exc
    if '\x00' in source:
        raise Rejected('NUL bytes are forbidden')
    # Conservative raw-text policy, including comments/strings. This intentionally
    # has false positives; it is NOT a Dafny parser or proof-soundness theorem.
    compact = re.sub(r'\s+', '', source)
    if '{:' in compact or re.search(r'\b(include|assume|expect|extern)\b', source):
        raise Rejected('attributes, includes, assume, expect and extern are unsupported')
    if re.search(r'\bdecreases\s*\*', source):
        raise Rejected('termination opt-out is unsupported')
    return source


def docker_cli():
    """The Docker client, addressed to the local engine only.

    The client is found on the caller's PATH, because processes started here get a minimal
    environment (/usr/bin:/bin) and Docker Desktop installs it in /usr/local/bin.
    """
    return [shutil.which('docker') or 'docker', '--host', 'unix:///var/run/docker.sock']


def command(image, directory, name):
    if not IMAGE.fullmatch(image):
        raise Rejected('administrator must supply an immutable image digest')
    if not re.fullmatch(r'intentbench-[0-9a-f]{32}', name):
        raise Rejected('invalid internal container name')
    directory = str(Path(directory).resolve())
    if ',' in directory or '\n' in directory:
        raise Rejected('unsupported staging path')
    return [
        *docker_cli(),
        'run',
        # The checker image is linux/amd64; on Apple silicon Docker runs it under emulation.
        '--platform=linux/amd64',
        '--name',
        name,
        '--pull=never',
        '--network=none',
        '--read-only',
        '--user=65534:65534',
        '--cap-drop=ALL',
        '--security-opt=no-new-privileges:true',
        '--pids-limit=128',
        '--memory=1g',
        '--memory-swap=1g',
        '--cpus=1',
        '--ulimit',
        'nofile=256:256',
        '--ulimit',
        'core=0:0',
        '--log-driver=none',
        '--ipc=none',
        '--init',
        '--tmpfs',
        '/tmp:rw,noexec,nosuid,nodev,size=134217728,mode=1777',
        '--mount',
        f'type=bind,src={directory},dst=/input,readonly',
        '--workdir=/tmp',
        '--env=HOME=/tmp',
        '--env=TMPDIR=/tmp',
        '--env=DOTNET_CLI_TELEMETRY_OPTOUT=1',
        '--entrypoint=/opt/dafny/dafny',
        image,
        'verify',
        '/input/candidate.dfy',
        '--cores',
        '1',
        '--verification-time-limit',
        '15',
        '--isolate-assertions',
        '--error-limit',
        '5',
    ]


def bounded_process(argv, wall_seconds=90, output_limit=MAX_OUTPUT):
    """Bound output memory and wall time, including a child holding stdout open."""
    env = {'PATH': '/usr/bin:/bin', 'HOME': '/nonexistent', 'LANG': 'C.UTF-8'}
    process = subprocess.Popen(
        argv,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env=env,
        start_new_session=True,
    )
    output = bytearray()
    reason = None
    deadline = time.monotonic() + wall_seconds
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while selector.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    reason = 'wall_timeout'
                    break
                for key, _ in selector.select(min(remaining, 0.1)):
                    chunk = os.read(key.fd, 8192)
                    if not chunk:
                        selector.unregister(key.fileobj)
                        continue
                    available = output_limit - len(output)
                    output.extend(chunk[:available])
                    if len(chunk) > available:
                        reason = 'output_limit'
                        break
                if reason:
                    break
            if reason is None:
                try:
                    process.wait(timeout=max(0.001, deadline - time.monotonic()))
                except subprocess.TimeoutExpired:
                    reason = 'wall_timeout'
    finally:
        # Kill the CLI process group even when its direct child already exited.
        # Docker container removal is a separate, mandatory action in verify().
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()
        process.stdout.close()
    return {
        'returncode': process.returncode,
        'reason': reason,
        'output': bytes(output).decode('utf-8', errors='replace'),
    }


def verify(data, image):
    check_source(data)
    if not IMAGE.fullmatch(image):
        raise Rejected('administrator must supply an immutable image digest')
    receipt = {
        'schema_version': '1.0',
        'candidate_sha256': hashlib.sha256(data).hexdigest(),
        'image': image,
        'benchmark_accepted': False,
        'semantic_adequacy': 'not_checked',
        'executable_preservation': 'not_checked',
        'status': 'sandbox_unavailable',
    }
    if not shutil.which('docker'):
        receipt['detail'] = 'Docker unavailable; no host-verifier fallback'
        return receipt
    name = 'intentbench-' + uuid.uuid4().hex
    with tempfile.TemporaryDirectory(prefix='intentbench-') as staging:
        os.chmod(staging, 0o755)
        path = Path(staging) / 'candidate.dfy'
        path.write_bytes(data)
        path.chmod(0o444)
        result = None
        cleanup = None
        try:
            result = bounded_process(command(image, staging, name))
        except OSError as exc:
            receipt['detail'] = str(exc)
        finally:
            # No --rm race: always remove by our random name after CLI termination.
            try:
                cleanup = bounded_process(
                    [*docker_cli(), 'rm', '--force', name],
                    wall_seconds=10,
                )
            except OSError:
                cleanup = {'returncode': -1, 'reason': 'cleanup_unavailable'}
        receipt['cleanup_confirmed'] = cleanup['returncode'] == 0 and cleanup['reason'] is None
        if result is not None:
            receipt.update(result)
            if result['reason']:
                receipt['status'] = result['reason']
            elif result['returncode'] in (125, 126, 127):
                receipt['status'] = 'sandbox_unavailable'
            elif result['returncode'] != 0:
                receipt['status'] = 'verification_failed_or_resource_limit'
            elif re.search(
                r'Dafny program verifier finished with [1-9][0-9]* verified, 0 errors',
                result['output'],
            ):
                receipt['status'] = 'verified_candidate_only'
            else:
                receipt['status'] = 'unrecognized_verifier_result'
        if not receipt['cleanup_confirmed']:
            receipt['status'] = 'infrastructure_cleanup_unconfirmed'
            receipt['container_name'] = name
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('--image', required=True, help='trusted preloaded image@sha256:digest')
    args = parser.parse_args()
    try:
        # Fixed single-file input; no archive extraction or participant-supplied paths
        # reach the container command. Open once and cap the read.
        with args.candidate.open('rb') as stream:
            data = stream.read(MAX_SOURCE + 1)
        receipt = verify(data, args.image)
    except (Rejected, OSError) as exc:
        receipt = {'status': 'rejected', 'detail': str(exc), 'benchmark_accepted': False}
    print(json.dumps(receipt, indent=2))
    return 0 if receipt['status'] == 'verified_candidate_only' else 1


if __name__ == '__main__':
    raise SystemExit(main())
