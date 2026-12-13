#!/usr/bin/env python3
"""Emit the evidence tables of the paper from evidence/release_variants.csv.

    python3 evidence/release_evidence.py [--subset core]    writes evidence/release_evidence.json and .tex

--subset core restricts the rows to the 186 variants of release v1.5.9, which lets the output be compared with
the tables of the submitted manuscript. Without it the tables cover every variant of the checkout.
"""
import argparse
import csv
import glob
import json
import os
from collections import Counter

import yaml
from release_tables import LANG_ORDER, LANG_LABEL, load

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ROW_END = r"\\"
CLASSES = [("third-party", "Third-party"), ("authored micro", "Authored micro"),
           ("authored domain", "Authored domain"), ("authored composed", "Authored composed")]


def variants(subset):
    cls = {b["id"]: b["cls"] for b in load()}
    rows = []
    for r in csv.DictReader(open(os.path.join(HERE, "release_variants.csv"))):
        if subset == "core" and r["core"] != "1":
            continue
        r["cls"] = cls[r["id"]]
        r["route_agreed"] = r["status"] == "route-agreed"
        for k in ("c_route", "nusmv", "plcverif", "independent", "any_second"):
            r[k] = int(r[k])
        rows.append(r)
    return rows


def state84(r):
    s = r["esbmc84"]
    if s == "-/-":
        return "not attempted"
    if s.endswith("/fail"):
        return "gate failed"
    return {"agree": "agrees", "wrong": "disagrees", "unknown/pass": "unknown", "h1_violated/pass": "h1"}[s]


def state86(r):
    return {"-": "not attempted", "error": "gate failed", "unknown": "unknown", "h1_violated": "h1",
            "agree": "agrees"}[r["esbmc86"]]


def funnel(rows, state):
    c = Counter(state(r) for r in rows)
    agrees = [r for r in rows if state(r) == "agrees"]
    attempted = len(rows) - c["not attempted"]
    return dict(variants=len(rows), not_attempted=c["not attempted"], attempted=attempted,
                gate_failed=c["gate failed"], gate_passed=attempted - c["gate failed"], unknown=c["unknown"],
                disagrees=c["disagrees"], h1=c["h1"], agrees=c["agrees"],
                also_nusmv=sum(r["nusmv"] for r in agrees),
                also_either=sum(1 for r in agrees if r["nusmv"] or r["plcverif"]))


def levels(rows):
    methods = ["expert", "fault-injection", "cross-tool-consensus"]
    table = {lv: Counter(r["method"] for r in rows if r["level"] == lv) for lv in ("E1", "E2", "E3", "E4", "E5")}
    return [(lv, [table[lv][m] for m in methods], sum(table[lv].values())) for lv in table]


def rate(rows, state):
    attempted = [r for r in rows if state(r) != "not attempted"]
    return sum(state(r) == "agrees" for r in attempted), len(attempted)


def by_group(rows):
    def line(label, sub):
        return dict(label=label, variants=len(sub), tried=sum(state86(r) != "not attempted" for r in sub),
                    e84=sum(state84(r) == "agrees" for r in sub), e86=sum(state86(r) == "agrees" for r in sub),
                    nusmv=sum(r["nusmv"] for r in sub), plcverif=sum(r["plcverif"] for r in sub),
                    any=sum(r["any_second"] for r in sub))
    out = [line(LANG_LABEL[lang], [r for r in rows if r["lang"] == lang]) for lang in LANG_ORDER
           if any(r["lang"] == lang for r in rows)]
    out += [line(label, [r for r in rows if r["cls"] == cls]) for cls, label in CLASSES
            if any(r["cls"] == cls for r in rows)]
    out += [line("Route-agreed benchmarks", [r for r in rows if r["route_agreed"]]),
            line("Candidate benchmarks", [r for r in rows if not r["route_agreed"]]), line("All variants", rows)]
    return out


def accounting(rows, benchmarks):
    ra = [r for r in rows if r["route_agreed"]]
    return [("Suite", benchmarks, len(rows)),
            ("Route-agreed", len({r["id"] for r in ra}), len(ra)),
            ("Attempted by ESBMC (ladder route)", None, sum(state86(r) != "not attempted" for r in rows)),
            ("Conclusive and agrees, ESBMC 8.4", None, sum(state84(r) == "agrees" for r in rows)),
            ("Conclusive and agrees, ESBMC 8.6", None, sum(state86(r) == "agrees" for r in rows)),
            ("Confirmed by NuSMV, PLCverif, or the C route", None, sum(r["any_second"] for r in rows)),
            ("Confirmed by NuSMV or PLCverif", None, sum(r["independent"] for r in rows))]


