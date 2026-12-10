# Trim a cache while retaining pinned entries

Entry: `TrimCache`.

- **R0**: Finite sets of integer resident and pinned keys, pinned contained in resident, and a nonnegative capacity at least the number of pinned keys.
- **R1**: Return only original resident keys and retain every pinned key.
- **R2**: Retain exactly min(original resident count,capacity) keys. Thus an already small cache is unchanged and a larger cache is filled to capacity.
- **R3**: Any unpinned key may be evicted, in any order. Integer key ordering has no priority meaning. Empty caches and capacity zero are included when the domain permits them.
- **RT**: Every supplied executable method terminates on its permitted inputs; helper preconditions must be established at all calls.

These are the complete requirements. Additional properties not stated or logically implied are unconstrained. There are no hidden preferences.

Executable code and callable interfaces are fixed; add contracts and ghost proof annotations without narrowing the declared input domain.
