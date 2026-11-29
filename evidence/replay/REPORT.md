# Independent replay of the expected verdicts

Executes every program of the suite, without ESBMC, and checks the expected verdict by running it.

## Method
- Each program is compiled to C by Beremiz and MatIEC (the suite's own C route up to the harness; textual ladder is first converted to PLCopen XML by `tools/ld_text_to_xml.py`) and compiled with the host C compiler.
- A replay harness runs the real IEC function blocks of the MatIEC library with a **fixed scan time of 10 ms**, drives the inputs, and checks the properties after every scan. A property of kind `termination` fails when a scan does not end within 2 s.
- **Expected VIOLATION:** the replay should find an input sequence that makes a property fail (a counterexample, replayed).
  **Expected SAFE:** the replay should find none. This is testing, not a proof: the evidence is bounded.
- Search per variant: (1) exhaustive over all boolean input sequences up to a depth that keeps the count near 2^22; (2) random sequences with three input-change rates, length 40;
  (3) random sequences of length 300 and 1100. Integer and real inputs are drawn from a pool of the program's own constants, their sums and differences, and fixed extremes. The two counter-fuse families use sequences as long as their threshold.
- Environment: MatIEC 7949c0b, Beremiz df4370c, Apple clang version 21.0.0 (clang-2100.1.1.101). Compiled with `-O2 -fno-finite-loops`.

## Results
| Group | Variants | violation reproduced | no counterexample found | violation not reproduced | contradiction | not replayed: no assertion | not replayed: not built | not replayed: timeout |
|---|---|---|---|---|---|---|---|---|
| All variants | 186 | 57 | 115 | 0 | 1 | 0 | 12 | 1 |
| Validated benchmarks | 88 | 25 | 63 | 0 | 0 | 0 | 0 | 0 |
| Candidate benchmarks | 98 | 32 | 52 | 0 | 1 | 0 | 12 | 1 |
| Language FBD | 7 | 2 | 5 | 0 | 0 | 0 | 0 | 0 |
| Language IL | 3 | 0 | 3 | 0 | 0 | 0 | 0 | 0 |
| Language LD-graphical | 88 | 27 | 59 | 0 | 0 | 0 | 2 | 0 |
| Language LD-textual | 25 | 6 | 19 | 0 | 0 | 0 | 0 | 0 |
| Language SFC | 5 | 2 | 2 | 0 | 1 | 0 | 0 | 0 |
| Language ST | 58 | 20 | 27 | 0 | 0 | 0 | 10 | 1 |
| Expert-audit sample (47) | 47 | 17 | 29 | 0 | 0 | 0 | 0 | 1 |
| Sample stratum: control | 7 | 3 | 4 | 0 | 0 | 0 | 0 | 0 |
| Sample stratum: integer overflow | 11 | 5 | 6 | 0 | 0 | 0 | 0 | 0 |
| Sample stratum: latch or seal-in | 11 | 2 | 9 | 0 | 0 | 0 | 0 | 0 |
| Sample stratum: timer or counter model | 18 | 7 | 10 | 0 | 0 | 0 | 0 | 1 |

Of the 63 variants with an expected violation, 57 are reproduced by an independent execution that finds a failing input sequence; the sequences are in `confirmed_counterexamples.csv`.
Of the 123 variants with an expected safe verdict, 115 survive the search with no counterexample.

### Differences to examine
- **sfc_counter_reset/program.xml** (expected SAFE): contradiction. Property P1, failing scan 3. Sequence: scan 1: RESET=0, RESETCOUNTERVALUE=265; scan 2: RESET=0, RESETCOUNTERVALUE=99; scan 3: RESET=1, RESETCOUNTERVALUE=22

### Not replayed
- 7 variants, not replayed: not built (6 error(s) found. Bailing out!): st_swat_eq1/sleg_EQ1_0.st, st_swat_ge1/sleg_GE1_0.st, st_swat_le1/sleg_LE1_0.st, st_swat_level1/sleg_level1_0.st, st_swat_level1/smal_level1_0.st, st_swat_sub1/sleg_sub1_0.st ...
- 3 variants, not replayed: not built (Parsing failed because of too many consecutive syntax errors. Bailing ): st_swat_eq1/smal_EQ1_0.st, st_swat_ge1/smal_GE1_0.st, st_swat_le1/smal_LE1_0.st
- 1 variants, not replayed: not built (no POU instance struct in the generated header): g_ppu_evolution_1/evolution_1.xml
- 1 variants, not replayed: not built (7 error(s) found. Bailing out!): g_traffic_light_pedestrian/plc.xml
- 1 variants, not replayed: timeout (search exceeded the time limit): st_swat_timer1/smal_timer1_0.st

## Findings
1. **`sfc_counter_reset` (expected SAFE) fails the replay.** The program is a Sequential Function Chart: the step that loads the reset value becomes active one scan after the transition `Reset` fires, so in the scan where `Reset` first becomes ON the output does not yet equal `ResetCounterValue` (sequence above). The label assumes a same-scan update, as in its Structured Text twin `st_counter_reset`, where the replay finds no counterexample. The variant is a candidate (expert-labeled, scan order "tool-defined"); the label depends on SFC step timing and needs a decision.
2. **Counters saturate in the MatIEC library.** `CTU` stops counting at its preset and `CTD` stops at 0, where the standard model keeps counting (see `fb_oracle.c` and `fb_oracle_output.txt`). Any C-route verdict about a counter that passes its preset rests on this behavior.
3. **A termination check needs `-fno-finite-loops`.** At `-O2`, Apple clang removes the infinite loop of the injected hang (it assumes loops terminate), so an intermediate run reported "not reproduced" for the hang in the tank programs. The final run compiles with `-fno-finite-loops` and reproduces it.
4. **Integer-overflow stratum.** All 11 sample variants are replayed through the termination watchdog: 5 hang as expected and 6 do not. The replay does not exercise 16-bit wraparound of arithmetic itself except where a program's own code reaches it.

## What this does and does not show
- It is **independent of ESBMC**, of its ladder front end, and of its solver, and it executes the program on the real IEC function blocks, which the paper had not done ("we did not replay the counterexamples").
- It is **not independent of Beremiz and MatIEC**: the translation to C and the library semantics are the same as in the suite's C route. A defect in MatIEC would affect both.
- A reproduced violation is a checked counterexample. A safe verdict that survives is **bounded testing**, not a proof; deep triggers can be missed, and the search is random beyond depth 12.
- The scan time is fixed at 10 ms. The C route treats time more freely, so the two do not cover the same executions.
- 12 variants were not built (10 SWaT Structured Text programs that MatIEC rejects, `g_ppu_evolution_1` where the harness generator stops, and `g_traffic_light_pedestrian/plc.xml`, which MatIEC rejects) and `st_swat_timer1/smal_timer1_0.st` timed out. Together they are 5 of the 63 expected-violation variants plus 1 timeout, and 7 expected-safe variants.

## Reproduce
`python3 replay.py --all --out results_all.csv`, then `python3 make_report.py`. Needs the suite clone, `~/plc-tools` (Beremiz, MatIEC), and a C compiler; on the machine that produced these results the default macOS SDK cannot link, so `MacOSX15.sdk` is selected (`REPLAY_SDK`). Seeds are fixed.
