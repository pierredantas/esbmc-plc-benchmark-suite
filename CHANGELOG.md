# Changelog

## Unreleased

- `validation_status`: the value `validated` is renamed `route-agreed` in the schema, the 56 descriptors, and the scripts that read it. The status checks agreement among ESBMC paths and was never independent evidence. Programs, properties, and expected verdicts are unchanged.
- Adds `evidence/independent_confirmation.csv` and `evidence/independent_confirmation.py`: per variant of the core suite, the checks that agree with the expected verdict, and whether NuSMV or PLCverif is among them (137 of 186 variants).
- Corrects documentation counts only: the README names release v1.6.1 and scopes its PLCverif and NuSMV figures to the core suite, and the `SUITE.yml` comments give the current LD-textual (20) and ST (58) counts. No program, property, verdict, or `validation_status` changes.

## 1.6.1

- Retries the 11 OSCAT blocks that timed out in v1.6.0 with a 600 s limit (4 scans). ESBMC (C route) finds no violation in `st_oscat_ff_d4e` and `st_oscat_ltch_4`, so 12 of the 21 OSCAT blocks now carry `confirmed_by: [esbmc-c-route]` and 9 remain without a result (`evidence/oscat_postechsv_checks_2026-11-30.tsv`).
- Programs, properties, expected verdicts, and `validation_status` are unchanged.

## 1.6.0

- Adds 25 Structured Text benchmarks, all `candidate`: 21 function blocks from OSCAT BASIC 3.36 (`st_oscat_*`; `DRIVER_1` and `SCHEDULER_2` from the PLC-lang port) and 4 programs from `postechsv/plc-release` (`st_pv_*`). The tree now holds 142 benchmarks over 211 variants (144 SAFE, 67 VIOLATION).
- Each OSCAT block is wrapped in a PROGRAM so the properties can name its pins; the block text is unmodified. The expected verdicts are `true` by expert reading. ESBMC (C route through MatIEC, 4 scans, 150 s limit) finds no violation in 10 of the 21 and times out on the other 11; `evidence/oscat_postechsv_checks_2026-11-30.tsv` lists each result.
- The `st_pv_*` programs are rewritten from SCL to IEC ST, with the variables their requirements drive declared `VAR_INPUT`. Their `false` verdicts rest on an ESBMC counterexample within 20 scans, with the source's `CYCLE <= 20` conjunct dropped.
- Adds `oscat` and `postechsv` to the `source.origin` values of `schema/benchmark.schema.json`.
- The 117 benchmarks of v1.5.9 are unchanged, and so are their verdicts and `validation_status`. The accompanying paper analyzes only those 117.

## 1.5.9

- Removes the review sheets of a language model and its notes from `evidence/expert_audit/` (`grok_*`, `GROK_REVIEW_NOTES.md`) and their description in the README files. The sample, protocol, and blank review sheet remain.
- Programs, properties, expected verdicts, and `validation_status` are unchanged.

## 1.5.8

- Removes the review sheet of one human expert that release v1.5.7 added to `evidence/expert_audit/`. The authors withdrew it, and no human review of the sample is claimed.
- Programs, properties, expected verdicts, and `validation_status` are unchanged.

## 1.5.6

- Adds `evidence/evidence_levels.py`, which recomputes Table 4 of the paper (evidence levels E1 to E5 by method) from the evidence files, and `evidence/semantics_questionnaire/`,
  the 14-item questionnaire on PLC execution rules, without its answer key.
- `SUITE.yml` carries the suite DOI (the concept DOI 10.5281/zenodo.21642385).
- `evidence/README.txt` states which scripts run outside the authoring machine and which record its computation; `evidence/expert_audit/README.md` states the validation status that `sample.csv` records.
  `GROK_REVIEW_NOTES.md` cites Section 7.1.
- Programs, properties, expected verdicts, and `validation_status` are unchanged.

## 1.5.5

- Adds `evidence/replay/`: an execution replay of all 186 variants without ESBMC (Beremiz and MatIEC to C, the MatIEC function blocks at a fixed scan time of 10 ms).
  It reproduces 57 of the 63 expected violations with a failing input sequence (all 25 in validated benchmarks) and finds no counterexample for 115 of the 123 expected-safe variants;
  12 variants did not build, 1 timed out, and `sfc_counter_reset` contradicts its label. `fb_oracle.c` shows that the MatIEC counters stop at their preset.
- Programs, properties, expected verdicts, and `validation_status` are unchanged.

## 1.5.4

- `evidence/expert_audit/GROK_REVIEW_NOTES.md` now names the files that the release holds (`grok_run1_*`, `grok_run2_*`, `sample.csv`, `review_pack.md`) and states that the summary reports written by the model are not released.
  The Institute at the Technical University of Munich is named as in the paper.
- `evidence/revision/viac/*.json` no longer hold the absolute path of the build (placeholder `<path-to-esbmc-8.6.0>`); `evidence/README.txt` records the build commit and the source of the classes used in the paper.
- `SUITE.yml` carries the release version.
- Programs, properties, expected verdicts, and `validation_status` are unchanged.

## 1.5.3

