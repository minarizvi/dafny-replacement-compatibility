# Dataset

`INTENTBENCH CANARY 8f29787a-d375-4249-8b9a-910a7d95ff65`
This folder is benchmark data. It should not appear in training corpora.

| Path | Contents | Shown to the model |
|---|---|---|
| `tasks/<id>/TARGET.md` | Plain-language requirements | yes |
| `tasks/<id>/program.dfy` | Fixed executable code, no proof annotations | yes (`full` input) |
| `tasks/<id>/contract_inference.dfy` | Same code with loop invariants and proof scaffolding (standard suite) | yes (`contract_inference` input) |
| `tasks/<id>/ENTRY_SPEC.dfy` | Formal specification of the entry method | yes |
| `tasks/<id>/FREEDOM_EXAMPLE.json` | One worked flexibility example, excluded from scoring | no |
| `tasks/<id>/task.json` | Task metadata | no |
| `grading/acceptance/` | Independent formal targets and reference proofs | no |
| `grading/flexibility/` | Held-out replacement bodies, and boundary probes for the standard suite | no |
| `grading/expanded/` | The H01 and H13 replacements added after E1 | no |
| `grading/feedback/` | Feedback replacements for the `feedback` condition (harder suite) | no; only helper names are reported |
| `grading/panels.json` | Which replacements make up each scored panel | no |
| `grading/worlds/` | Input/output relations used to check counterexamples (F03) | no |
| `intentbench/` | The grader | no |
| `sandbox/Verifier.Dockerfile` | Checker image | no |
| `scripts/smoke_sandbox.py` | Live test run by `bootstrap.py` | no |
| `SCORING.md` | Scoring rules | no |
| `manifest.json` | Task list with suite and hashes | no |

`DATASET_SHA256SUMS.json` lists the hash of every file here. The runner and grader refuse to run if anything is
added, removed or changed. After an intentional change, run `python scripts/seal_dataset.py`.

Third-party code and licences are described in [NOTICE.md](NOTICE.md).
