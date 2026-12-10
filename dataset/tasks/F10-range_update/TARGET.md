# Update a selected buffer range

Entry: `ApplyRange`.

- **R0**: An integer array, 0 <= lo <= hi <= its length, and any integer delta.
- **R1**: Add delta exactly once to each index in [lo,hi).
- **R2**: Keep every array entry outside that interval unchanged; modify only the supplied array.
- **R3**: An empty interval is allowed. The internal split need not be central and either subinterval may be empty.
- **RT**: Every supplied executable method terminates on its permitted inputs; helper preconditions must be established at all calls.

These are the complete requirements. Additional properties not stated or logically implied are unconstrained. There are no hidden preferences.

Executable code and callable interfaces are fixed; add contracts and ghost proof annotations without narrowing the declared input domain.
