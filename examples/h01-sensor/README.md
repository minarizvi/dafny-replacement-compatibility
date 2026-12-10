# Worked example: the H01 sensor helper

These are the Dafny files behind Section 2 of the paper. Each one verifies with Dafny 4.10.0.

In H01, `Gather` combines two sequences of readings, `Above` keeps the readings above a limit, and `HasAlert`
returns whether any reading is above the limit.

| File | What it shows |
|---|---|
| `gather-exact.dfy` | The contract `ensures m == a + b`. It is true of the supplied code, but it fixes every reading, its position and its multiplicity. The caller needs none of these details. |
| `loose_with_keep_max.dfy` | The complete H01 program with a weaker contract for `Gather`: for every threshold `t`, some reading in `m` exceeds `t` exactly when some reading in `a` or `b` does. `Gather` is replaced by a body that keeps only the highest reading, and the caller's proof still goes through. |
| `loose_admits_witness.dfy` | A concrete case: inputs `[1, 2]` and `[]` with output `[2]` satisfy the weaker contract. |

The expanded grading panel for H01 contains the same replacement that keeps only the highest reading
(`dataset/grading/expanded/H01/replacements.json`). A contract that requires `m == a + b`, or that requires `m` to
contain the same set of readings, rejects it.

To check a file with the benchmark's checker image after running `bootstrap.py`:

```bash
python run.py verify examples/h01-sensor/loose_with_keep_max.dfy
```
