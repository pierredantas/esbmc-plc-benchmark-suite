#!/usr/bin/env python3
"""Recompute Table 4 of the paper (evidence level E1 to E5 by method) from the evidence files.

A variant is graded by the checks that agree with its expected verdict today: ESBMC 8.6 on the ladder route (gate
passed), the MATIEC C route, NuSMV, and PLCverif. Two checks count together only when they do not share the assumption
that could make both wrong: 8.6 and the C route share ESBMC's solver, the C route and PLCverif share the property
encoding, and NuSMV and PLCverif share the NuSMV engine.

  E1  expected VIOLATION that at least one check reproduces
  E2  fault-injection variant, not E1, whose benchmark has an agreeing check on every variant
  E3  two or more agreeing checks that do not share an assumption
  E4  one agreeing check (or two that share an assumption), or no agreeing check and an expert-set verdict
  E5  no agreeing check and no expert justification beyond the construction argument or the consensus

Usage: python3 evidence/evidence_levels.py
"""
import csv, glob, json, os, collections, itertools

HERE = os.path.dirname(os.path.abspath(__file__))
DEPENDENT = {frozenset(p) for p in (("8.6", "C"), ("C", "PLCverif"), ("NuSMV", "PLCverif"))}


def key(r):
    return r["id"] + "__" + os.path.splitext(r["file"])[0]


rows = [r for r in csv.DictReader(open(os.path.join(HERE, "variants_302.csv"), encoding="utf-8")) if r["core_suite"] == "yes"]
pv = json.load(open(os.path.join(HERE, "plcverif_verdicts_208.json")))
st = json.load(open(os.path.join(HERE, "revision/plcverif_st/results.json")))
c_confirmed = set(json.load(open(os.path.join(HERE, "acm_c_route_confirmed_core.json"))))
c_rerun = {}
for d in ("revision/viac", "c_route_pinned_2026-11-23"):
    for f in glob.glob(os.path.join(HERE, d, "*.json")):
        j = json.load(open(f, encoding="utf-8"))
        c_rerun[os.path.basename(f)[:-5]] = all(r.get("status") == "correct" for r in j["runs"].values())


def plcverif(r):
    k = key(r)
    return st[k]["verdict"] if k in st and st[k].get("status") == "run" else pv.get(k)


def agreeing(r):
    k = key(r)
    out = set()
    if r["s86"] == "correct" and r["g86"] == "pass":
        out.add("8.6")
    if k in c_confirmed or c_rerun.get(k, False):
        out.add("C")
    if r["nusmv"] == r["exp"]:
        out.add("NuSMV")
    if plcverif(r) == r["exp"]:
        out.add("PLCverif")
    return out


checks = {key(r): agreeing(r) for r in rows}
by_bench = collections.defaultdict(list)
for r in rows:
    by_bench[r["id"]].append(r)


def grade(r):
    s = checks[key(r)]
    if r["exp"] == "VIOLATION" and s:
        return "E1"
    if r["method"] == "fault-injection" and s and all(checks[key(x)] for x in by_bench[r["id"]]):
        return "E2"
    if any(frozenset(p) not in DEPENDENT for p in itertools.combinations(sorted(s), 2)):
        return "E3"
    if s or r["method"] == "expert":
        return "E4"
    return "E5"


table = collections.Counter((grade(r), r["method"]) for r in rows)
methods = ["expert", "fault-injection", "cross-tool-consensus"]
print("Level  " + "  ".join(f"{m:>20}" for m in methods) + "     All")
for g in ("E1", "E2", "E3", "E4", "E5"):
    cells = [table[(g, m)] for m in methods]
    print(f"{g:5}  " + "  ".join(f"{c:>20}" for c in cells) + f"  {sum(cells):>5}")
