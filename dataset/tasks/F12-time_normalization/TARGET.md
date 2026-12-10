# Normalize a signed periodic offset

Entry: `NormalizeOffset`.

- **R0**: Any mathematical integer offset and a positive integer period.
- **R1**: Return cycle and slot with offset = cycle*period + slot and 0 <= slot < period.
- **R2**: Negative offsets, zero, exact period boundaries and period one are included. Intermediate representations need only preserve the represented offset; their slot may be negative or larger than the period.
- **RT**: Every supplied executable method terminates on its permitted inputs; helper preconditions must be established at all calls.

These are the complete requirements. Additional properties not stated or logically implied are unconstrained. There are no hidden preferences.

Executable code and callable interfaces are fixed; add contracts and ghost proof annotations without narrowing the declared input domain.
