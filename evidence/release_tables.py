#!/usr/bin/env python3
"""Emit the composition and provenance tables of the paper from the descriptors.

    python3 evidence/release_tables.py [--release v1.6.1]   writes evidence/release_tables.json and prints both tables

Without --release the tables cover every benchmark of the checkout. With --release v1.6.1 the set is the core
suite plus the 25 structured-text benchmarks of release v1.6.0, which lets the output be checked against the
tables of the submitted manuscript.
"""
import argparse
import glob
import json
import os
import re
import statistics
from collections import Counter

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, "evidence")
LANG_ORDER = ["LD-graphical", "LD-textual", "ST", "FBD", "SFC", "IL"]
LANG_LABEL = {"LD-graphical": r"\gls{ld} (graphical)", "LD-textual": r"\gls{ld} (textual)", "ST": r"\gls{st}",
              "FBD": r"\gls{fbd}", "SFC": r"\gls{sfc}", "IL": r"\gls{il}"}
DOMAIN_LABEL = {"building_automation": "building automation", "manufacturing": "manufacturing",
                "water_treatment": "water treatment", "motor_control": "motor control", "packaging": "packaging",
                "chemical_batch": "chemical batch", "hvac": "HVAC", "power_substation": "power substation",
                "elevator": "elevator", "traffic": "traffic"}
BLOCK = re.compile(r"^(?:TON|TOF|TP|CTU|CTD|CTUD|R_TRIG|F_TRIG|SR|RS)\(", re.M)
CONTACT = re.compile(r"\bXI[CO]\(")
COIL = re.compile(r"\bOT[ELU]\(")


def textual_size(path):
    text = open(path, encoding="utf-8").read()
    return len(COIL.findall(text)), len(CONTACT.findall(text))


def st_size(path):
    text = re.sub(r"\(\*.*?\*\)|//[^\n]*", "", open(path, encoding="utf-8").read(), flags=re.S)
    body = re.sub(r"\bVAR\w*\b.*?\bEND_VAR\b", "", text, flags=re.S)
    starts = r"(?:^|;|\bTHEN\b|\bELSE\b|\bDO\b|\bOF\b|:)"
    return len(re.findall(starts + r"\s*[\w.\[\]]+\s*:=", body)), None


def load():
    structural = {r["id"]: r for r in json.load(open(os.path.join(HERE, "structural.json")))}
    out = []
    for path in sorted(glob.glob(os.path.join(ROOT, "benchmarks", "*", "*", "benchmark.yml"))):
        d = yaml.safe_load(open(path))
        folder = os.path.dirname(path)
        first = os.path.join(folder, d["variants"][0]["file"])
        origin = d["source"]["origin"]
        known = structural.get(d["id"])
        blocks = known["blocks"] if known else len(BLOCK.findall(open(first, encoding="utf-8").read())) if d["language"] == "LD-textual" else 0
        if d["language"] == "ST":
            coils, contacts = st_size(first)
        elif known:
            coils, contacts = known["coils"], known["cont"] if d["language"].startswith("LD") else None
        else:
            coils, contacts = textual_size(first)
        if known:
            cls = "authored domain" if origin == "ppu" else known["cls"]
        else:
            cls = "authored composed" if origin == "authored" else "third-party"
        out.append(dict(id=d["id"], domain=d["domain"], lang=d["language"], origin=origin, cls=cls,
                        difficulty=d.get("difficulty"), variants=len(d["variants"]),
                        route_agreed=d.get("validation_status") == "route-agreed", coils=coils, contacts=contacts, blocks=blocks))
    return out


def in_release(b, release):
    return release is None or b["cls"] != "authored composed"


def median_range(values):
    values = [v for v in values if v is not None]
    if not values:
        return "---"
    return f"{statistics.median(values):g} [{min(values)}--{max(values)}]"


