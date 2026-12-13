#!/usr/bin/env python3
"""Replay a witness for a scale_delay bomb in a scan simulator, with no verifier involved.

    python3 evidence/replay_delay.py DIR     (DIR holds bomb.ld and props.yaml)

Rungs run in file order; a contact reads the current value of any coil written earlier in the scan and the previous
scan's value otherwise. A TON with preset P reports Q on the scan after P consecutive scans of IN (the model
checked against ESBMC's fault depths 11, 14, 17 on scale_delay_6, _8, _10). The input script holds Start for the
whole run and raises Stop once the faulted motor is on.
"""
import re
import sys
import yaml


def parse(path):
    prog = []
    for line in open(path):
        line = line.split("//")[0].strip()
        m = re.match(r"OTE\((\w+)\)\s*:=\s*(.+?)\s*;", line)
        t = re.match(r"TON\((\w+),\s*(\d+),\s*(.+?)\)\s*;", line)
        if m:
            prog.append(("coil", m.group(1), m.group(2)))
        elif t:
            prog.append(("ton", t.group(1), int(t.group(2)), t.group(3)))
    return prog


def ev(expr, env):
    py = re.sub(r"XIC\((\w+)\)", r"env['\1']", expr)
    py = re.sub(r"XIO\((\w+)\)", r"(not env['\1'])", py)
    return bool(eval(py.replace("*", " and ").replace("+", " or "), {"env": env}))


def run(prog, props, limit=400):
    env = {v: False for p in prog for v in re.findall(r"\w+", p[1])}
    acc = {p[1]: 0 for p in prog if p[0] == "ton"}
    names = {w for p in prog for w in re.findall(r"[A-Za-z_]\w*", " ".join(map(str, p[1:]))) if w not in ("XIC", "XIO")}
    env = {n: False for n in names}
    checks = [(q["id"], q["expression"]) for q in props]
    stop_scan = None
    for scan in range(1, limit):
        env["Start"] = True
        env["Stop"] = stop_scan is not None and scan >= stop_scan
        for p in prog:
            if p[0] == "coil":
                env[p[1]] = ev(p[2], env)
            else:
                i = ev(p[3], env)
                env[p[1]] = i and acc[p[1]] >= p[2]
                acc[p[1]] = min(acc[p[1]] + 1, p[2]) if i else 0
        if stop_scan is None and env.get("M%d" % FAULT, False):
            stop_scan = scan + 1
        for pid, e in checks:
            py = e.replace("&&", " and ").replace("||", " or ").replace("!", " not ")
            if not eval(py, {}, {k: v for k, v in env.items()}):
                return scan, pid
    return None


if __name__ == "__main__":
    d = sys.argv[1]
    prog = parse(d + "/bomb.ld")
    n = max(int(m) for p in prog if p[0] == "coil" for m in re.findall(r"^M(\d+)$", p[1]))
    FAULT = (n + 1) // 2 if False else int(sys.argv[2]) if len(sys.argv) > 2 else (n + 1) // 2
    print(run(prog, yaml.safe_load(open(d + "/props.yaml"))["properties"]))
