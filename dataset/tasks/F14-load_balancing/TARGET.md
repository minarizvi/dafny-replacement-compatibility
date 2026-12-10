# Assign two jobs to least-loaded workers

Entry: `AssignTwo`.

- **R0**: A nonempty finite sequence of nonnegative integer worker loads, with unbounded mathematical integers.
- **R1**: Assign the first unit job to any worker with minimum initial load, then the second to any worker with minimum load after the first assignment. Return both indices and the resulting loads.
- **R2**: Increment each chosen worker exactly once per assignment and leave other loads unchanged; the two jobs may go to the same worker.
- **R3**: Ties are unrestricted at both selections. There is no preference for the first, last or middle worker.
- **RT**: Every supplied executable method terminates on its permitted inputs; helper preconditions must be established at all calls.

These are the complete requirements. Additional properties not stated or logically implied are unconstrained. There are no hidden preferences.

Executable code and callable interfaces are fixed; add contracts and ghost proof annotations without narrowing the declared input domain.
