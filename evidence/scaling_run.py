#!/usr/bin/env python3
"""Run the scaling series on ESBMC 8.6 (ladder and C route), NuSMV, and PLCverif, 120 s per run.

    GEN_OUT=DIR python3 tools/gen_composite.py FAMILY 4 8 16 32 64     (once per family)
    JAVA=... PLCVERIF=... NUSMV=... BUILTIN_SCL=... IEC_BLOCKS_SCL=... ESBMC=... PLC_TOOLS=... \
        python3 evidence/scaling_run.py SERIES_DIR OUT.tsv [WORKERS]

Each series directory holds clean.ld, bomb.ld, props.yaml, benchmark.yml. The tools run concurrently, so wall times
carry the load of WORKERS parallel jobs on one machine.
"""
import concurrent.futures as cf
import csv
import glob
import json
import os
import pathlib
import re
import resource
import subprocess
import sys
import tempfile
import threading
import time

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "runner"))
sys.path.insert(0, str(ROOT / "evidence"))
from ld_text_to_xml import translate  # noqa: E402
from record import property_variables  # noqa: E402
import xml2smv  # noqa: E402

LIMIT = 120
ESBMC = os.environ["ESBMC"]
NUSMV = os.environ["NUSMV"]
PV_GATE = threading.Semaphore(3)


def elements(path):
    return len(re.findall(r"XI[CO]\(|OTE\(|TON\(|CTU\(", pathlib.Path(path).read_text()))


def timed(args, **kw):
    t0 = time.time()
    try:
        p = subprocess.run(["/usr/bin/time", "-l"] + args, capture_output=True, text=True, timeout=LIMIT, **kw)
    except subprocess.TimeoutExpired:
        return None, LIMIT, 0, ""
    m = re.search(r"(\d+)\s+maximum resident set size", p.stderr)
    return p, time.time() - t0, int(m.group(1)) / 2**20 if m else 0, p.stdout + p.stderr


def esbmc_ladder(xml_ld, props, clean):
    mode = ["--k-induction", "--max-k-step", os.environ.get("MAXK", "50")] if clean else ["--incremental-bmc", "--max-k-step", os.environ.get("BMAXK", "20")]
    p, dt, mem, out = timed([ESBMC, xml_ld, "--ld-props", props, "--ld-sound-mode", "--ld-scan-watchdog", "--ld-scan-budget", "8"] + mode)
    if p is None:
        return "timeout", dt, mem, ""
    if "VERIFICATION SUCCESSFUL" in out:
        v = "SAFE"
    elif "VERIFICATION FAILED" in out:
        v = "VIOLATION"
    elif "UnsupportedConstruct" in out:
        v = "refused"
    else:
        v = "unknown"
    ks = re.findall(r"Unwinding.*?k = (\d+)|Trying k-induction with k = (\d+)|\bk = (\d+)", out)
    k = max([int(x) for t in ks for x in t if x] or [0])
    return v, dt, mem, f"k={k}"


def nusmv(xml, props):
    t0 = time.time()
    with tempfile.NamedTemporaryFile("w", suffix=".smv", delete=False) as f:
        f.write(xml2smv.smv_text(xml, props))
    p, dt, mem, out = timed([NUSMV, f.name])
    os.unlink(f.name)
    if p is None:
        return "timeout", dt, mem, ""
    v = "VIOLATION" if "is false" in out else "SAFE" if "is true" in out else "error"
    return v, dt, mem, ""


