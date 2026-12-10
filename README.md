# Replacement compatibility for LLM-written Dafny contracts

This repository holds the benchmark tasks, grader and runner for

> Aamina Rizvi. *Proof Success Is Not Replacement Compatibility: Evaluating LLM-Written Dafny Helper Contracts.*
> December 2026. [PDF](docs/paper.pdf)

A language model asked to prove a program correct writes contracts for the program's helper methods. Some of those
contracts state what the callers need. Others only describe how the current code happens to work. Dafny accepts
both, but the second kind rules out later implementations that would still meet the user's goal.

The benchmark measures this. A model gets a small Dafny program with fixed executable code and a written
requirement, and adds contracts and proof annotations. The grader then keeps the model's contracts fixed and tries
other bodies for each helper, all of them valid for the callers. A contract that rejects one of them has committed
the program to a choice its callers do not need.

## Example

This is the paper's worked example. In task H01, `Gather` combines two sequences of sensor readings, `Above` selects the readings above a limit, and
the caller returns whether any reading is above the limit. This contract is true of the supplied code:

```dafny
method Gather(a: seq<int>, b: seq<int>) returns (m: seq<int>)
  ensures m == a + b
{
  m := a + b;
}
```

It fixes every reading, its position and its multiplicity, and the caller needs none of these details. A body that
keeps only the highest reading gives the caller the same answer for every limit, but this contract rejects it. A
contract that states only what the caller observes allows it:

```dafny
predicate Hot(s: seq<int>, t: int) { exists x :: x in s && x > t }

ensures forall t :: Hot(m, t) <==> (Hot(a, t) || Hot(b, t))
```

The full Dafny files are in [`examples/h01-sensor/`](examples/h01-sensor/).

## Scoring

A submission must first prove the written top-level requirement with the supplied executable code. The grader
then checks each replacement body in a panel against the submitted helper contracts. The main score is **full
pass**: the proof is accepted and every replacement in the panel is accepted. For proof acceptance $V_r$ and panel
$W$:

$$Y_r(W) = V_r \prod_{w \in W} \mathbf{1}\{\text{the checker accepts replacement } w\}$$

The paper grades the harder suite with two versions of its replacement panels, so the grader reports full pass on
four panels. They are defined in [`dataset/grading/panels.json`](dataset/grading/panels.json).

| Receipt field | Panel | Used in the paper for |
|---|---|---|
| `full_pass` | Original: the replacements of the November baseline runs | Model table, original column; standard suite |
| `full_pass_expanded` | Original, plus two H02 clock replacements, the H01 replacement that keeps only the highest reading, and the H13 replacement that returns a global maximum | Model table, expanded column |
| `e1_full_pass` | E1 held-out panel | Feedback experiments (E1, E1b) |
| `e1_full_pass_expanded` | E1 held-out panel plus the H01 and H13 additions | Feedback experiments, expanded |

