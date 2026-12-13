#!/usr/bin/env python3
"""Generate the composed scale benchmarks (authored, 30 to 70 ladder elements).

Families (the first argument selects one; the rest are sizes N):
  bays      ring of N bays, rung i: Run_i := (Start_i + Run_i) * !Stop_i * !EStop * !Run_(i+1) * !Run_(i-1).
            Under sequential scan order the later rung of a neighbor pair sees the earlier rung's new value,
            so both neighbor contacts are needed. Fault: drop !Run_k from the rung of bay k+1 (k = N//2).
  sequence  N stages, S_0 := (Start + S_0) * !Reset; S_i := (S_(i-1) * Adv_i + S_i) * !Reset.
            Property: S_i implies S_(i-1). Fault: drop !Reset from the rung of stage N//2.
  priority  N requests, G_i := Req_i * !G_0 * ... * !G_(i-1). Properties: grants are pairwise exclusive and
            imply their request. Fault: drop !G_0 from the rung of the last grant.
  delay     N motors started in order, each after a 3-scan TON on the previous motor, all dropped by Stop.
            Properties: M_i implies M_(i-1); Stop and M_i never hold together. Fault: drop !Stop from motor N//2.
  twin      two N-stage shift registers fed by one input; outputs equal. The safe proof needs k above N,
            because an induction step from arbitrary states flushes both registers only after N scans.
  pipeline  N valves written downstream first, V_i := Cmd_i * !EStop * V_(i+1) (the last valve has no successor).
            Property: V_i implies V_(i+1). Fault: write the rungs upstream first, so a rung reads the
            previous scan's downstream valve.

    python3 tools/gen_composite.py FAMILY N [N ...]    writes benchmarks/manufacturing/scale_<FAMILY>_<N>/
    GEN_OUT=DIR python3 tools/gen_composite.py ...      writes DIR/<FAMILY>_<N>/ instead
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OTE = "OTE({}) := {} ;"


def bays(n, fault):
    f = n // 2 + 1
    rungs = [OTE.format(f"Run{i}", f"(XIC(Start{i}) + XIC(Run{i})) * XIO(Stop{i}) * XIO(EStop) * XIO(Run{(i + 1) % n})"
                        + ("" if fault and i == f else f" * XIO(Run{(i - 1) % n})")) for i in range(n)]
    props = []
    for i in range(n):
        props += [(f"!(Run{i} && Stop{i})", f"Stop drops bay {i}."),
                  (f"!(Run{i} && EStop)", f"The emergency stop drops bay {i}."),
                  (f"!(Run{i} && Run{(i + 1) % n})", f"Neighbor bays {i} and {(i + 1) % n} never run together.")]
    k = n // 2
    return rungs, props, 3 * k + 3, dict(
        name="interlocked bays", intent="A stopped or emergency-stopped bay is never running, and neighboring bays never run together.",
        defect=f"Removed the contact XIO(Run{k}) from the rung of bay {k + 1}.",
        witness=f"Start{k}=1 and Start{k + 1}=1 in scan 1 set Run{k} and Run{k + 1} together.", features="contacts, coils, latch")


def sequence(n, fault):
    k = n // 2
    rungs = [OTE.format("S0", "(XIC(Start) + XIC(S0)) * XIO(Reset)")]
    for i in range(1, n):
        reset = "" if fault and i == k else " * XIO(Reset)"
        rungs.append(OTE.format(f"S{i}", f"(XIC(S{i - 1}) * XIC(Adv{i}) + XIC(S{i})){reset}"))
    props = [(f"!S{i} || S{i - 1}", f"Stage {i} is active only while stage {i - 1} is active.") for i in range(1, n)]
    return rungs, props, k, dict(
        name="staged sequencer", intent="A stage is active only while the previous stage is active.",
        defect=f"Removed the contact XIO(Reset) from the rung of stage {k}.",
        witness=f"After Start, Adv1 to Adv{k} advance the sequence to stage {k}; Reset=1 then drops stage {k - 1} and not stage {k}.",
        features="contacts, coils, latch")


def priority(n, fault):
    rungs = []
    for i in range(n):
        skip = 0 if fault and i == n - 1 else None
        rungs.append(OTE.format(f"G{i}", " * ".join([f"XIC(Req{i})"] + [f"XIO(G{j})" for j in range(i) if j != skip])))
    props, ids = [], {}
    for i in range(n):
        props.append((f"!G{i} || Req{i}", f"Grant {i} implies request {i}."))
        for j in range(i):
            ids[(j, i)] = len(props) + 1
            props.append((f"!(G{j} && G{i})", f"Grants {j} and {i} are never active together."))
    return rungs, props, ids[(0, n - 1)], dict(
        name="priority arbiter", intent="Two grants are never active together, and a grant needs its request.",
        defect="Removed the contact XIO(G0) from the rung of the last grant.",
        witness=f"Req0=1 and Req{n - 1}=1 in scan 1 grant G0 and G{n - 1} together.", features="contacts, coils")


def pipeline(n, fault):
    order = range(n) if fault else range(n - 1, -1, -1)
    rungs = [OTE.format(f"V{i}", f"XIC(Cmd{i}) * XIO(EStop)" + (f" * XIC(V{i + 1})" if i < n - 1 else "")) for i in order]
    props = [(f"!V{i} || V{i + 1}", f"Valve {i} is open only while valve {i + 1} is open.") for i in range(n - 1)]
    return rungs, props, list(range(1, n)), dict(
        name="valve pipeline", intent="A valve opens only while its downstream valve is open.",
        defect="Wrote the rungs upstream first, so each rung reads the previous scan's downstream valve.",
        witness=f"Cmd{n - 1}=1 in scan 1 opens V{n - 1}; in scan 2, Cmd{n - 2}=1 and Cmd{n - 1}=0 open V{n - 2} on the old value of V{n - 1} while V{n - 1} closes.",
        features="contacts, coils, scan-order")


def delay(n, fault):
    k = n // 2
    rungs = [OTE.format("M0", "(XIC(Start) + XIC(M0)) * XIO(Stop)")]
    for i in range(1, n):
        stop = "" if fault and i == k else " * XIO(Stop)"
        rungs += [f"TON(D{i}, 3, XIC(M{i - 1})) ;", OTE.format(f"M{i}", f"(XIC(D{i}) + XIC(M{i})){stop}")]
    props = [(f"!M{i} || M{i - 1}", f"Motor {i} runs only while motor {i - 1} runs.") for i in range(1, n)]
    props += [(f"!(M{i} && Stop)", f"Stop drops motor {i}.") for i in range(n)]
    return rungs, props, [k, n + k], dict(
        name="delayed motor stages", intent="Motors start in order after a delay, and Stop drops every motor.",
        defect=f"Removed the contact XIO(Stop) from the rung of motor {k}.",
        witness=f"Start=1 until motor {k} runs, then Stop=1 for one scan: motor {k - 1} drops and motor {k} stays on.",
        features="contacts, coils, latch, ton")


def twin(n, fault):
    k = n // 2 + 1
    rungs = []
    for i in range(n, 0, -1):
        a_src, b_src = (f"A{i - 1}", f"B{i - 1}") if i > 1 else ("In", "In")
        rungs.append(OTE.format(f"A{i}", f"XIC({a_src})"))
        guard = "XIO(Hold)" if fault and i == k else "(XIC(Hold) + XIO(Hold))"
        rungs.append(OTE.format(f"B{i}", f"XIC({b_src}) * {guard}"))
    props = [(f"!A{n} || B{n}", "Register A is set only while register B is set."),
             (f"!B{n} || A{n}", "Register B is set only while register A is set.")]
    return rungs, props, 1, dict(
        name="twin shift registers", intent="Two shift registers fed by one input hold the same value at the output.",
        defect=f"Replaced the guard (XIC(Hold) + XIO(Hold)) with XIO(Hold) in the rung of stage {k} of register B.",
        witness=f"In=1 for {n} scans fills register A; Hold=1 in scan {k} clears stage {k} of register B, so B{n} stays off while A{n} turns on.",
        features="contacts, coils, scan-order")


FAMILIES = {"bays": bays, "sequence": sequence, "priority": priority, "pipeline": pipeline, "delay": delay, "twin": twin}


def elements(rungs):
    return sum(r.count("XI") + 1 for r in rungs)


CONFIRMED = json.load(open(os.path.join(ROOT, "evidence", "scale_confirmations.json")))
REPLAY = " No verifier decides this variant within 120 s; evidence/replay_delay.py violates the property at scan {}."


def confirmed(fam, n, variant):
    tools = CONFIRMED.get(f"{fam}_{n}/{variant}", [])
    return "\n      confirmed_by: [" + ", ".join(tools) + "]" if tools else ""


def difficulty(fam, n):
    return "challenge" if (fam, n) == ("delay", 64) else "hard" if n >= 16 else "medium"


def descriptor(fam, n, clean_n, meta, bad):
    unchecked = fam == "delay" and not CONFIRMED.get(f"{fam}_{n}/bomb")
    witness = meta["witness"] + (REPLAY.format(3 * (n // 2) + 2) if unchecked else "")
    return f'''format_version: "0.1"
id: scale_{fam}_{n}
name: "{n} {meta['name']} ({clean_n} ladder elements)"
domain: manufacturing
language: LD-textual
source:
  origin: authored
  reference: "Composed for this suite from the seal-in, interlock, and scan-order idioms of g_seal_in and g_motor_interlock"
  license: CC-BY-4.0
properties_file: props.yaml
safety_intent: "{meta['intent']}"
validation_status: candidate
semantics:
  scan_order: "sequential rung order within one scan"
  retained_state: "coils carry over from the previous scan"
  verdict_scope: "semantics-dependent"
variants:
  - file: clean.ld
    expected_verdict: true
    verdict_basis:
      method: expert{confirmed(fam, n, "clean")}
  - file: bomb.ld
    expected_verdict: false
    violated_properties: [{', '.join(f'P{b}' for b in bad)}]
    verdict_basis:
      method: fault-injection
      base_variant: clean.ld
      seeded_defect: "{meta['defect']}"{confirmed(fam, n, "bomb")}
      witness: "{witness}"
features: [{meta['features']}]
difficulty: {difficulty(fam, n)}
tags: [scale, composed, authored{', timer' if 'ton' in meta['features'] else ''}]
'''


def main(fam, sizes):
    for n in sizes:
        clean, props, bad, meta = FAMILIES[fam](n, False)
        bad = bad if isinstance(bad, list) else [bad]
        faulted, _, _, _ = FAMILIES[fam](n, True)
        d = os.path.join(os.environ["GEN_OUT"], f"{fam}_{n}") if "GEN_OUT" in os.environ else os.path.join(ROOT, "benchmarks", "manufacturing", f"scale_{fam}_{n}")
        os.makedirs(d, exist_ok=True)
        p = ['format_version: "0.1"', "properties:"]
        for i, (expr, why) in enumerate(props, 1):
            p += [f"  - id: P{i}", "    kind: invariant", f'    expression: "{expr}"', f'    justification: "{why}"']
        head = f"// scale_{fam}_{n}: {n} {meta['name']}, {elements(clean)} elements"
        for name, text in (("clean.ld", "\n".join([head] + clean) + "\n"), ("bomb.ld", "\n".join([head + " (faulted)"] + faulted) + "\n"),
                           ("props.yaml", "\n".join(p) + "\n"), ("benchmark.yml", descriptor(fam, n, elements(clean), meta, bad))):
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(text)
        print(f"scale_{fam}_{n}: {elements(clean)} elements")


if __name__ == "__main__":
    main(sys.argv[1], [int(a) for a in sys.argv[2:]])
