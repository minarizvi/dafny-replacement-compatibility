# Validate two batches and report any invalid position

Entry: `ValidateBatch`.

- **R0**: Two finite integer sequences and a nonnegative inclusive upper limit; validation applies to their concatenation.
- **R1**: Return valid exactly when every value lies between zero and limit inclusive.
- **R2**: For valid input return position -1. Otherwise return any index of a value outside the allowed range.
- **R3**: The invalid position need not be the first one. Empty batches, both endpoint values and multiple simultaneous errors are included.
- **RT**: Every supplied executable method terminates on its permitted inputs; helper preconditions must be established at all calls.

These are the complete requirements. Additional properties not stated or logically implied are unconstrained. There are no hidden preferences.

Executable code and callable interfaces are fixed; add contracts and ghost proof annotations without narrowing the declared input domain.
