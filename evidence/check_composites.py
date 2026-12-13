#!/usr/bin/env python3
"""Check the composed scale benchmarks with ESBMC (ladder route) and NuSMV (through xml2smv.py).

    ESBMC=/path/to/esbmc NUSMV=/path/to/NuSMV python3 evidence/check_composites.py > evidence/scale_composites_check.tsv

Expected-safe variants run k-induction; expected-violation variants run incremental BMC to depth 20. The
NuSMV column counts the specifications that are false.
"""
import glob, os, re, subprocess, sys, tempfile

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import xml2smv
from ld_text_to_xml import translate

ESBMC, NUSMV = os.environ["ESBMC"], os.environ["NUSMV"]


def esbmc(xml, props, safe):
    mode = ["--k-induction"] if safe else ["--incremental-bmc", "--max-k-step", "20"]
    o = subprocess.run([ESBMC, xml, "--ld-props", props, "--ld-sound-mode", "--ld-scan-watchdog", "--ld-scan-budget", "8"] + mode,
                       capture_output=True, text=True, timeout=300)
    out = o.stdout + o.stderr
    verdict = "SAFE" if "VERIFICATION SUCCESSFUL" in out else "VIOLATION" if "VERIFICATION FAILED" in out else "OTHER"
    m = re.search(r"Violated property:\s+file \S+\s+(P\d+)", out)
    return verdict, m.group(1) if m else ""


def nusmv(xml, props):
    smv = xml2smv.smv_text(xml, props)
    with tempfile.NamedTemporaryFile("w", suffix=".smv", delete=False) as f:
        f.write(smv)
    out = subprocess.run([NUSMV, f.name], capture_output=True, text=True, timeout=300).stdout
    os.unlink(f.name)
    res = re.findall(r"-- (?:specification|invariant) .*? is (true|false)", out)
    return "SAFE" if res and "false" not in res else "VIOLATION" if "false" in res else "OTHER", res.count("false"), len(res)


print("benchmark\tvariant\texpected\tesbmc_8.6_ladder\tviolated\tnusmv\tfalse_specs\tspecs")
for d in sorted(glob.glob(os.path.join(ROOT, "benchmarks", "manufacturing", "scale_*"))):
    b = yaml.safe_load(open(os.path.join(d, "benchmark.yml")))
    props = os.path.join(d, "props.yaml")
    for v in b["variants"]:
        with tempfile.NamedTemporaryFile("w", suffix=".ld", delete=False) as f:
            f.write(translate(b["id"], open(os.path.join(d, v["file"])).read()))
        safe = v["expected_verdict"]
        ev, viol = esbmc(f.name, props, safe)
        nv, nf, ns = nusmv(f.name, props)
        os.unlink(f.name)
        print(f"{b['id']}\t{v['file']}\t{'SAFE' if safe else 'VIOLATION'}\t{ev}\t{viol}\t{nv}\t{nf}\t{ns}")
