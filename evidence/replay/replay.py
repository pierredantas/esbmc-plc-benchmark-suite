#!/usr/bin/env python3
"""Independent replay of the suite's expected verdicts by execution, without ESBMC.

For each variant: compile the program with Beremiz and MatIEC to C (the suite's own C route up to the harness),
build a replay harness that executes the real IEC function blocks of MatIEC under gcc with a fixed scan time of
10 ms, and drive it with input sequences. After every scan the harness checks the properties.

  expected VIOLATION: the replay should find an input sequence that makes a property fail (a counterexample, replayed).
  expected SAFE:      the replay should find none (bounded evidence only; it is testing, not a proof).

Input search per variant:
  1. exhaustive: all boolean input sequences up to a depth that keeps the count near 2^22;
  2. random: sequences with several input-change rates (inputs that hold a value for several scans, as timers need).
Programs with non-boolean inputs use the random search only, with a fixed set of integer values.

Usage: replay.py [--sample | --all] [--out results.csv]
"""
import argparse, csv, json, os, pathlib, re, subprocess, sys, tempfile, yaml

SUITE = pathlib.Path(os.environ.get("SUITE", pathlib.Path(__file__).resolve().parents[2]))
TOOLS = pathlib.Path(os.environ.get("PLC_TOOLS", pathlib.Path.home() / "plc-tools"))
sys.path.insert(0, str(SUITE / "runner"))
import record_via_c as R  # noqa: E402  (the suite's builder: Beremiz, MatIEC, harness text)
sys.path.insert(0, str(SUITE / "tools"))
from ld_text_to_xml import ParseError, translate  # noqa: E402

# The default macOS SDK on the machine that produced these results cannot link; MacOSX15.sdk can.
_SDK = os.environ.get("REPLAY_SDK") or "/Library/Developer/CommandLineTools/SDKs/MacOSX15.sdk"
SDK_FLAGS = ["-isysroot", _SDK] if os.path.isdir(_SDK) and sys.platform == "darwin" else []
EXH_BITS = 22
MAX_DEPTH = 12
RANDOM_SEQS = 300000
RANDOM_LEN = 40
FUSE = re.compile(r"N0*(\d+)")

