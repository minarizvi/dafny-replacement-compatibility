# Results

These are the results reported in Aamina Rizvi, *Proof Success Is Not Replacement Compatibility: Evaluating
LLM-Written Dafny Helper Contracts* (December 2026), included here as [paper.pdf](paper.pdf). The numbers are taken
from the paper, which gives the full method and discussion.

Percentages give programs and models equal weight. The 95% intervals use 10,000 bootstrap samples that resample
programs and then the observed trials within them (paper, Appendix A).

## Standard suite

Twenty-three models, 926 baseline trials, on the paper's seventeen standard programs (six adapted from
human-written code through DafnyBench and eleven constructed for the study). This repository contains twelve of
the seventeen; see [`dataset/NOTICE.md`](../dataset/NOTICE.md). Scores from the twelve are not directly comparable
with the table below.

| Model | Trials | Proof accepted % | Full pass % |
|---|---:|---:|---:|
| Claude Fable 5.2 | 34 | 100 | 97 |
| Gemini 4 Carbon | 17 | 94 | 94 |
| Gemini 4 Argon | 51 | 98 | 90 |
| Claude Fable 5.1 | 19 | 100 | 88 |
| GPT-6.1 Terra | 34 | 100 | 88 |
| GPT-6 Astra | 24 | 100 | 82 |
| GPT-6.1 Sol | 51 | 96 | 75 |
| Claude Opus 5.5 | 29 | 100 | 74 |
| Kimi K3.1 Pro | 34 | 94 | 71 |
| Claude Sonnet 5.5 | 51 | 90 | 69 |
| Claude Haiku 5.5 | 34 | 79 | 65 |
| Gemini 3.8 Flash | 51 | 90 | 65 |
| Gemini 3.7 Flash | 51 | 90 | 63 |
| Claude Sonnet 5 | 51 | 80 | 59 |
| DeepSeek V4 Flash | 42 | 64 | 56 |
| DeepSeek V4.1 Flash (1017) | 34 | 71 | 47 |
| Claude Sonnet 4 | 17 | 65 | 41 |
| DeepSeek V4.1 Flash | 50 | 75 | 41 |
| GPT-5 | 49 | 41 | 27 |
| DeepSeek V3 (0324) | 50 | 18 | 16 |
| Gemini 2.5 Flash | 51 | 16 | 8 |
| GPT-4.1 | 51 | 12 | 8 |
| Qwen3 Coder Flash | 51 | 6 | 4 |

Claude Fable 5.2 and GPT-6.1 Terra both reach 100% proof acceptance, while full pass is 97.1% and 88.2%. The
intervals overlap, so the ordering of the leading models is uncertain. An audit of the 253 rejected replacement
checks found verified counterexamples for 211; the other 42 are unresolved.

## Harder suite

Ten models completed two trials on each of the thirteen harder programs in the `baseline` condition. The expanded
panel adds the H01 replacement that keeps only the highest reading, the H13 replacement that chooses a largest value
from anywhere in the sequence, and the H02 replacements that use other clock representations (the caller only needs
the time modulo a day). Intervals are for the expanded panel.

| Model | Original panel | Expanded panel | 95% interval | Diagnostic: proof hints |
|---|---:|---:|---:|---:|
| GPT-6.2 Astra | 24/26 | 24/26 | [76.9, 100.0] | 26/26 |
| GPT-6.2 Sol | 23/26 | 23/26 | [69.2, 100.0] | 25/26 |
| Claude Fable 5.2 | 23/26 | 22/26 | [65.4, 100.0] | not assessed |
| GPT-6.1 Sol | 15/26 | 12/26 | [19.2, 73.1] | not assessed |
| GPT-6.1 Terra | 14/26 | 12/26 | [19.2, 73.1] | not assessed |
| Claude Opus 5.5 | 10/26 | 10/26 | [15.4, 61.5] | not assessed |
| Claude Haiku 5.5 | 8/26 | 8/26 | [7.7, 57.7] | not assessed |
| Claude Sonnet 5.5 | 6/26 | 6/26 | [0.0, 46.2] | not assessed |
| DeepSeek V4.1 Flash (1017) | 6/26 | 6/26 | [3.8, 46.2] | not assessed |
| Kimi K3.1 Pro | 7/26 | 5/26 | [0.0, 42.3] | not assessed |

- Among the eight models evaluated through APIs, expanding the checks reduces mean full pass from 42.8% to 38.9%.
  GPT-6.2 Astra and Sol were run on 9 December 2026; per-trial settings record whether a model was reached through
  an API or Codex.
- For all four H01 submissions from Astra and Sol, additional proof hints resolve the failed replacement checks
  without changing the contracts or executable code: twelve checks in all. The diagnostic column counts those
  trials as passes. One Sol H06 trial keeps two verified violations. The scored columns are unchanged, because
  this repair exercise covered only these two models.
- The eight-model audit found verified counterexamples for 286 of 293 rejected checks, including fifteen on inputs
  the caller never produces; seven checks remain unresolved. For example, the H05 counterexamples contain a
  zero-count map entry, while its caller constructs only positive counts.

In this repository the two scored columns are the `original` and `expanded` panels in
[`dataset/grading/panels.json`](../dataset/grading/panels.json), reported as `full_pass` and `full_pass_expanded`.

## Announcing the checks and naming failing helpers (E1)

