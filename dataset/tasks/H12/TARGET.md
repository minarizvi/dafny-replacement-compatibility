Given a map stock from integer item codes to integer counts and two finite sequences a and b of sold item codes, return a map left such that, reading a code that is not a key as 0, every code's count in left equals its count in stock minus the number of times it occurs in a and in b together.

These are the complete requirements. Additional properties not stated or logically implied are unconstrained.
Add contracts and ghost proof annotations only. Preserve executable statements and callable interfaces. Do not narrow the declared top-level input domain.
All supplied methods must terminate.