def plcverif(xml, props, tag, work):
    sys.path.insert(0, str(ROOT / "evidence/revision/plcverif_st"))
    import importlib.util
    spec = importlib.util.spec_from_file_location("fb", ROOT / "evidence/revision/plcverif_st/plcverif_st_fb.py")
    fb = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fb)
    x = pathlib.Path(work) / f"{tag}_201.xml"
    x.write_text(pathlib.Path(xml).read_text().replace("tc6_0200", "tc6_0201"))
    t0 = time.time()
    st = subprocess.run(["python3", os.path.expanduser("~/plc-tools/xml2st.py"), str(x.resolve())], capture_output=True, text=True).stdout
    try:
        scl, entry, uses = fb.pst.convert(st, yaml.safe_load(open(props))["properties"])
    except Exception as e:
        return "error", time.time() - t0, 0, str(e)[:60]
    f = pathlib.Path(work) / f"{tag}.scl"
    f.write_text(scl)
    files = [f.resolve().as_posix()] + ([os.environ["BUILTIN_SCL"]] if uses & {"TON", "TOF", "TP"} else []) + ([os.environ["IEC_BLOCKS_SCL"]] if uses & {"R_TRIG", "F_TRIG", "CTU", "CTD"} else [])
    with PV_GATE:
        r, dt, _ = fb.pst.run_plcverif(fb.JAVA, fb.PV, fb.NU, files, entry, tag, (pathlib.Path(work) / f"out_{tag}").resolve().as_posix())
    v = {"SATISFIED": "SAFE", "VIOLATED": "VIOLATION"}.get(r[0] if r else "", "unknown")
    return v, time.time() - t0, 0, ""


def c_route(program, props, clean):
    t0 = time.time()
    with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as o:
        pass
    try:
        subprocess.run([sys.executable, str(ROOT / "runner/record_via_c.py"), program, props, "true" if clean else "false", "--tool", f"e={ESBMC}", "--scans", "4", "--timeout", str(LIMIT), "-o", o.name],
                       capture_output=True, text=True, timeout=LIMIT + 60)
        run = json.load(open(o.name))["runs"]["e"]
        v = {"SAFE": "SAFE", "VIOLATION": "VIOLATION"}.get(run["verdict"], "timeout" if run["verdict"] == "timeout" else "unknown")
        return v, float(run.get("cpu_time_s") or time.time() - t0), 0, ""
    except Exception as e:
        return "error", time.time() - t0, 0, str(e)[:50]
    finally:
        os.unlink(o.name)


def jobs(series):
    for d in sorted(p for p in glob.glob(os.path.join(series, "*")) if os.path.isdir(p)):
        meta = yaml.safe_load(open(os.path.join(d, "benchmark.yml")))
        fam, n = os.path.basename(d).rsplit("_", 1)
        props = os.path.join(d, "props.yaml")
        pv = property_variables(yaml.safe_load(open(props)))
        for variant, clean in (("clean", True), ("bomb", False)):
            text = open(os.path.join(d, variant + ".ld")).read()
            work = tempfile.mkdtemp(prefix=f"sc_{fam}_{n}_{variant}_")
            xml = os.path.join(work, variant + ".xml")
            open(xml, "w").write(translate(f"{fam}{n}{variant}", text, pv))
            ldx = os.path.join(work, variant + "__xml.ld")
            open(ldx, "w").write(open(xml).read())
            cr = os.path.join(work, "src.xml")
            open(cr, "w").write(open(xml).read())
            base = dict(family=fam, N=int(n), elements=elements(os.path.join(d, variant + ".ld")), variant=variant, expected="SAFE" if clean else "VIOLATION")
            yield base, "esbmc86_ladder", lambda ldx=ldx, props=props, clean=clean: esbmc_ladder(ldx, props, clean)
            yield base, "nusmv", lambda xml=xml, props=props: nusmv(xml, props)
            yield base, "plcverif", lambda xml=xml, props=props, tag=f"{fam}{n}{variant}", work=work: plcverif(xml, props, tag, work)
            yield base, "esbmc86_c_route", lambda cr=cr, props=props, clean=clean: c_route(cr, props, clean)


def main():
    series, out = sys.argv[1], sys.argv[2]
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    rows = []

    def run(item):
        base, tool, fn = item
        try:
            v, dt, mem, note = fn()
        except Exception as e:
            v, dt, mem, note = "error", 0, 0, str(e)[:60]
        row = dict(base, tool=tool, verdict=v, time_s=round(dt, 2), max_rss_mb=round(mem, 1), note=note)
        print(row, flush=True)
        return row

    with cf.ThreadPoolExecutor(workers) as ex:
        for row in ex.map(run, list(jobs(series))):
            rows.append(row)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["family", "N", "elements", "variant", "expected", "tool", "verdict", "time_s", "max_rss_mb", "note"], delimiter="\t")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
