# Independent replay

Executes every program of the suite without ESBMC and checks the expected verdict by running it. `REPORT.md` states the method, the results, and the limits.

- `replay.py`: compiles each program with Beremiz and MatIEC (`~/plc-tools`), builds a harness that runs the MatIEC function blocks at a fixed scan time of 10 ms,
  drives the inputs, and checks the properties after every scan. `python3 replay.py --all --out results_all.csv`.
- `make_report.py`: writes the method and results tables (`REPORT_body.md`) and `confirmed_counterexamples.csv` from `results_all.csv`; `REPORT.md` adds the findings and limits by hand.
- `results_all.csv`: one row per variant with the outcome and, for a violation, the failing input sequence. `confirmed_counterexamples.csv` lists the reproduced violations.
- `fb_oracle.c`, `fb_oracle_output.txt`: the MatIEC standard function blocks run on fixed input sequences (timers, counters, latches, edges); the counters stop at their preset.

On macOS the default SDK may fail to link; set `REPLAY_SDK` to a working SDK. Compile flags include `-fno-finite-loops`, which the termination check needs.