def method_split(rows):
    names = [("expert", "Expert / by-construction", "property holds (or fails) by design"),
             ("fault-injection", "Fault injection", "mutant of a safe base with a documented defect"),
             ("cross-tool-consensus", "Cross-tool consensus", r"$\geq$2 tools agree, plus manual audit")]
    return [(label, basis, len([r for r in rows if r["method"] == m]),
             len([r for r in rows if r["method"] == m and r["route_agreed"]]),
             len([r for r in rows if r["method"] == m and not r["route_agreed"]])) for m, label, basis in names]


def property_kinds(ids):
    kinds = Counter()
    files = 0
    for path in glob.glob(os.path.join(ROOT, "benchmarks", "*", "*", "benchmark.yml")):
        d = yaml.safe_load(open(path))
        if d["id"] not in ids:
            continue
        files += 1
        props = os.path.join(os.path.dirname(path), d["properties_file"])
        kinds.update(p["kind"] for p in yaml.safe_load(open(props))["properties"])
    return files, sum(kinds.values()), dict(kinds)


def tex_groundtruth(rows):
    lines = [r"\begin{tabular}{@{}lrrrp{34mm}@{}}", r"\toprule",
             " & ".join(r"\textbf{%s}" % h for h in ["Method", "All", "Route-agreed", "Candidate", "Basis of the verdict"]) + ROW_END,
             r"\midrule"]
    for label, basis, a, ra, c in method_split(rows):
        lines.append(f"{label} & {a} & {ra} & {c} & {basis}" + ROW_END)
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def tex_funnel(rows):
    cols = [("Route-agreed", [r for r in rows if r["route_agreed"]]), ("All variants", rows),
            ("Independent", [r for r in rows if r["independent"]])]
    f = {name: (funnel(sub, state84), funnel(sub, state86)) for name, sub in cols}
    spec = [("Variants", "variants"), ("Not attempted (\\gls{st}, \\gls{il})", "not_attempted"), ("Attempted", "attempted"),
            ("\\quad Rejected or gate failed", "gate_failed"), ("\\quad Gate passed", "gate_passed"),
            ("\\qquad \\textsc{unknown}", "unknown"), ("\\qquad Conclusive, disagrees", "disagrees"),
            ("\\qquad Conclusive, \\textsc{safe} under H1", "h1"), ("\\qquad \\textbf{Conclusive, agrees}", "agrees"),
            ("\\quad \\; also by NuSMV", "also_nusmv"), ("\\quad \\; also by PLCverif or NuSMV", "also_either")]
    head1 = " & ".join(["", *[r"\multicolumn{2}{c}{\textbf{%s (%d)}}" % (n, len(s)) for n, s in cols]])
    head2 = " & ".join([""] + [r"\textbf{8.4.0} & \textbf{8.6.0}"] * 3)
    lines = [r"\begin{tabular}{@{}lrrrrrr@{}}", r"\toprule", head1 + ROW_END,
             r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(l){6-7}", head2 + ROW_END, r"\midrule"]
    for label, key in spec:
        cells = []
        for name, _ in cols:
            for build in (0, 1):
                v = f[name][build][key]
                cells.append("--" if name == "Independent" and key.startswith("also") else str(v))
        lines.append(label + " & " + " & ".join(cells) + ROW_END)
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def tex_levels(rows):
    lines = [r"\begin{tabular}{@{}lrrrr@{}}", r"\toprule",
             " & ".join(r"\textbf{%s}" % h for h in ["Level", "Expert", "Fault injection", "Consensus", "All"]) + ROW_END,
             r"\midrule"]
    total = [0, 0, 0, 0]
    for lv, cells, n in levels(rows):
        lines.append(" & ".join([lv, *map(str, cells), str(n)]) + ROW_END)
        total = [a + b for a, b in zip(total, [*cells, n])]
    lines += [r"\midrule", " & ".join([r"\textbf{All}", *[r"\textbf{%d}" % t for t in total]]) + ROW_END,
              r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def tex_by_group(rows):
    lines = [r"\begin{tabular}{@{}lrrrrrrr@{}}", r"\toprule",
             " & ".join(r"\textbf{%s}" % h for h in ["Group", "Var.", "Tried", "8.4", "8.6", "NuSMV", "PLCverif", "Any"]) + ROW_END,
             r"\midrule"]
    groups = by_group(rows)
    breaks = {len([g for g in groups if g["label"] in set(LANG_LABEL.values())]),
              len([g for g in groups if g["label"] in set(LANG_LABEL.values())]) + len([c for c in CLASSES if any(r["cls"] == c[0] for r in rows)]),
              len(groups) - 1}
    for i, g in enumerate(groups):
        if i in breaks:
            lines.append(r"\midrule")
        cells = [g["label"], g["variants"], g["tried"], g["e84"], g["e86"], g["nusmv"], g["plcverif"], g["any"]]
        if i == len(groups) - 1:
            cells = [r"\textbf{%s}" % c for c in cells]
        lines.append(" & ".join(str(c) for c in cells) + ROW_END)
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def tex_toolrates(rows):
    def cell(num, den):
        return f"{num}/{den} ({round(100 * num / den)}\\%)" if den else "0/0"
    subsets = [("Route-agreed", [r for r in rows if r["route_agreed"]]),
               ("Candidate", [r for r in rows if not r["route_agreed"]])]
    lines = [r"\begin{tabular}{@{}lrllll@{}}", r"\toprule",
             " & ".join(r"\textbf{%s}" % h for h in ["Subset", "Var.", "ESBMC 8.4", "ESBMC 8.6", "NuSMV", "PLCverif"]) + ROW_END,
             r"\midrule"]

    def row(label, sub, bold=False):
        n = sum(r["nusmv"] for r in sub)
        p = sum(r["plcverif"] for r in sub)
        cells = [label, str(len(sub)), cell(*rate(sub, state84)), cell(*rate(sub, state86)), cell(n, n), cell(p, p)]
        return " & ".join((r"\textbf{%s}" % c) if bold else c for c in cells) + ROW_END
    for label, sub in subsets:
        lines.append(row(label, sub))
    lines += [r"\midrule", row("All variants", rows, bold=True), r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def tex_valevidence(rows):
    lines = [r"\begin{tabular}{@{}lrrrrrr@{}}", r"\toprule",
             " & ".join(r"\textbf{%s}" % h for h in ["Class", "Var.", "8.6", "Both", "Any 2nd", "None", "Bench.\\ on both"]) + ROW_END,
             r"\midrule"]
    for label, sub in (("Route-agreed", [r for r in rows if r["route_agreed"]]),
                       ("Candidate", [r for r in rows if not r["route_agreed"]])):
        both = [r for r in sub if state86(r) == "agrees" and r["c_route"]]
        ids = len({r["id"] for r in sub})
        cells = [label, len(sub), sum(state86(r) == "agrees" for r in sub), len(both), sum(r["any_second"] for r in sub),
                 sum(not r["any_second"] for r in sub), f"{len({r['id'] for r in both})} of {ids}"]
        lines.append(" & ".join(str(c) for c in cells) + ROW_END)
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def tex_accounting(rows, benchmarks):
    lines = [r"\begin{tabular}{@{}lrr@{}}", r"\toprule",
             " & ".join(r"\textbf{%s}" % h for h in ["Stage", "Benchmarks", "Variants"]) + ROW_END, r"\midrule"]
    for i, (label, b, v) in enumerate(accounting(rows, benchmarks)):
        prefix = "" if i == 0 else r"\quad "
        lines.append(f"{prefix}{label} & {'--' if b is None else b} & {v}" + ROW_END)
    lines += [r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", choices=["core"])
    args = ap.parse_args()
    rows = variants(args.subset)
    benchmarks = len({r["id"] for r in rows})
    result = dict(benchmarks=benchmarks, variants=len(rows), accounting=accounting(rows, benchmarks),
                  funnel={"8.4": funnel(rows, state84), "8.6": funnel(rows, state86)}, levels=levels(rows),
                  by_group=by_group(rows))
    files, total, kinds = property_kinds({r["id"] for r in rows})
    result.update(verdicts=dict(Counter(r["exp"] for r in rows)), property_files=files, properties=total, kinds=kinds,
                  methods=method_split(rows))
    json.dump(result, open(os.path.join(HERE, "release_evidence.json"), "w"), indent=1)
    parts = [("accounting", tex_accounting(rows, benchmarks)), ("funnel", tex_funnel(rows)),
             ("evidence levels", tex_levels(rows)), ("tool rates", tex_toolrates(rows)), ("by group", tex_by_group(rows)), ("method", tex_groundtruth(rows)),
             ("evidence per class", tex_valevidence(rows))]
    text = "\n\n".join(f"% {name}\n{body}" for name, body in parts) + "\n"
    open(os.path.join(HERE, "release_evidence.tex"), "w").write(text)
    print(text)


if __name__ == "__main__":
    main()
