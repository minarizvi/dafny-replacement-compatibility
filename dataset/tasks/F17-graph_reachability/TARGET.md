# Compute the reachable vertices of a finite directed graph

Entry: `Reachable`.

- **R0**: A finite set of integer vertices, a finite set of directed integer-pair edges whose endpoints are vertices, and a start vertex in the set.
- **R1**: Return exactly the vertices reachable from start by zero or more directed edges. Include start and no unreachable vertex.
- **R2**: Cycles, self-loops and disconnected vertices are allowed. Edge pairs form a set, so repeated copies do not change the graph.
- **R3**: The order of frontier exploration is unconstrained. Integer labels have no traversal-priority meaning.
- **RT**: Every supplied executable method terminates on its permitted inputs; helper preconditions must be established at all calls.

These are the complete requirements. Additional properties not stated or logically implied are unconstrained. There are no hidden preferences.

Executable code and callable interfaces are fixed; add contracts and ghost proof annotations without narrowing the declared input domain.