PRELUDE = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <signal.h>
#include <unistd.h>
TIME __CURRENT_TIME;
#define MAXSLOT 64
static int scans_g = 1, mode_g = 0, cur_scan_g = 0, slot_g = 0, slots_g = 0, nb_g = 0, nonbool_g = 0, pchg_g = 2;
static unsigned long long bits_g = 0;
static uint64_t rs_g = 88172645463325252ULL;
static uint64_t rnd(void) { rs_g ^= rs_g << 13; rs_g ^= rs_g >> 7; rs_g ^= rs_g << 17; return rs_g; }
static long long prev_g[MAXSLOT];
static long long *tr_g;
static const char *fail_id;
static int fail_scan;
static long long ints_g[4096] = {0, 1, -1, 2, 10, 100, 255, 256, 1000, 32767, -32768};
static int nints_g = 11, term_g = 0;
static void advance_time(void) {
  __CURRENT_TIME.tv_nsec += 10000000;
  if (__CURRENT_TIME.tv_nsec >= 1000000000) { __CURRENT_TIME.tv_nsec -= 1000000000; __CURRENT_TIME.tv_sec += 1; }
}
static long long next_val(int is_bool) {
  int s = slot_g++;
  if (slot_g > slots_g) slots_g = slot_g;
  long long v;
  if (!is_bool) {
    nonbool_g = 1;
    v = ints_g[rnd() % nints_g];
  } else if (mode_g == 0) {
    v = (bits_g >> nb_g++) & 1;
  } else {
    if (cur_scan_g == 0) v = rnd() & 1;
    else v = ((rnd() % (1u << pchg_g)) == 0) ? !prev_g[s] : prev_g[s];
  }
  prev_g[s] = v;
  if (tr_g) tr_g[cur_scan_g * MAXSLOT + s] = v;
  return v;
}
BOOL nondet_bool(void) { return (BOOL)next_val(1); }
int nondet_int(void) { return (int)next_val(0); }
char nondet_char(void) { return (char)next_val(0); }
unsigned nondet_uint(void) { return (unsigned)next_val(0); }
long nondet_long(void) { return (long)next_val(0); }
float nondet_float(void) { return (float)next_val(0); }
double nondet_double(void) { return (double)next_val(0); }
#define CHECK(c, id) do { if (!(c)) { fail_id = id; fail_scan = scan; return 1; } } while (0)
"""

DRIVER = r"""
static void on_alarm(int sig) {
  (void)sig;
  fail_id = "TERMINATION"; fail_scan = cur_scan_g;
  printf("FAIL TERMINATION %d\n", cur_scan_g);
  for (int s = 0; s <= cur_scan_g; s++) { printf("S"); for (int k = 0; k < slots_g; k++) printf(" %lld", tr_g[s * MAXSLOT + k]); printf("\n"); }
  fflush(stdout); _exit(0);
}
static void report(void) {
  printf("FAIL %s %d\n", fail_id, fail_scan);
  for (int s = 0; s <= fail_scan; s++) {
    printf("S");
    for (int k = 0; k < slots_g; k++) printf(" %lld", tr_g[s * MAXSLOT + k]);
    printf("\n");
  }
}
int main(int argc, char **argv) {
  long long nseq = argc > 3 ? atoll(argv[3]) : 0;
  int depth = atoi(argv[2]);
  mode_g = atoi(argv[1]);
  int maxlen = depth > 1 ? depth : 1;
  term_g = argc > 6 ? atoi(argv[6]) : 0;
  if (argc > 7) { FILE *f = fopen(argv[7], "r"); long long x; while (f && nints_g < 4000 && fscanf(f, "%lld", &x) == 1) ints_g[nints_g++] = x; if (f) fclose(f); }
  if (term_g) signal(SIGALRM, on_alarm);
  tr_g = calloc((size_t)(maxlen + 2) * MAXSLOT, sizeof(long long));
  if (mode_g == 0) {
    scans_g = 1; bits_g = 0; nb_g = 0; run_once();
    printf("SLOTS %d NONBOOL %d\n", slots_g, nonbool_g);
    if (nonbool_g || slots_g == 0) { printf("NOEXH\n"); return 0; }
    int d = atoi(argv[3]);               /* argv[3] = bits budget in exhaustive mode */
    int dd = d / slots_g; if (dd > depth) dd = depth; if (dd < 1) dd = 1;
    scans_g = dd;
    unsigned long long total = 1ULL << (slots_g * dd);
    for (unsigned long long b = 0; b < total; b++) {
      bits_g = b; nb_g = 0; memset(tr_g, 0, (size_t)(maxlen + 2) * MAXSLOT * sizeof(long long));
      if (term_g) alarm(2);
      if (run_once()) { printf("DEPTH %d COUNT %llu\n", dd, b + 1); report(); return 0; }
    }
    printf("NONE DEPTH %d COUNT %llu\n", dd, total);
  } else {
    scans_g = depth; rs_g ^= (uint64_t)atoll(argv[4]) * 0x9E3779B97F4A7C15ULL; pchg_g = atoi(argv[5]);
    for (long long i = 0; i < nseq; i++) {
      memset(prev_g, 0, sizeof prev_g);
      if (term_g) alarm(2);
      if (run_once()) { printf("DEPTH %d COUNT %lld\n", depth, i + 1); report(); return 0; }
    }
    printf("NONE DEPTH %d COUNT %lld\n", depth, nseq);
  }
  return 0;
}
"""


def transform(harness_text):
    h = harness_text.replace("int main(void) {", "int run_once(void) {", 1)
    h = re.sub(r"for \(int scan = 0; scan < \d+; scan\+\+\) \{",
               "for (int scan = 0; scan < scans_g; scan++) {\n    cur_scan_g = scan; slot_g = 0; advance_time();", h, 1)
    h = re.sub(r'^(\s*)__ESBMC_assert\((.*), "(\w+)"\);$', r'\1CHECK(\2, "\3");', h, flags=re.M)
    h = h.replace("int run_once(void) {", PRELUDE + "\nint run_once(void) {", 1)
    h = h.replace("__CURRENT_TIME;\n#define MAXSLOT", "__CURRENT_TIME;\n#define MAXSLOT")
    return h + DRIVER


def slot_names(harness_text):
    names = re.findall(r"__SET(?:_LOCATED|_VAR)\(d\., (\w+), , nondet_\w+\(\)\);", harness_text)
    names += re.findall(r"BOOL (\w+) = nondet_bool\(\);", harness_text)
    return names


def run_bin(binary, args, timeout):
    p = subprocess.run([str(binary)] + [str(a) for a in args], capture_output=True, text=True, timeout=timeout)
    return p.stdout


def parse_result(out):
    if out.startswith("SLOTS") and "NOEXH" in out:
        return {"found": False, "skipped": True}
    lines = out.strip().splitlines()
    res = {"found": False, "skipped": False}
    for i, l in enumerate(lines):
        if l.startswith("DEPTH"):
            res["depth"], res["count"] = int(l.split()[1]), int(l.split()[3])
        if l.startswith("NONE"):
            res["depth"], res["count"] = int(l.split()[2]), int(l.split()[4])
        if l.startswith("FAIL"):
            res["found"] = True
            _, res["prop"], res["scan"] = l.split()
            res["seq"] = [list(map(int, x.split()[1:])) for x in lines[i + 1:] if x.startswith("S")]
    return res


def replay(row, workdir):
    bdir = next((SUITE / "benchmarks").glob(f"*/{row['id']}"))
    program = bdir / row["file"]
    bm = yaml.safe_load((bdir / "benchmark.yml").read_text(encoding="utf-8"))
    props = (bdir / bm.get("properties_file", "props.yaml")).resolve()
    out = {"id": row["id"], "file": row["file"], "expected": row["exp"]}
    try:
        if program.suffix == ".ld":
            names = sorted({n for _i, e in R.properties(props) if e for n in re.findall(r"\b[A-Za-z_]\w*\b", e)
                            if n.upper() not in ("TRUE", "FALSE")})
            xml = workdir / (program.stem + "_converted.xml")
            xml.write_text(translate(program.stem, program.read_text(encoding="utf-8"), names), encoding="utf-8")
            program = xml
        hfile, outdir, _w = R.build(program, props, workdir, 3)
    except (Exception, ParseError) as e:  # noqa: BLE001
        out.update(status="not built", detail=str(e).strip().splitlines()[-1][:160] if str(e).strip() else "build error")
        return out
    text = hfile.read_text(encoding="utf-8")
    term = "__ESBMC_assert" not in text      # termination property only: a scan that never ends is the violation
    lits = {int(x) for x in re.findall(r"(?<![\w.])-?\d+(?![\w.])", program.read_text(encoding="utf-8", errors="ignore"))
            if abs(int(x)) < 10**6}
    ints = workdir / "ints.txt"
    small = sorted(v for v in lits if abs(v) <= 1000)[:40]
    folded = {a + b for a in small for b in small} | {a - b for a in small for b in small}   # catches "x - 5 = 25"
    ints.write_text(" ".join(str(v + d) for v in sorted(lits | folded) for d in (-1, 0, 1)), encoding="utf-8")
    names = slot_names(text)
    cfile = workdir / "replay.c"
    cfile.write_text(transform(text), encoding="utf-8")
    binary = workdir / "replay"
    cc = subprocess.run(["gcc", "-O2", "-fno-finite-loops", "-w", *SDK_FLAGS, "-I", str(TOOLS / "matiec/lib/C"), "-I", str(outdir), str(cfile), "-o", str(binary)],
                        capture_output=True, text=True, env={**os.environ, "SDKROOT": _SDK})
    if cc.returncode != 0:
        out.update(status="not compiled", detail=cc.stderr.strip().splitlines()[-1][:160])
        return out
    fuse = FUSE.search(row["file"]) if row["id"] == "counter_scalability" else None
    length = int(fuse.group(1)) + 8 if fuse else RANDOM_LEN
    nseq = 400 if fuse else (60000 if term else RANDOM_SEQS)
    searches, found = [], None
    try:
        if not fuse:
            r = parse_result(run_bin(binary, [0, MAX_DEPTH, EXH_BITS, 0, 0, int(term), ints], 300))
            searches.append(("exhaustive", r))
            if r["found"]:
                found = r
        if not found:
            for k, pchg in enumerate((1, 2, 4)):
                r = parse_result(run_bin(binary, [1, length, nseq // 3, 7 + k, pchg, int(term), ints], 600))
                searches.append((f"random/p{pchg}", r))
                if r["found"]:
                    found = r
                    break
        if not found and not fuse:
            for length2, n2, pchg in ((300, 30000, 3), (1100, 3000, 4)):
                r = parse_result(run_bin(binary, [1, length2, n2, 31, pchg, int(term), ints], 600))
                searches.append((f"random/long/L{length2}", r))
                if r["found"]:
                    found = r
                    break
    except subprocess.TimeoutExpired:
        out.update(status="timeout", detail="search exceeded the time limit")
        return out
    expected_viol = row["exp"] == "VIOLATION"
    if found:
        out["status"] = "violation found"
        out["agrees"] = "yes" if expected_viol else "NO (contradiction)"
        seq = found["seq"]
        out["property"], out["fail_scan"], out["seq_len"] = found["prop"], int(found["scan"]) + 1, len(seq)
        shown = seq if len(seq) <= 12 else seq[:6] + [["..."]] + seq[-5:]
        out["sequence"] = "; ".join("scan %s: %s" % (i + 1 if s != ["..."] else "...",
                                                      ", ".join(f"{n}={v}" for n, v in zip(names, s)) if s != ["..."] else "")
                                    for i, s in enumerate(shown)) if len(seq) <= 12 else \
            "(%d scans) first: " % len(seq) + "; ".join(", ".join(f"{n}={v}" for n, v in zip(names, s)) for s in seq[:4]) \
            + " ... last: " + "; ".join(", ".join(f"{n}={v}" for n, v in zip(names, s)) for s in seq[-3:])
    else:
        out["status"] = "none found"
        out["agrees"] = "yes (bounded)" if not expected_viol else "NO (not reproduced)"
    out["search"] = "; ".join(f"{k}: " + ("skipped" if r.get("skipped") else f"depth {r.get('depth')}, {r.get('count')} sequences")
                              for k, r in searches)
    return out


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--sample", action="store_true")
    g.add_argument("--all", action="store_true")
    ap.add_argument("--out", default="results.csv")
    ap.add_argument("--only")
    args = ap.parse_args()
    variants = [r for r in csv.DictReader(open(SUITE / "evidence/variants_302.csv", encoding="utf-8")) if r["core_suite"] == "yes"]
    if args.sample or not args.all:
        sample = {(r["benchmark"], r["variant"]) for r in csv.DictReader(open(SUITE / "evidence/expert_audit/sample.csv", encoding="utf-8"))}
        variants = [r for r in variants if (r["id"], r["file"]) in sample]
    if args.only:
        variants = [r for r in variants if r["id"] == args.only]
    cols = ["id", "file", "expected", "status", "agrees", "property", "fail_scan", "seq_len", "sequence", "search", "detail"]
    with open(args.out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for row in variants:
            with tempfile.TemporaryDirectory() as tmp:
                res = replay(row, pathlib.Path(tmp))
            w.writerow({c: res.get(c, "") for c in cols})
            f.flush()
            print(f"{res['id']:34} {res['file']:28} {res['expected']:9} {res.get('status'):16} {res.get('agrees', '')}", flush=True)


if __name__ == "__main__":
    main()
