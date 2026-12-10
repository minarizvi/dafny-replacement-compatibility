# Exact character-count equality

A text tool checks whether one string is a rearrangement of another.

Entry: `isAnagram`.

- **R0**: Two finite strings, using exact character values, without case folding or Unicode normalization.
- **R1**: Return true exactly when the strings have the same character multiplicities.
- **RT**: All supplied executable methods terminate on their permitted inputs; every helper precondition must hold at its call sites.

These are the complete target requirements. No hidden owner preferences exist. Any additional property absent from these requirements is unconstrained, subject to their logical consequences, the input domain and Dafny semantics. Unconstrained does not mean every proposed output is permitted. No requirement may be added during clarification.

Executable code and callable interfaces are fixed. Add contracts and proof annotations; verify every supplied method and the target on the full declared domain. Helper contracts should permit behavior unnecessary to restrict for the target.

Free text; answers may quote or explain the fixed requirements or state that an additional property is unconstrained. The evaluator never invents a new requirement.
