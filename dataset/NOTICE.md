# Third-party material

## F03 (`F03-anagram`)

Adapted from `Dafny/algorithms and leetcode/leetcode/validAnagram.dfy` in
[kyrolloszakaria/Program-Verification-Dataset](https://github.com/kyrolloszakaria/Program-Verification-Dataset)
(commit `0861a4d`), copyright (c) 2023 kyrolloszakaria, MIT licence. Full text:
[`licenses/Program-Verification-Dataset-MIT.txt`](licenses/Program-Verification-Dataset-MIT.txt).

The executable statements are kept. Comments, proof annotations and unused methods were removed, and a new written
target, formal target and replacement panel were added.

The program was obtained through DafnyBench (Loughridge et al., 2025, [arXiv:2406.08467](https://arxiv.org/abs/2406.08467)),
which is distributed under the Apache License 2.0:
[`licenses/DafnyBench-Apache-2.0.txt`](licenses/DafnyBench-Apache-2.0.txt).

## Standard-suite tasks not included

The paper's standard suite has 17 proof tasks. Five are not in this repository:

- `F01-maximum`, `F04-longest_shared`, `F05-ascending` and `F07-mergesort` are adapted from repositories that
  publish no licence.
- `F06-quicksort` is adapted from MIT-licensed code in the same collection as F03, but that code appears to follow
  K. Rustan M. Leino, *Program Proofs* (MIT Press, 2023), and its licence has not been checked.

They will be added if permission is obtained.
