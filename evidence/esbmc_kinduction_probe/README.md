# ESBMC k-induction probe

`needs_entry_invariant.c` holds because both registers copy the same input within one scan, so `A2 == B2` after any
full iteration. `esbmc --k-induction --max-k-step 6` returns VERIFICATION UNKNOWN at 8.6.0 (commit 5836d7c484).
`with_entry_invariant.c` adds `__ESBMC_assume(A1 == B1)` at loop entry and returns VERIFICATION SUCCESSFUL at k = 2.
The clean `scale_twin_N` and `scale_sequence_N` ladder variants show the same unknown on the ladder route.
