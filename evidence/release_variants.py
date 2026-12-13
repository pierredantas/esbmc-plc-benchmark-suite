#!/usr/bin/env python3
"""Per-variant evidence for every benchmark in the repository, with no core-suite filter.

Core variants come from evidence_levels.py (variants_302.csv and the confirmation files). The 25 structured-text
benchmarks of v1.6.0 and the composed benchmarks added after them come from the TSV and record files named below.
Writes evidence/release_variants.csv and prints the headline counts.

Usage: python3 evidence/release_variants.py
"""
import contextlib, csv, collections, glob, io, itertools, json, os, re
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
src = open(os.path.join(HERE, "evidence_levels.py")).read().replace("os.path.abspath(__file__)", repr(os.path.join(HERE, "evidence_levels.py")))
g = {"__name__": "el"}
with contextlib.redirect_stdout(io.StringIO()):
    exec(compile(src, "evidence_levels.py", "exec"), g)
core_rows, core_checks, DEPENDENT = g["rows"], g["checks"], g["DEPENDENT"]


def tsv(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


oscat_c = {r["benchmark"]: r for r in tsv("oscat_postechsv_checks_2026-11-30.tsv")}
oscat_pv = {r["benchmark"]: r for r in tsv("oscat_postechsv_plcverif_2026-12-12.tsv")}
comp_pv = {r["variant"].split("/")[1]: r for r in tsv("st_composites_check_2026-12-12.tsv")}
scale_confirmed = json.load(open(os.path.join(HERE, "scale_confirmations.json")))
records = {os.path.basename(f)[:-5]: json.load(open(f)) for f in glob.glob(os.path.join(HERE, "esbmc86/records/scale_*.json"))}


def run_state(rec, build, exp):
    run = (rec or {}).get("runs", {}).get(build) or {}
    gate = (run.get("encoding") or {}).get("gate", "-")
    status = run.get("status", "-")
    return status, gate


def new_row(b, v, folder):
    name = os.path.splitext(v["file"])[0]
    bid = b["id"]
    exp = "SAFE" if v["expected_verdict"] else "VIOLATION"
    row = dict(id=bid, file=v["file"], domain=b["domain"], lang=b["language"], origin=b["source"]["origin"], status=b.get("validation_status"),
               method=v["verdict_basis"]["method"], exp=exp, s84="-", g84="-", s86="-", g86="-", c_route=0, nusmv=0, plcverif=0)
    if b["language"] == "ST":
        c = oscat_c.get(bid)
        if c and exp == "SAFE" and c["result"] == "verified":
            row["c_route"] = 1
        if c and exp == "VIOLATION" and c["result"].startswith("violated"):
            row["c_route"] = 1
        p = oscat_pv.get(bid)
        if p and p["plcverif_nusmv"] == exp:
            row["plcverif"] = 1
        q = comp_pv.get(name)
        if q and q["plcverif_nusmv"] == exp:
            row["plcverif"] = 1
    else:
        rec = records.get(f"{bid}__{name}")
        row["s84"], row["g84"] = run_state(rec, "v8.4", exp)
        row["s86"], row["g86"] = run_state(rec, "v8.6", exp)
        tools = scale_confirmed.get(f"{bid[len('scale_'):]}/{name}", [])
        row["nusmv"] = int("nusmv" in tools)
        row["plcverif"] = int("plcverif-nusmv" in tools)
    return row


new = []
core_ids = {r["id"] for r in core_rows}
for bp in sorted(glob.glob(os.path.join(ROOT, "benchmarks/*/*/benchmark.yml"))):
    b = yaml.safe_load(open(bp))
    if b["id"] in core_ids:
        continue
    for v in b["variants"]:
        new.append(new_row(b, v, os.path.dirname(bp)))

allrows = []
for r in core_rows:
    s = core_checks[g["key"](r)]
    allrows.append(dict(id=r["id"], file=r["file"], domain=r["domain"], lang=r["lang"], origin=r["origin"], status={"validated": "route-agreed"}.get(r["status"], r["status"]), method=r["method"], exp=r["exp"],
                        s84=r["s84"], g84=r["g84"], s86=r["s86"], g86=r["g86"], c_route=int("C" in s), nusmv=int("NuSMV" in s), plcverif=int("PLCverif" in s), core=1))
for r in new:
    r["core"] = 0
    allrows.append(r)

for r in allrows:
    r["key"] = r["id"] + "__" + os.path.splitext(r["file"])[0]
    s = set()
    if r["s86"] == "correct" and r["g86"] == "pass":
        s.add("8.6")
    if r["c_route"]:
        s.add("C")
    if r["nusmv"]:
        s.add("NuSMV")
    if r["plcverif"]:
        s.add("PLCverif")
    r["checks"] = s
by_bench = collections.defaultdict(list)
for r in allrows:
    by_bench[r["id"]].append(r)


def grade(r):
    s = r["checks"]
    if r["exp"] == "VIOLATION" and s:
        return "E1"
    if r["method"] == "fault-injection" and s and all(x["checks"] for x in by_bench[r["id"]]):
        return "E2"
    if any(frozenset(p) not in DEPENDENT for p in itertools.combinations(sorted(s), 2)):
        return "E3"
    if s or r["method"] == "expert":
        return "E4"
    return "E5"


def build_state(r, build, s, gate):
    if build == "86":
        return s
    return s + "/" + gate


def verdict(r, build):
    s, gate = r["s" + build], r["g" + build]
    if s == "correct" and gate == "pass":
        return "agree"
    if s == "wrong" and gate == "pass":
        return "wrong"
    return build_state(r, build, s, gate)


fields = ["key", "id", "file", "domain", "lang", "origin", "status", "method", "exp", "core", "level", "esbmc84", "esbmc86", "c_route", "nusmv", "plcverif", "independent", "any_second"]
out = []
for r in allrows:
    ind = int(bool(r["checks"] & {"NuSMV", "PLCverif"}))
    out.append(dict(key=r["key"], id=r["id"], file=r["file"], domain=r["domain"], lang=r["lang"], origin=r["origin"], status=r["status"], method=r["method"],
                    exp=r["exp"], core=r["core"], level=grade(r), esbmc84=verdict(r, "84"), esbmc86=verdict(r, "86"), c_route=r["c_route"], nusmv=r["nusmv"],
                    plcverif=r["plcverif"], independent=ind, any_second=int(bool(r["checks"] - {"8.6"}))))
with open(os.path.join(HERE, "release_variants.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(out)

C = collections.Counter


def report(name, sel):
    sub = [o for o in out if sel(o)]
    att = [o for o in sub if o["esbmc86"] != "-"]
    print(f"{name}: {len(sub)} variants of {len({o['id'] for o in sub})} benchmarks; 8.4 agrees {sum(o['esbmc84'] == 'agree' for o in sub)}, "
          f"false or wrong {sum(o['esbmc84'] == 'wrong' for o in sub)}; 8.6 agrees {sum(o['esbmc86'] == 'agree' for o in sub)} of {len(att)} attempted; "
          f"independent {sum(o['independent'] for o in sub)}; any second check {sum(o['any_second'] for o in sub)}")


report("all", lambda o: True)
report("core", lambda o: o["core"])
report("added since v1.5.9", lambda o: not o["core"])
report("independent", lambda o: o["independent"])
print("level", sorted(C(o["level"] for o in out).items()))
print("status", dict(C(o["status"] for o in out)))
print("8.4 states", dict(C(o["esbmc84"] for o in out if not o["core"] and o["lang"] != "ST")))
print("8.6 states", dict(C(o["esbmc86"] for o in out if not o["core"] and o["lang"] != "ST")))
