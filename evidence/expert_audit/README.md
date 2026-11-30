# Expert audit package

One reviewer outside the author group has reviewed a sample of the expected verdicts (`human_expert_review_sheet.csv`). This package prepares that audit for the cases where
the verdict depends on the execution model: timers, counters, latches, and integer overflow.

## Sample

`build_sample.py` selects 30 of the 117 benchmarks (47 variants) with a fixed seed (20261123):

| Stratum | Benchmarks |
|---|---|
| Timer or counter model | 12 |
| Latch or seal-in | 8 |
| Integer overflow (assumption H1) | 6 |
| Control: validated benchmarks with no such dependence | 4 |

The control stratum lets the reviewer's disagreement rate on the dependent cases be read against a baseline.

## What the reviewer does

For each variant in `review_sheet.csv`, using `review_pack.md`:

1. Read the program and the property.
2. Decide, from the program and the stated assumptions alone, whether the expected verdict is correct. Enter `agree`, `disagree`, or `unsure`.
3. Decide whether the stated assumptions (scan order, retained state, timer or counter model, overflow) are the ones the verdict needs.
   Enter `yes` or `no`.
4. Write a comment for every `disagree`, `unsure`, or `no`.

The reviewer should not run the verifiers first and should not be an author of the suite. The sheet gives each tool's answer in
`sample.csv`; open it only after recording the verdicts.

## Reporting

The outcome is reported as counts per stratum, with every disagreement listed and resolved in the repository history.
Disagreements are not filtered: a label the reviewer rejects is a candidate for correction, and the paper reports the correction.

## Human expert review

Prof. Celso Carvalho, who is not an author, returned `human_expert_review_sheet.csv`, reproduced as received. Counts: 46 agree, 1 unsure (`fbd_seal_in`, whose file the expert did not find), 0 disagree; the stated semantics were accepted for all 47 variants. It is one reviewer, and the verdicts equal those of the second model run below.

## Model review

No human expert had answered by November 26, 2026, so Grok 4.5 (xAI) reviewed the sample in two runs. The first run gave 32 agree, 15 unsure, and
0 disagree; the second, with the location of every source given, gave 46 agree, 1 unsure, and 0 disagree. It is one model and not an
independent human audit. `GROK_REVIEW_NOTES.md` states the counts and the limits.

## Files

- `sample.csv`: the sample with provenance, assumptions, and tool answers.
- `review_sheet.csv`: one row per variant with blank reviewer columns.
- `review_pack.md`: programs and properties for reading.
- `build_sample.py`: rebuilds the three files from the descriptors.
- `human_expert_review_sheet.csv`: the returned sheet of the human expert.
- `grok_run1_*review_sheet.csv`, `grok_run2_review_sheet.csv`, `grok_run2_prompt.md`, `GROK_REVIEW_NOTES.md`: the model review.

## Validation status in `sample.csv`

The `validation_status` column of `sample.csv` records the status when the sample was drawn (release v1.4.0): 12 of the 47 variants in validated benchmarks and 35 in candidates.
Under the status of release v1.5.3 and later, 16 variants are in validated benchmarks and 31 in candidates, which is the split that the paper reports.
The column was left unchanged because the model reviews saw it.