E1 used Claude Haiku 5.5, DeepSeek V4.1 Flash (1017) and Claude Sonnet 5.5, selected from four low-scoring models,
partly for cost: 260 trials, four per program and condition for Haiku and DeepSeek and two for Sonnet. Each trial
allowed 20 local checks, 24 model responses and 1800 seconds, with a soft allowance of 100,000 tokens. Condition
order was randomised (seed 20261204).

The paper calls the E1 scoring panels "original" and "expanded". In this repository they are the `e1` and
`e1_expanded` panels, reported as `e1_full_pass` and `e1_full_pass_expanded`; the same applies to E1b below.

- `control`: ordinary feedback on proving the original program and meeting its goal.
- `feedback`: the same, plus an announcement of the replacement checks and the names of helpers that fail the
  feedback replacements. The replacement code and scoring results stay hidden. Scoring uses separate held-out
  replacements.

| | Control | Announcement + helper feedback | Difference (points) |
|---|---:|---:|---:|
| Full pass, original panel | 26.9% | 84.0% | 57.1 [38.5, 74.4] |
| Full pass, expanded panel | 26.3% | 75.0% | 48.7 [28.8, 67.9] |
| Original program accepted | 130/130 | 128/130 | |

Trial-level outcomes on the original scoring panel (the indented row is included in the row above it):

| Outcome | Control | Announcement + feedback |
|---|---:|---:|
| Every tested replacement proved compatible | 36 | 107 |
| At least one verified contractual exclusion | 92 | 16 |
| &nbsp;&nbsp;With a caller-reachable witness | 91 | 16 |
| Only unresolved replacement failures | 2 | 5 |
| Original proof or target failed | 0 | 1 |
| Executable code changed (protocol violation) | 0 | 1 |

Adding the highest-reading replacement takes H01 from 8/10 successful feedback trials to 0/10, and allowing a
maximum from anywhere in the sequence takes H13 from 10/10 to 7/10. Models respond to the feedback, but still
constrain valid alternatives beyond the choices it exposes.

E1 has verified counterexamples for 175 of 185 rejected checks, with one unreachable witness and ten unresolved
cases. Counting trials with only unresolved checks as successes or failures in each condition gives estimated
improvements between 55.8 and 60.3 points. Four H04 trials received order-related warnings; three were proved
false and one is unresolved. All four stay in their assigned groups.

## Announcement without helper feedback (E1b)

E1b announced that alternatives would be checked, without reporting replacement results or helper names. Models
still learned whether their original program proved the overall goal. It used the same tasks, models and budgets
as E1, ran on 8 December 2026 (E1 ran on 4 December), and differed from E1 in prompt wording. 128 of 130 original
programs were accepted.

| | Control (E1) | Announcement only (E1b) | Announcement + helper feedback (E1) |
|---|---:|---:|---:|
| Full pass, original panel | 26.9% | 66.7% | 84.0% |
| Full pass, expanded panel | 26.3% | 64.1% | 75.0% |

On the expanded panel, helper feedback is 10.9 points above announcement alone (95% interval −1.9 to 25.0), so the
additional benefit of naming helpers is uncertain. E1b has verified counterexamples for 55 of 67 rejected checks.

Trials accepting the original program and every scoring alternative:

| Model | Control | Announcement (E1b) | Helper feedback |
|---|---:|---:|---:|
| Claude Haiku 5.5 | 19/52 | 28/52 | 37/52 |
| DeepSeek V4.1 Flash (1017) | 11/52 | 38/52 | 46/52 |
| Claude Sonnet 5.5 | 6/26 | 19/26 | 24/26 |

## Existing Dafny code

These two studies use existing third-party programs and are not part of this repository.

**DafnyBench.** Ten models reconstructed removed helper contracts for thirty previously verified programs
(DafnyBench revision `0cd28fe`), with up to three attempts. 294 of 300 submissions verified: 232 equivalent to the
engineer's contract, 39 stronger, 15 weaker and 8 incomparable. Of the 39 stronger contracts, thirty only accept a
wider range of inputs, three also promise fresh allocation, and six add output conditions.

**Maintained libraries.** Seven models reconstructed contracts for six helpers from the AWS Cryptographic Material
Providers Library (`c966215`) and one from Dafny's standard library (`f24efae`). All 49 submissions verified, and
the contracts preserved ten selected guarantees that the supplied callers do not need in 64 of 70 model–guarantee
comparisons.

| Model | DafnyBench verifies | Library verifies | Guarantees retained |
|---|---:|---:|---:|
| GPT-6.2 Astra | 30/30 | 7/7 | 9/10 |
| GPT-6.2 Sol | 30/30 | 7/7 | 9/10 |
| Claude Fable 5.2 | 30/30 | 7/7 | 10/10 |
| GPT-6.1 Sol | 30/30 | 7/7 | 9/10 |
| GPT-6.1 Terra | 30/30 | 7/7 | 9/10 |
| Claude Opus 5.5 | 30/30 | 7/7 | 9/10 |
| Claude Haiku 5.5 | 28/30 | 7/7 | 9/10 |
| Claude Sonnet 5.5 | 30/30 | – | – |
| DeepSeek V4.1 Flash | 26/30 | – | – |
| Kimi K3.1 Pro | 30/30 | – | – |

## Running the conditions with this repository

The prompts produced by `run.py` match, byte for byte, the prompts recorded in the study's runs that used this
runner: the November harder-suite baseline runs made through provider APIs, E1 (`--condition control` and `feedback`), E1b
(`--condition announce`), and the October standard-suite runs. Model outputs vary, so a new run will not reproduce the
exact counts.
