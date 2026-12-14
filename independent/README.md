# Independent tier

Six programs that someone outside the author group wrote, taken from public GitHub projects, with properties that the suite authors wrote
for them. They sit outside `benchmarks/` and are not part of the 117 benchmarks and 186 variants that the paper counts. The paper reports them as
a replication (Supplementary Note S4, Table S4.1).

| Directory | Source (file, repository commit, blob) | License | Elements | Properties |
|---|---|---|---|---|
| `ind_press_safety` | omarfaruq-ai/Real-Time-Systems, `Exercise 5/Project Files/plc.xml`, e0e0ca3, c8a8ccb | GPL-2.0 | 77 | P1 to P4 |
| `ind_cocktail_dispenser` | solarfiretech/Pallas, `Examples/OpenPLCEditor/Pallas/src/build/OpenPLC Runtime v4/src/plc.xml`, ead8f71, b95361a | Apache-2.0 | 29 | P1 to P4 (C1 to C4 in the paper) |
| `ind_aas_mirror` | OPCUAUniCT/AAS-for-PLC, `aas_nodeserver/rsc/openplc/plcTemplate.xml`, dd42c50, c1435dc | GPL-3.0 | 70 | P1 to P35 |
| `ind_roaster_s7` | sakunamary/Roaster_s7-200, `openplc/plc.xml` (program unit `program0` only), 9eab83d, 6d3f09f | MIT | 55 | P1 to P9 |
| `ind_step_sequencer` | jjv432/SeniorDesign, `OpenPLCFolders/Lab2b/plc.xml`, 519ab1e, cf7b0ff | MIT | 17 | P1, P2 (S1, S2 in the paper) |
| `ind_tank_interlock` | MarwaneHosni/Automatisierte-Tank-und-Pumpensteuerung, interlock slice (ST, ported), d49f234 | MIT | 236 lines (ST) | P1 to P5 |

The license of each program is the license of the project it came from, recorded in `source.license`. Each directory holds the license text of that project at the recorded commit in `LICENSE-upstream`. The CC BY 4.0 license of the suite covers only the
properties, descriptors, and results that we added.

## How the programs were prepared

`program.xml` is the original file after `normalize_io.py`, which drops the I/O addresses and declares every variable that no coil writes as an input, so that
all routes treat it as free. Nothing else changes.

`ind_tank_interlock` is the exception to that description. It is a structured-text slice of a public project, and we ported it to run in MatIEC and PLCverif: a semicolon after each `END_IF`, the global clock made an input, and one enum replaced by a BOOL. Each program file lists these edits in its header. It has three variants, the clean slice and two fault-injected copies, and only PLCverif confirms them; the ESBMC 8.6 C route times out at 200 s. The tier counts in the paper (five programs) refer to release v1.7.0 and do not include it.

## Expected verdicts

Each program has one variant. Its verdict is VIOLATION when any property is violated. The verdicts rest on agreement between ESBMC 8.6 (ladder front end) and PLCverif
on every property, not on construction, and the programs are candidates: no second ESBMC route finishes on the programs with timers. `results.json` lists, for each
property, the answers of ESBMC 8.4, ESBMC 8.6, the C route through MATIEC, and PLCverif. The properties are ours and the programs are not, so the tier tests whether
the findings on our own programs recur on code that we did not write. It is not an estimate of how often they do.

## Checks

`python3 runner/validate.py` and `python3 runner/schema_check.py` cover this directory.
