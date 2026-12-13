#!/usr/bin/env python3
"""Merge the scaling TSVs, then write the per-task table and the scaling figure.

Outputs (next to this script, or under OUT):
  scaling_tasks.tsv   one row per task and tool, with a correct/incorrect flag
  scaling_table.tex   per-task supplement table (longtable)
  scaling_figure.pdf  time against N, one panel per family
"""
import csv
import os
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT", HERE)
LIMIT = 120.0
TOOLS = ["esbmc86_ladder", "esbmc86_c_route", "nusmv", "plcverif"]
LABEL = {"esbmc86_ladder": "ESBMC ladder", "esbmc86_c_route": "ESBMC C route",
         "nusmv": "NuSMV", "plcverif": "PLCverif"}
COLOR = {"esbmc86_ladder": "#0072B2", "esbmc86_c_route": "#56B4E9",
         "nusmv": "#D55E00", "plcverif": "#009E73"}
FAMILIES = ["bays", "priority", "pipeline", "sequence", "delay", "twin"]
EXPECTED = {"clean": "SAFE", "bomb": "VIOLATION"}

ESBMC_DELAY_K110 = {
    (16, "bomb"): ("VIOLATION", 10.2, "k=26"),
    (32, "bomb"): ("timeout", 120.0, "k cap 110"),
    (64, "bomb"): ("timeout", 120.0, "k cap 110"),
}


def read(name):
    with open(os.path.join(HERE, name), newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def merged():
    rows = read("scaling_2026-12-13.tsv")
    twin = read("scaling_twin_2026-12-13.tsv")
    delay_nusmv = {(int(r["N"]), r["variant"]): r
                   for r in read("scale_delay_nusmv_2026-12-13.tsv")}
    out = []
    for r in rows + twin:
        key = (int(r["N"]), r["variant"])
        if r["family"] == "delay" and r["tool"] == "nusmv" and key in delay_nusmv:
            d = delay_nusmv[key]
            r = dict(r, verdict=d["verdict"], time_s=d["time_s"], note=d["note"])
        if (r["family"] == "delay" and r["tool"] == "esbmc86_ladder"
                and key in ESBMC_DELAY_K110):
            v, t, n = ESBMC_DELAY_K110[key]
            r = dict(r, verdict=v, time_s=str(t), note=n)
        r["N"] = int(r["N"])
        r["time_s"] = float(r["time_s"])
        r["expected"] = EXPECTED[r["variant"]]
        r["correct"] = r["verdict"] == r["expected"]
        out.append(r)
    return out


def write_tasks(rows):
    cols = ["family", "N", "variant", "expected", "tool", "verdict", "correct", "time_s", "note"]
    ordered = sorted(rows, key=lambda r: (FAMILIES.index(r["family"]), r["N"],
                                          r["variant"], TOOLS.index(r["tool"])))
    with open(os.path.join(OUT, "scaling_tasks.tsv"), "w", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(cols)
        for r in ordered:
            w.writerow([r[c] for c in cols])


def cell(r):
    if r["verdict"] in ("timeout", "unknown", "error"):
        return r["verdict"]
    word = r["verdict"] if r["correct"] else f"wrong {r['verdict']}"
    return f"{word}, {r['time_s']:.1f}"


def write_table(rows):
    by = defaultdict(dict)
    elems = {}
    for r in rows:
        by[(r["family"], r["N"], r["variant"])][r["tool"]] = r
        elems[(r["family"], r["N"], r["variant"])] = r.get("elements", "")
    keys = sorted(by, key=lambda k: (FAMILIES.index(k[0]), k[1], k[2]))
    lines = [
        r"\begin{longtable}{llrlllll}",
        r"\caption{Per-task results of the scaling series. Each cell gives the verdict and the "
        r"time in seconds. \texttt{wrong} marks a verdict that differs from the expected one. "
        r"The limit is 120\,s for the model-checking phase; PLCverif times include model loading.}"
        r"\label{tab:scaling-tasks}\\",
        r"\toprule",
        r"Family & Variant & $N$ & Elements & ESBMC ladder & ESBMC C route & NuSMV & PLCverif\\",
        r"\midrule\endfirsthead",
        r"\toprule",
        r"Family & Variant & $N$ & Elements & ESBMC ladder & ESBMC C route & NuSMV & PLCverif\\",
        r"\midrule\endhead",
    ]
    for k in keys:
        cells = [cell(by[k][t]) if t in by[k] else "" for t in TOOLS]
        lines.append(f"{k[0]} & {k[2]} & {k[1]} & {elems[k]} & " + " & ".join(cells) + r"\\")
    lines += [r"\bottomrule", r"\end{longtable}"]
    with open(os.path.join(OUT, "scaling_table.tex"), "w") as f:
        f.write("\n".join(lines) + "\n")


def plot(rows):
    plt.rcParams.update({"font.size": 8, "axes.spines.top": False, "axes.spines.right": False,
                         "pdf.fonttype": 42})
    fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.4), sharey=True)
    for ax, fam in zip(axes.flat, FAMILIES):
        for tool in TOOLS:
            for variant, style in (("clean", "-"), ("bomb", "--")):
                pts = sorted((r for r in rows if r["family"] == fam and r["tool"] == tool
                              and r["variant"] == variant and r["N"] >= 4), key=lambda r: r["N"])
                if not pts:
                    continue
                xs = [r["N"] for r in pts]
                ys = [max(r["time_s"], 0.05) for r in pts]
                ax.plot(xs, ys, style, color=COLOR[tool], lw=1.0, alpha=0.9)
                for r, x, y in zip(pts, xs, ys):
                    if r["correct"]:
                        ax.plot(x, y, "o", color=COLOR[tool], ms=3.5)
                    elif r["verdict"] in ("timeout", "unknown", "error"):
                        ax.plot(x, min(y, LIMIT) if r["verdict"] == "timeout" else y, "x",
                                color=COLOR[tool], ms=4.5, mew=1.2)
                    else:
                        ax.plot(x, y, "s", mfc="white", color=COLOR[tool], ms=4.5, mew=1.2)
        ax.axhline(LIMIT, color="0.6", lw=0.6, ls=":")
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_xticks([4, 8, 16, 32, 64])
        ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        ax.minorticks_off()
        ax.set_title(fam, fontsize=8.5, loc="left")
        ax.grid(alpha=0.2, lw=0.4)
    for ax in axes[1]:
        ax.set_xlabel("N")
    for ax in axes[:, 0]:
        ax.set_ylabel("time (s)")
    handles = [Line2D([], [], color=COLOR[t], lw=1.4, label=LABEL[t]) for t in TOOLS]
    handles += [
        Line2D([], [], color="0.3", ls="-", label="clean variant"),
        Line2D([], [], color="0.3", ls="--", label="bomb variant"),
        Line2D([], [], color="0.3", marker="o", ls="", ms=3.5, label="expected verdict"),
        Line2D([], [], color="0.3", marker="x", ls="", ms=4.5, mew=1.2, label="unknown or timeout"),
        Line2D([], [], color="0.3", marker="s", mfc="white", ls="", ms=4.5, mew=1.2,
               label="wrong verdict"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=5, frameon=False, fontsize=7.5)
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    fig.savefig(os.path.join(OUT, "scaling_figure.pdf"))


if __name__ == "__main__":
    data = merged()
    write_tasks(data)
    write_table(data)
    plot(data)
    wrong = [r for r in data if not r["correct"] and r["verdict"] in ("SAFE", "VIOLATION")]
    print(len(data), "rows;", len(wrong), "wrong verdicts")
