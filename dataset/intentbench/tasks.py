"""Load a task's written specification and check it has not changed."""

import hashlib
import json
from pathlib import Path

from .core import QueryError


def task(root, task_id):
    root = Path(root)
    manifest = json.loads((root / 'manifest.json').read_text())
    row = next((r for r in manifest['tasks'] if r['id'] == task_id), None)
    if row is None:
        raise QueryError('unknown task')
    path = root / 'tasks' / task_id / 'task.json'
    if hashlib.sha256(path.read_bytes()).hexdigest() != row['specification_sha256']:
        raise QueryError('written specification changed')
    return row, json.loads(path.read_text())