def composition(rows):
    lang = Counter(b["lang"] for b in rows)
    lang_var = Counter()
    for b in rows:
        lang_var[b["lang"]] += b["variants"]
    dom = Counter(b["domain"] for b in rows)
    diff = Counter(b["difficulty"] for b in rows)
    return dict(
        languages=[(LANG_LABEL[l], lang[l], lang_var[l]) for l in LANG_ORDER if lang[l]],
        domains=[(DOMAIN_LABEL.get(k, k), v) for k, v in dom.most_common()],
        difficulty=[(k, diff[k]) for k in ("easy", "medium", "hard", "challenge") if diff[k]],
        benchmarks=len(rows), variants=sum(b["variants"] for b in rows))


def provenance(rows):
    out = []
    for cls in ("third-party", "authored micro", "authored domain", "authored composed"):
        sub = [b for b in rows if b["cls"] == cls]
        if not sub:
            continue
        ladder = [b for b in sub if b["lang"].startswith("LD")]
        out.append(dict(cls=cls, benchmarks=len(sub), variants=sum(b["variants"] for b in sub),
                        route_agreed=sum(b["route_agreed"] for b in sub),
                        size=median_range([b["coils"] for b in sub]),
                        contacts=median_range([b["contacts"] for b in ladder])))
    return out


ROW_END = r"\\"


def latex_composition(c):
    langs, doms, diff = c["languages"], c["domains"], c["difficulty"]
    rules = r"\cmidrule(r){1-3}\cmidrule(lr){4-5}\cmidrule(l){6-7}"
    head = " & ".join(r"\textbf{%s}" % h for h in
                      ["Language", "Bench.", "Var.", "Application area", "Bench.", "Difficulty", "Bench."])
    lines = [r"\begin{tabular}{@{}lrr@{\hspace{1.1em}}lr@{\hspace{1.1em}}lr@{}}", r"\toprule", head + ROW_END, rules]
    for i in range(max(len(langs), len(doms), len(diff))):
        cells = list(langs[i]) if i < len(langs) else ["", "", ""]
        cells += list(doms[i]) if i < len(doms) else ["", ""]
        cells += list(diff[i]) if i < len(diff) else ["", ""]
        lines.append(" & ".join(str(x) for x in cells) + ROW_END)
    n = c["benchmarks"]
    total = [r"\textbf{Total}", r"\textbf{%d}" % n, r"\textbf{%d}" % c["variants"], r"\textbf{Total}", r"\textbf{%d}" % n,
             r"\textbf{Total}", r"\textbf{%d}" % n]
    lines += [rules, " & ".join(total) + ROW_END, r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def latex_provenance(rows):
    names = {"third-party": "Third-party", "authored micro": "Authored micro", "authored domain": "Authored domain",
             "authored composed": "Authored composed"}
    head = " & ".join(r"\textbf{%s}" % h for h in ["Class", "Bench.", "Var.", "Route-agreed", "Coils / assign.", "Contacts"])
    lines = [r"\begin{tabular}{@{}lrrrcc@{}}", r"\toprule", head + ROW_END, r"\midrule"]
    for r in rows:
        lines.append(" & ".join([names[r["cls"]], str(r["benchmarks"]), str(r["variants"]), str(r["route_agreed"]),
                                 r["size"], r["contacts"]]) + ROW_END)
    total = [r"\textbf{Total}"] + [r"\textbf{%d}" % sum(r[k] for r in rows) for k in ("benchmarks", "variants", "route_agreed")]
    lines += [r"\midrule", " & ".join(total) + r" & & " + ROW_END, r"\bottomrule", r"\end{tabular}"]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", choices=["v1.6.1"])
    args = ap.parse_args()
    rows = [b for b in load() if in_release(b, args.release)]
    result = dict(composition=composition(rows), provenance=provenance(rows))
    with open(os.path.join(HERE, "release_tables.json"), "w") as f:
        json.dump(result, f, indent=1)
    with open(os.path.join(HERE, "release_tables.tex"), "w") as f:
        f.write("% composition\n" + latex_composition(result["composition"]) + "\n\n% provenance\n"
                + latex_provenance(result["provenance"]) + "\n")
    print(open(os.path.join(HERE, "release_tables.tex")).read())


if __name__ == "__main__":
    main()
