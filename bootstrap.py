"""Build the pinned Dafny checker image and run its live deployment test."""

import hashlib
import json
import platform
import shutil
import socket
import subprocess
import sys
import urllib.request
import uuid
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE / 'dataset'
STATE = HERE / '.intentbench'
DOCKER = [shutil.which('docker') or 'docker', '--host', 'unix:///var/run/docker.sock']
PLATFORM = '--platform=linux/amd64'


def run(*args, capture=False):
    return subprocess.run(
        args, check=True, text=True, stdout=subprocess.PIPE if capture else None
    ).stdout


def docker(*args, capture=False):
    return run(*DOCKER, *args, capture=capture)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    linux_x86 = platform.system() == 'Linux' and platform.machine() in ('x86_64', 'amd64')
    if not (linux_x86 or platform.system() == 'Darwin'):
        raise SystemExit('Use Linux on x86-64 with Docker Engine, or macOS with Docker Desktop.')
    info = json.loads(docker('info', '--format', '{{json .}}', capture=True))
    if str(info.get('CgroupVersion')) != '2' or info.get('OSType') != 'linux':
        raise SystemExit('Docker must use Linux containers with cgroup v2.')
    sys.path.insert(0, str(ROOT))
    from intentbench.targets import sealed

    if not sealed(ROOT):
        raise SystemExit('Dataset seal failed; restore the supplied dataset.')
    STATE.mkdir(exist_ok=True)
    lock = json.loads((ROOT / 'toolchain.lock.json').read_text())
    archive = STATE / 'dafny.zip'
    if not archive.exists() or digest(archive) != lock['archive_sha256']:
        print('Downloading the pinned Dafny release...', flush=True)
        urllib.request.urlretrieve(lock['archive_url'], archive)
    if digest(archive) != lock['archive_sha256']:
        raise SystemExit('Dafny archive checksum mismatch.')
    build = STATE / 'build'
    build.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for name in z.namelist():
            if not (build / name).resolve().is_relative_to(build.resolve()):
                raise SystemExit('Unsafe archive path.')
        z.extractall(build)
    shutil.copytree(
        ROOT / 'intentbench',
        build / 'intentbench',
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns('__pycache__'),
    )
    base = 'mcr.microsoft.com/dotnet/runtime-deps:8.0-bookworm-slim'
    docker('pull', PLATFORM, base)
    base_digest = json.loads(docker('image', 'inspect', base, capture=True))[0]['RepoDigests'][0]
    template = (ROOT / 'sandbox/Verifier.Dockerfile').read_text()
    body = template[template.index('COPY ') :]
    (build / 'Dockerfile').write_text(
        f'FROM {base_digest}\n'
        'RUN apt-get update && apt-get install -y --no-install-recommends python3 libicu72 libgomp1 '
        '&& rm -rf /var/lib/apt/lists/*\n' + body
    )
    # A loopback-only temporary registry gives the local build a repository digest.
    # The evaluator requires repository@sha256 and uses --pull=never afterwards.
    registry = 'intentbench-build-' + uuid.uuid4().hex
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    tag = f'127.0.0.1:{port}/intentbench/checker:local'
    docker('pull', 'registry:2')
    # Pin the registry by digest, or by image ID where Docker Desktop records no digest.
    registry_info = json.loads(docker('image', 'inspect', 'registry:2', capture=True))[0]
    registry_digest = (registry_info.get('RepoDigests') or [registry_info['Id']])[0]
    try:
        docker(
            'run', '--detach', '--name', registry, '-p', f'127.0.0.1:{port}:5000', registry_digest
        )
        docker('build', PLATFORM, '--tag', tag, str(build))
        docker('push', tag)
        image = json.loads(docker('image', 'inspect', tag, capture=True))[0]['RepoDigests'][0]
        docker('pull', PLATFORM, image)
    finally:
        subprocess.run([*DOCKER, 'rm', '--force', '--volumes', registry], check=False)
    config = dict(
        image=image,
        base_image=base_digest,
        registry_image=registry_digest,
        dafny_archive_sha256=lock['archive_sha256'],
    )
    (STATE / 'config.json').write_text(json.dumps(config, indent=2) + '\n')
    with (STATE / 'deployment.log').open('w') as log:
        result = subprocess.run(
            [
                sys.executable,
                str(ROOT / 'scripts/smoke_sandbox.py'),
                '--image',
                image,
                '--output',
                str(STATE / 'deployment.json'),
            ],
            stdout=log,
            stderr=subprocess.STDOUT,
        )
    if result.returncode:
        raise SystemExit(
            'Live deployment gate FAILED. See .intentbench/deployment.log; do not run models.'
        )
    print('Live deployment gate passed. Run: python run.py doctor')


if __name__ == '__main__':
    main()
