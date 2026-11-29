#!/usr/bin/env python3
"""Summarize results_all.csv into REPORT.md and confirmed_counterexamples.csv."""
import collections, csv, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.environ.get("SUITE", os.path.abspath(os.path.join(HERE, "..", "..")))
val = set(json.load(open(S + "/evidence/validated.json")))
meta = {(r["id"], r["file"]): r for r in csv.DictReader(open(S + "/evidence/variants_302.csv")) if r["core_suite"] == "yes"}
sample = {(r["benchmark"], r["variant"]): r["stratum"] for r in csv.DictReader(open(S + "/evidence/expert_audit/sample.csv"))}
rows = list(csv.DictReader(open(os.path.join(HERE, "results_all.csv"))))


def outcome(r):
    if r["status"] == "violation found" and r["expected"] == "VIOLATION":
        return "violation reproduced"
    if r["status"] == "none found" and r["expected"] == "SAFE":
        return "no counterexample found"
    if r["agrees"].startswith("NO"):
        return "contradiction" if r["expected"] == "SAFE" else "violation not reproduced"
    return "not replayed: " + r["status"]


def tally(sel):
    c = collections.Counter(outcome(r) for r in sel)
    order = ["violation reproduced", "no counterexample found", "violation not reproduced", "contradiction"]
    keys = order + sorted(k for k in c if k.startswith("not replayed"))
    return c, keys


def table(groups):
    allkeys = ["violation reproduced", "no counterexample found", "violation not reproduced", "contradiction",
               "not replayed: no assertion", "not replayed: not built", "not replayed: timeout"]
    out = ["| Group | Variants | " + " | ".join(allkeys) + " |", "|---|---|" + "---|" * len(allkeys)]
    for name, sel in groups:
        c, _ = tally(sel)
        out.append(f"| {name} | {len(sel)} | " + " | ".join(str(c.get(k, 0)) for k in allkeys) + " |")
    return "\n".join(out)


groups = [("All variants", rows),
          ("Validated benchmarks", [r for r in rows if r["id"] in val]),
          ("Candidate benchmarks", [r for r in rows if r["id"] not in val])]
for lang in sorted({m["lang"] for m in meta.values()}):
    groups.append((f"Language {lang}", [r for r in rows if meta[(r['id'], r['file'])]["lang"] == lang]))
groups.append(("Expert-audit sample (47)", [r for r in rows if (r["id"], r["file"]) in sample]))
for st in sorted(set(sample.values())):
    groups.append((f"Sample stratum: {st.split(' (')[0]}", [r for r in rows if sample.get((r["id"], r["file"])) == st]))

conf = [r for r in rows if outcome(r) == "violation reproduced"]
with open(os.path.join(HERE, "confirmed_counterexamples.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["benchmark", "variant", "property", "failing_scan", "sequence_length", "input_sequence"])
    for r in conf:
        w.writerow([r["id"], r["file"], r["property"], r["fail_scan"], r["seq_len"], r["sequence"]])

bad = [r for r in rows if outcome(r) in ("contradiction", "violation not reproduced")]
nr = collections.defaultdict(list)
for r in rows:
    if outcome(r).startswith("not replayed"):
        nr[(outcome(r), r["detail"][:70])].append(f"{r['id']}/{r['file']}")


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True).stdout.strip().splitlines()[0]


md = [f"""# Independent replay of the expected verdicts

Executes every program of the suite, without ESBMC, and checks the expected verdict by running it.

## Method
- Each program is compiled to C by Beremiz and MatIEC (the suite's own C route up to the harness; textual ladder is first converted to PLCopen XML by `tools/ld_text_to_xml.py`) and compiled with the host C compiler.
- A replay harness runs the real IEC function blocks of the MatIEC library with a **fixed scan time of 10 ms**, drives the inputs, and checks the properties after every scan. A property of kind `termination` fails when a scan does not end within 2 s.
- **Expected VIOLATION:** the replay should find an input sequence that makes a property fail (a counterexample, replayed).
  **Expected SAFE:** the replay should find none. This is testing, not a proof: the evidence is bounded.
- Search per variant: (1) exhaustive over all boolean input sequences up to a depth that keeps the count near 2^22; (2) random sequences with three input-change rates, length 40;
  (3) random sequences of length 300 and 1100. Integer and real inputs are drawn from a pool of the program's own constants, their sums and differences, and fixed extremes. The two counter-fuse families use sequences as long as their threshold.
- Environment: MatIEC {sh(['git','-C',os.path.expanduser('~/plc-tools/matiec'),'rev-parse','--short','HEAD'])}, Beremiz {sh(['git','-C',os.path.expanduser('~/plc-tools/beremiz'),'rev-parse','--short','HEAD'])}, {sh(['gcc','--version'])}. Compiled with `-O2 -fno-finite-loops`.

## Results
{table(groups)}

Of the {sum(1 for r in rows if r['expected']=='VIOLATION')} variants with an expected violation, {len(conf)} are reproduced by an independent execution that finds a failing input sequence; the sequences are in `confirmed_counterexamples.csv`.
Of the {sum(1 for r in rows if r['expected']=='SAFE')} variants with an expected safe verdict, {sum(1 for r in rows if outcome(r)=='no counterexample found')} survive the search with no counterexample.

### Differences to examine
""" + ("\n".join(f"- **{r['id']}/{r['file']}** (expected {r['expected']}): {outcome(r)}. Property {r['property']}, failing scan {r['fail_scan']}. Sequence: {r['sequence'][:300]}" for r in bad) or "none") + """

### Not replayed
""" + "\n".join(f"- {len(v)} variants, {k[0]} ({k[1]}): {', '.join(v[:6])}{' ...' if len(v) > 6 else ''}" for k, v in sorted(nr.items(), key=lambda x: -len(x[1])))]
open(os.path.join(HERE, "REPORT_body.md"), "w", encoding="utf-8").write("\n".join(md))
print("\n".join(md))
