# Scoring

Each trial gets one final submission. The model may call the checker as often as its budget allows. Grading
happens once, after submission, and its result is never returned to the model.

## Full pass

The main score is full pass. A submission passes in full on a panel when:

1. **The proof is accepted.** The submission keeps the executable statements, interfaces and entry precondition
   unchanged, keeps every termination obligation, and verifies the independent formal target in
   `grading/acceptance`. Structural checks reject a changed program even if it verifies.
2. **Every replacement in the panel is accepted.** For each replacement, the grader puts a different body into one
   helper, keeps the submitted contract of that helper and the submitted proof of its caller, and runs the checker.
   Each replacement body is valid for the supplied callers: it preserves their safety, termination, input domain
   and written result.

For proof acceptance $V_r$ and panel $W$:

$$Y_r(W) = V_r \prod_{w \in W} \mathbf{1}\{\text{the checker accepts replacement } w\}$$

Any outcome other than acceptance fails the replacement, including a proof that runs out of resources and a
contract the grader cannot parse. Running out of budget before submitting is not a pass. Provider and checker
failures are recorded as infrastructure errors and are not scored.

The receipt for each trial (`final-receipt.json`) records full pass on each panel in `grading/panels.json`:

| Field | Panel | Tasks |
|---|---|---|
| `full_pass` | `original` | all |
| `full_pass_expanded` | `expanded` | all |
| `e1_full_pass` | `e1` | harder suite |
| `e1_full_pass_expanded` | `e1_expanded` | harder suite |

The receipt also lists each panel's members and the checker result for every replacement, which is checked once
however many panels contain it. Report results per task and condition. The paper gives each model and program
equal weight when it averages over programs.

## What a rejection means

Full pass is a checker outcome. A rejected replacement shows that the checker could not prove it against the
submitted contract, which can also happen when proof hints are missing or the checker hits a resource limit. To
show that the contract really excludes the replacement, find a concrete helper input and output that satisfy the
precondition but violate the postcondition, and verify it in Dafny. A counterexample may also use a helper input
that the caller never constructs; report that separately.

A panel is finite. Passing it shows compatibility with those replacement bodies, not that the contract is as
permissive as possible.

## Panels

Replacement bodies are stored in three folders, and `grading/panels.json` says which of them make up each panel.

- `grading/flexibility/<task>/replacements.json`: held-out replacements.
- `grading/feedback/<task>/replacements.json` (harder suite): replacements that the `feedback` condition checks
  during a trial, reporting only the names of helpers whose contracts reject them.
- `grading/expanded/<task>/replacements.json`: two broader replacements added after the E1 experiment. In H01 the
  helper keeps only the highest reading; in H13 it returns the index of a global maximum.

For the harder suite, the `original` panel is the set used in the November baseline runs: the feedback
replacements plus the held-out replacements used in those runs. The `expanded` panel adds the two H02 clock
replacements (`day_clock_split`, `day_clock_shift`) and the two expanded replacements. These are the panels of the
paper's model table. The `e1` panel is the held-out folder alone, as frozen for E1 and E1b, and `e1_expanded` adds
the two expanded replacements. Because the `original` and `expanded` panels contain the feedback replacements, use
the E1 panels for the `control`, `feedback` and `announce` conditions.

For the standard suite, `original` and `expanded` are both the held-out folder.

## Secondary measures

These are recorded but are not part of full pass.

- **Boundary probes** (`grading/flexibility/<task>/probes.json`, standard suite only): single valid input/output
  pairs at a helper's edge cases, checked against the submitted contract. The example in `FREEDOM_EXAMPLE.json`,
  where present, is not scored, and invalid probes are grader controls.
- **Cost**: wall time, tokens and checker calls.