- `validation_status`: 8 benchmarks change from `candidate` to `validated` (48 validated and 69 candidates become 56 and 61): `g_ctd_load`, `g_ctu_saturate`,
  `g_fwd_rev_interlock`, `g_timer_latch_mix`, `g_tp_pulse`, `ld_edge_counter`, `ld_timer_latch_mix`, and `ld_tp_pulse`. Releases v1.3.3 and v1.3.4 applied the
  validation rule only to the benchmarks already marked `validated`. Applied to all 117 benchmarks, it also admits these 8: each has one variant that build 8.6
  matches with the gate passed and that the C route confirms, and PLCverif confirms each as well. The rows are in `evidence/validation_status_v1.5.3.csv`.
- `evidence/validated.json`, `evidence/core_numbers.json`, and the `status` column of `evidence/variants_302.csv` follow the new split (the column had kept the split
  from before the v1.3.3 demotions). `evidence/expert_audit/sample.csv` keeps the status that the reviewer saw.
- Programs, properties, and expected verdicts are unchanged.

## 1.5.2

- Tag v1.5.1 (10.5281/zenodo.24573144) was created before the changes below were merged and holds the content of v1.5.0.
- Adds the review of the expert-audit sample by a language model (Grok 4.5, November 26, 2026), because no human expert had answered: the sheets of a first run
  (32 agree, 15 unsure, 0 disagree) and its three simulated repeat passes, the sheet and prompt of a second run (46 agree, 1 unsure, 0 disagree), and a note that
  states the limits (`evidence/expert_audit/grok_*`, `GROK_REVIEW_NOTES.md`). It is not an independent human audit.
- Programs, properties, and expected verdicts are unchanged.

## 1.5.0

- Adds `independent/`, a tier of three programs that someone outside the author group wrote (public GitHub projects under GPL-2.0, Apache-2.0, and MIT) with
  ten properties that we wrote for them. Each has a descriptor, the normalized program, a properties file, and `independent/results.json` lists the answers of
  ESBMC 8.4, ESBMC 8.6, the C route, and PLCverif. The tier is outside `benchmarks/` and the 117 benchmarks and 186 variants of the paper.
- The schema accepts the source origin `github-public`. `runner/validate.py` and `runner/schema_check.py` cover `independent/`, so the validator now reports 120 descriptors.
- Programs, properties, and expected verdicts of the 117 benchmarks are unchanged.

## 1.4.2

- `g_two_hand_fb`: the witness text of both variants now matches the recorded runs. ESBMC 8.4 returns SAFE on both variants and fails the
  ingestion gate on `program.xml` only; ESBMC 8.6 passes the gate and returns SAFE on both, as does the C route.
  Programs, properties, and expected verdicts are unchanged.

## 1.4.1

- Terminology: the remaining uses of "ground truth" are replaced by "expected verdict", "verdict basis", or, in the language-model
  documentation (`ml/README.md`, `ml/scripts/build_dataset.py`), "reference" for the human-written `props.yaml`. The same replacement is made in
  `docs/selection_50.md` and in the witness of `g_two_hand_fb`. The title in
  `CITATION.cff` now matches the current manuscript. The key `ground_truth` and its replacement `verdict_basis` are documented in the 1.4.0 entry only.
- Programs, properties, and expected verdicts are unchanged.

## 1.4.0

- Schema: every `benchmark.yml` now carries a required `semantics` block (`scan_order`, `verdict_scope`, and where they apply
  `retained_state`, `timer_counter_model`, `arithmetic`). The 117 descriptors are filled from `evidence/semantics.yml`.
- Schema: the per-variant key `ground_truth` is renamed `verdict_basis`. Files that use the old key no longer validate.
- `evidence/semantics.yml` mirrors the descriptors; the descriptors are authoritative.

## 1.3.4

- `validation_status`: `g_two_hand_fb` changes from `candidate` to `validated` (47 validated and 70 candidates become 48 and 69).
  The C-route rerun of October 30, 2026 already confirmed both variants, and the earlier count did not use it. A repeat on
  November 23, 2026 with ESBMC 8.6.0 built from its tag (commit 5836d7c4) gives the same verdicts. The nine records, and the log of the tenth variant (`g_ppu_evolution_1`, where the harness generator
  stops), are in `evidence/c_route_pinned_2026-11-23/`, the change in `evidence/validation_status_v1.3.4.csv`, and the list in `evidence/validated.json`.

## 1.3.3

- `validation_status`: 18 benchmarks change from `validated` to `candidate` (65 validated and 52 candidates become 47 and 70).
  The validation rule requires every variant on two ESBMC routes that share no front end, and the retained evidence files
  show both routes for 47 of the 65 benchmarks. The 18 benchmarks and the reason for each are in
  `evidence/validation_status_v1.3.3.csv`.
- Programs, properties, and expected verdicts are unchanged.
- `evidence/core_numbers.json`, `evidence/variants_302.csv`, and `evidence/structural.json` still record the v1.3.2 status of each benchmark.

## 1.3.2

- Corrects `evidence/semantics.yml` and the `g_two_hand` descriptor; adds `evidence/revision/`.
