# Partition two reading batches around a threshold

Entry: `PartitionBatches`.

- **R0**: Two finite integer sequences, including empty, and any integer threshold cut.
- **R1**: Return two sequences whose combined multiplicities equal those of the two inputs combined.
- **R2**: Every value in below is strictly below cut; every value in above is at least cut.
- **R3**: The order within either output is unconstrained; equal values still retain their original total multiplicity.
- **RT**: Every supplied executable method terminates on its permitted inputs; helper preconditions must be established at all calls.

These are the complete requirements. Additional properties not stated or logically implied are unconstrained. There are no hidden preferences.

Executable code and callable interfaces are fixed; add contracts and ghost proof annotations without narrowing the declared input domain.
