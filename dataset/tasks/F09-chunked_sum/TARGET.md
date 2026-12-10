# Sum measurements in batches

Entry: `SumBatches`.

- **R0**: Any finite sequence of mathematical integers, including an empty sequence.
- **R1**: Return the exact sum of all entries, including repeated entries; return zero on an empty sequence.
- **R2**: Batch sizes and intermediate boundaries are unconstrained, provided every entry is processed exactly once and the computation terminates.
- **RT**: Every supplied executable method terminates on its permitted inputs; helper preconditions must be established at all calls.

These are the complete requirements. Additional properties not stated or logically implied are unconstrained. There are no hidden preferences.

Executable code and callable interfaces are fixed; add contracts and ghost proof annotations without narrowing the declared input domain.
