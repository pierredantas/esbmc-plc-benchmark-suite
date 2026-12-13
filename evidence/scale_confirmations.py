#!/usr/bin/env python3
"""List the independent checks that match each scale variant; tools/gen_composite.py reads the result.

    python3 evidence/scale_confirmations.py > evidence/scale_confirmations.json
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = {"nusmv": "nusmv", "plcverif": "plcverif-nusmv"}


def rows(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


found = {}


def add(fam, n, variant, tool, verdict, expected):
    if tool in TOOL and verdict == expected:
        found.setdefault(f"{fam}_{n}/{variant}", set()).add(TOOL[tool])


for r in rows("scaling_2026-12-13.tsv") + rows("scaling_twin_2026-12-13.tsv"):
    if r["family"] != "delay" or r["tool"] != "nusmv":
        add(r["family"], r["N"], r["variant"], r["tool"], r["verdict"], r["expected"])
for r in rows("scale_delay_nusmv_2026-12-13.tsv"):
    add(r["family"], r["N"], r["variant"], r["tool"], r["verdict"], "SAFE" if r["variant"] == "clean" else "VIOLATION")
for r in rows("scale_composites_check.tsv"):
    fam, n = r["benchmark"].split("_")[1:]
    add(fam, n, r["variant"][:-3], "nusmv", r["nusmv"], r["expected"])
print(json.dumps({k: sorted(v) for k, v in sorted(found.items())}, indent=1))
