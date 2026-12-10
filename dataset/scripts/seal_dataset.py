"""Rewrite DATASET_SHA256SUMS.json after an intentional change to the dataset.

The runner refuses to start when any file under dataset/ differs from this list, so
results always name the exact task and grading files they used.
"""

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEAL = 'DATASET_SHA256SUMS.json'


def main():
    files = sorted(
        p
        for p in ROOT.rglob('*')
        if p.is_file() and '__pycache__' not in p.parts and p.name not in (SEAL, '.DS_Store')
    )
    inventory = {
        str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files
    }
    (ROOT / SEAL).write_text(json.dumps(inventory, indent=2) + '\n')
    print(f'Sealed {len(inventory)} files.')


if __name__ == '__main__':
    main()