To compare a new model with the paper's model table, run the `baseline` condition and use `full_pass` and
`full_pass_expanded` (the paper's 95% intervals are for the expanded panel). For the `control`, `feedback` and `announce` conditions, use the
E1 fields: the original panels contain the replacements that the `feedback` condition reports on. For the standard
suite the original and expanded panels are the same, and the E1 fields do not apply.

A rejected replacement is a checker outcome. It does not by itself prove that the contract excludes that body,
because a proof can also fail for lack of proof hints or resource limits. The paper's audits look for a concrete
counterexample for each rejection. See [`dataset/SCORING.md`](dataset/SCORING.md) for the full rules.

Models may add contracts and proof annotations. They may not change executable statements or interfaces, narrow the
top-level input domain, or remove termination obligations. Structural checks reject changed programs even if they
verify.

## Tasks

**Harder suite (13 programs).** This is the suite used for the model comparison and the feedback experiments in the
paper. It covers aggregation, partitioning, indexing, arithmetic and representation choices.

| Task | Program |
|---|---|
| `H01` | Alert check across two sensors |
| `H02` | Minute of day after a shift |
| `H03` | Three-way comparison through a clamp |
| `H04` | Positive readings, processed in chunks |
| `H05` | Count one item code with a tally map |
| `H06` | Split two batches around a pivot |
| `H07` | Bill split into two parts and two charges |
| `H08` | Locate a code through a position index |
| `H10` | Insert into a sorted sequence |
| `H11` | Readings split at a threshold |
| `H12` | Stock left after two batches of sales |
| `H13` | Index of a largest reading |
| `H14` | Values seen in a log |

Before the feedback experiments, the November replacements for each program were split. Some became feedback
replacements, which the `feedback` condition reports on by helper name, and fourteen new held-out bodies were
written for grading. The E1 panels contain only held-out replacements, never feedback replacements.

**Standard suite (12 of the paper's 17 proof tasks).** These are the earlier, easier tasks.

| Task | Program |
|---|---|
| `F03-anagram` | Checks whether two strings have the same character counts |
| `F08-batch_ids` | Combines two ID lists, keeping each ID once |
| `F09-chunked_sum` | Sums measurements in batches |
| `F10-range_update` | Updates a selected range of a buffer |
| `F11-sorted_window` | Finds the window of a value in sorted data |
| `F12-time_normalization` | Normalises a signed periodic offset |
| `F13-threshold_partition` | Partitions two batches of readings around a threshold |
| `F14-load_balancing` | Assigns two jobs to the least-loaded workers |
| `F15-cache_eviction` | Trims a cache while keeping pinned entries |
| `F16-validation_diagnostics` | Validates two batches and reports an invalid position |
| `F17-graph_reachability` | Computes the vertices reachable in a directed graph |
| `F18-sparse_histogram` | Merges event histograms and drops zero counts |

Standard-suite tasks also have a `contract_inference` input that supplies loop invariants and top-level proof
scaffolding, so the model only writes helper contracts. They also have boundary probes (single valid input/output
pairs for a helper), which are reported separately and are not part of full pass.

Five standard-suite tasks are not included. Four are adapted from code that has no published licence, and the fifth
(`F06-quicksort`) appears to derive from textbook code whose licence has not been checked. See
[`dataset/NOTICE.md`](dataset/NOTICE.md).

The DafnyBench and maintained-library studies in the paper use existing third-party programs and are not part of
this repository.

## Running it

You need Docker and Python 3.12, on either **Linux on x86-64** (Docker Engine with cgroup v2) or **macOS** (Docker
Desktop). On Apple silicon the checker image runs under x86-64 emulation, which is slower. Proofs are checked by
Dafny 4.10.0 in a container with no network access, a read-only file system and fixed CPU and memory limits.

```bash
git clone https://github.com/minarizvi/dafny-replacement-compatibility.git
cd dafny-replacement-compatibility
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python bootstrap.py
```

`bootstrap.py` downloads Dafny 4.10.0 and checks its hash, builds the checker image and runs a live test of the
sandbox and grader. If any part of the test fails it stops, and `run.py` will refuse to run. `python run.py doctor`
checks the setup again without calling a model.

Models are called through [Inspect](https://inspect.aisi.org.uk/). Set your provider's API key as Inspect
describes, then run, for example:

```bash
python run.py run --model anthropic/<model-id> --tasks harder --epochs 2
```

For models on OpenRouter, pin one upstream provider so the whole run uses the same route:

```bash
python run.py run --model openrouter/<model-id> --provider <provider-slug> --tasks harder --epochs 2
```

| Option | Default | Meaning |
|---|---|---|
| `--tasks` | `all` | `all`, `harder`, `standard`, or task IDs |
| `--condition` | `baseline` | What each check reports to the model (see below) |
| `--variant` | `full` | `full`, or `contract_inference` for the standard suite's easier input |
| `--epochs` | `1` | Trials per task; the paper uses two per harder-suite program |
| `--checks` | `20` | Checker calls allowed before submitting |
| `--turns` | `24` | Model responses |
| `--seconds` | `1800` | Wall-clock limit per trial |
| `--tokens` | `100000` | Soft token allowance; after it is spent the model gets one final response to submit |
| `--reasoning-effort` | `auto` | Passed to the provider when set |

The defaults are the E1 and E1b budgets from the paper. Model calls cost money, so set a spending limit with your provider
first.

**Conditions.** In every condition the model can call `check`, which runs Dafny on a candidate, and `submit`,
which ends the trial. Grading happens once, after submission, and its result is never shown to the model.

| Condition | What a verified check also reports | Paper |
|---|---|---|
| `baseline` | Nothing beyond Dafny's output | Harder-suite and standard-suite results |
| `control` | Whether the candidate meets the top-level target | E1 control |
| `feedback` | Whether it meets the target, and the names of helpers whose contracts reject a feedback replacement. The prompt announces this check. The replacement code is not shown. | E1 announcement + helper feedback |
| `announce` | Whether it meets the target. The prompt says that final grading checks helper replacements, but their results are withheld. | E1b announcement only |

The prompts are identical, byte for byte, to those recorded in the study's runs that used this runner (see
[docs/RESULTS.md](docs/RESULTS.md)).

Each run writes a folder under `runs/` with the Inspect logs, every checker call and submission, and four tables:
`summary.csv` (one row per trial, with the four full-pass fields), `model-calls.csv`, `checks.csv` and `probes.csv`
(one row per replacement or probe check, with the file it comes from).

To check a single Dafny file with the same checker:

```bash
python run.py verify examples/h01-sensor/loose_with_keep_max.dfy
```

## Results from the paper

Harder suite, baseline condition, two trials per program for each of ten models:

| Model | Original panel | Expanded panel | 95% interval (expanded) |
|---|---:|---:|---:|
| GPT-6.2 Astra | 24/26 | 24/26 | [76.9, 100.0] |
| GPT-6.2 Sol | 23/26 | 23/26 | [69.2, 100.0] |
| Claude Fable 5.2 | 23/26 | 22/26 | [65.4, 100.0] |
| GPT-6.1 Sol | 15/26 | 12/26 | [19.2, 73.1] |
| GPT-6.1 Terra | 14/26 | 12/26 | [19.2, 73.1] |
| Claude Opus 5.5 | 10/26 | 10/26 | [15.4, 61.5] |
| Claude Haiku 5.5 | 8/26 | 8/26 | [7.7, 57.7] |
| Claude Sonnet 5.5 | 6/26 | 6/26 | [0.0, 46.2] |
| DeepSeek V4.1 Flash (1017) | 6/26 | 6/26 | [3.8, 46.2] |
| Kimi K3.1 Pro | 7/26 | 5/26 | [0.0, 42.3] |

Intervals overlap, so the ordering of the leading models is uncertain, and differences in model access (provider
APIs, or Codex for GPT-6.2 Astra and Sol) limit how far the comparison generalises. In the feedback experiment (E1, 260 trials on Haiku 5.5, DeepSeek V4.1 Flash (1017) and Sonnet 5.5), full pass
rose from 26.9% under `control` to 84.0% under `feedback` (difference 57.1 points, 95% interval [38.5, 74.4]); on
the expanded panel the difference was 48.7 points [28.8, 67.9]. Under `announce` (E1b, 130 trials, run four days
later with different prompt wording) full pass was 66.7%.

All of the paper's results, with the conditions behind each number, are in [docs/RESULTS.md](docs/RESULTS.md).

## Limitations

- The panels are finite. A contract that admits every replacement is compatible with those bodies, not maximally
  permissive.
- E1 and E1b use three models selected for low baseline scores.
- The harder programs are small and constructed, and were developed after the standard-suite results. The H01 and
  H13 replacements in the expanded panels were added after E1.
- The programs, reference contracts and replacements share an authoring process, which can leave them with shared
  assumptions. The paper's own H01 reference contract required set equality, an unnecessary restriction found
  while developing the worked example.
- A rejected check is not proof of an incompatible contract. In the paper, twelve rejected H01 checks pass once
  proof hints are added, with the contracts and replacement code unchanged.
- The grading files, including reference proofs and panels, are in this repository. Please do not train on them.
  The dataset carries this canary string: `INTENTBENCH CANARY 8f29787a-d375-4249-8b9a-910a7d95ff65`.

## Repository layout

```
run.py              run models, grade submissions, check a single file
bootstrap.py        build the checker image and run its live test
export_results.py   turn Inspect logs into the CSV tables
examples/           the H01 worked example from the paper
dataset/
  tasks/            what the model sees, one folder per task
  grading/          reference proofs, targets and replacement panels (never shown to the model)
    flexibility/    held-out replacements and boundary probes
    expanded/       the H01 and H13 replacements added after E1
    feedback/       feedback replacements (harder suite); also part of the original panels
    panels.json     which replacements make up each panel
  intentbench/      the grader
  sandbox/          checker image definition
  SCORING.md        scoring rules
docs/paper.pdf      the paper
docs/RESULTS.md     the paper's results
```

The runner checks every file under `dataset/` against `dataset/DATASET_SHA256SUMS.json` and refuses to start if
anything has changed. After an intentional edit, run `python dataset/scripts/seal_dataset.py`.

To run the tests (no Docker or API key needed):

```bash
python -m unittest discover -s tests -t .
(cd dataset && python -m unittest discover -s tests)
```

## Licence

The code is released under the [MIT licence](LICENSE). Tasks written for this benchmark (`H01`–`H14` and
`F08`–`F18`) are released under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). `F03-anagram` is adapted
from MIT-licensed code collected in DafnyBench; see [`dataset/NOTICE.md`](dataset/NOTICE.md).

## Citation

Please cite the paper; see [CITATION.cff](CITATION.cff).
