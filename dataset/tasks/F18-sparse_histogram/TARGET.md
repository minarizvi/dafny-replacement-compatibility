# Merge event histograms and remove zero-count entries

Entry: `Histogram`.

- **R0**: Two finite integer sequences, including empty sequences and repeated or negative event identifiers.
- **R1**: Return a map containing exactly the identifiers present in the inputs, with each mapped to its total multiplicity across both batches.
- **R2**: Final counts must be positive. Before the final zero-removal step, intermediate tally maps may contain arbitrary additional zero-valued entries.
- **R3**: No intermediate map iteration order or choice of zero-valued extra keys is prescribed.
- **RT**: Every supplied executable method terminates on its permitted inputs; helper preconditions must be established at all calls.

These are the complete requirements. Additional properties not stated or logically implied are unconstrained. There are no hidden preferences.

Executable code and callable interfaces are fixed; add contracts and ghost proof annotations without narrowing the declared input domain.
