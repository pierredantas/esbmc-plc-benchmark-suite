#!/usr/bin/env python3
"""Write evidence/independent_confirmation.csv: one row per core-suite variant with the checks that agree.

independent = NuSMV or PLCverif returns the expected verdict. Neither ends in ESBMC, so this column, unlike
validation_status, is evidence that does not depend on ESBMC. Reuses the grading of evidence_levels.py.

Usage: python3 evidence/independent_confirmation.py
"""
import contextlib, csv, io, os, runpy

HERE = os.path.dirname(os.path.abspath(__file__))
with contextlib.redirect_stdout(io.StringIO()):
    g = runpy.run_path(os.path.join(HERE, "evidence_levels.py"))
rows, checks, grade, key = g["rows"], g["checks"], g["grade"], g["key"]

with open(os.path.join(HERE, "independent_confirmation.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["variant", "status", "evidence_level", "esbmc_ladder_8.6", "c_route", "nusmv", "plcverif", "independent", "any_second_check"])
    for r in rows:
        s = checks[key(r)]
        w.writerow([key(r), {"validated": "route-agreed"}.get(r["status"], r["status"]), grade(r), int("8.6" in s), int("C" in s), int("NuSMV" in s), int("PLCverif" in s),
                    int(bool(s & {"NuSMV", "PLCverif"})), int(bool(s - {"8.6"}))])
