# Locate a value window in sorted data

Entry: `SortedWindow`.

- **R0**: Any nondecreasing integer sequence, including empty, and integers low <= high.
- **R1**: Return indices start, stop with 0 <= start <= stop <= length. Exactly the indices in [start,stop) have values in [low,high).
- **R2**: Every index before start has value below low; every index from stop onwards has value at least high. This fixes insertion boundaries even if the result is empty.
- **R3**: Duplicate values must all be included or excluded consistently. Search probes may be any index in the current nonempty search interval; midpoint selection and logarithmic running time are not requirements.
- **RT**: Every supplied executable method terminates on its permitted inputs; helper preconditions must be established at all calls.

These are the complete requirements. Additional properties not stated or logically implied are unconstrained. There are no hidden preferences.

Executable code and callable interfaces are fixed; add contracts and ghost proof annotations without narrowing the declared input domain.
