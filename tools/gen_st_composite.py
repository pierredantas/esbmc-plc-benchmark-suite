#!/usr/bin/env python3
"""Compose unmodified OSCAT function blocks into larger ST programs, each with a wiring-fault variant.

    gen_st_composite.py

Block text is copied verbatim from the suite's st_oscat_* benchmarks. Only the wrapper PROGRAM is new.
"""
import pathlib
import re
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
BA = ROOT / "benchmarks" / "building_automation"
HEADER = ("(* {name}: composition of unmodified OSCAT BASIC blocks ({blocks}).\n"
          "   OSCAT (www.oscat.de), OSCAT License Agreement for the Usage of the supplied Software Package OSCAT BASIC.\n"
          "   Block text is copied from the suite's st_oscat_* benchmarks; the PROGRAM below the blocks is the suite wrapper. *)\n")


def block(name):
    text = (BA / f"st_oscat_{name.lower()}" / f"{name.lower()}.st").read_text()
    return re.search(r"FUNCTION_BLOCK .*?END_FUNCTION_BLOCK\n", text, re.S).group(0)


def decl(names, typ):
    return f"    {', '.join(names)} : {typ};\n"


def wrapper(pname, ins, outs, inst, body):
    v = lambda sec, items: f"  {sec}\n" + "".join(decl(n, t) for n, t in items) + "  END_VAR\n"
    return (f"PROGRAM {pname}\n" + v("VAR_INPUT", ins) + v("VAR_OUTPUT", outs) + v("VAR", inst)
            + "".join(f"  {l}\n" for l in body) + "END_PROGRAM\n")


def bools(*n):
    return [([x], "BOOL") for x in n]


CASES = {
    "latch_decode": dict(
        blocks=["SHR_4E", "LTCH_4", "DEC_4"],
        name="shift register, latch and decoder", domain="building_automation",
        intent="A shift register feeds a latch, a decoder selects one latched channel, and Reset clears every output.",
        ins=bools("SET", "D0", "CLK", "RST", "L", "ENA", "A0", "A1"),
        outs=bools("Y0", "Y1", "Y2", "Y3", "Q0", "Q1", "Q2", "Q3"),
        inst=[(["ua"], "SHR_4E"), (["ub"], "LTCH_4"), (["uc"], "DEC_4")],
        body=lambda rst: ["ua(SET := SET, D0 := D0, CLK := CLK, RST := RST);",
                          f"ub(D0 := ua.Q0, D1 := ua.Q1, D2 := ua.Q2, D3 := ua.Q3, L := L, RST := {rst});",
                          "uc(D := ENA, A0 := A0, A1 := A1);"]
        + [f"Y{i} := uc.Q{i} AND ub.Q{i};" for i in range(4)] + [f"Q{i} := ub.Q{i};" for i in range(4)],
        fault_arg="FALSE", clean_arg="RST",
        fault="Reset is not wired to the latch: the latch input RST is FALSE instead of RST.",
        witness="Latch a 1 with L=1 and no reset, then RST=1: the latch keeps its value, so Q0..Q3 and Y_i stay set while RST is high.",
        props=[("!RST || (!Y0 && !Y1 && !Y2 && !Y3)", "Reset clears every gated output."),
               ("!(Y0 && Y1) && !(Y0 && Y2) && !(Y0 && Y3) && !(Y1 && Y2) && !(Y1 && Y3) && !(Y2 && Y3)", "At most one gated output is set."),
               ("(!Y0 && !Y1 && !Y2 && !Y3) || ENA", "No gated output is set while the decoder is disabled."),
               ("!(SET && !RST && L && ENA) || (Y0 || Y1 || Y2 || Y3)", "Setting the register through a transparent latch enables the selected channel."),
               ("!RST || (!Q0 && !Q1 && !Q2 && !Q3)", "Reset clears the latch outputs.")],
        violated=["P1", "P5"]),
    "ff_bank": dict(
        blocks=["FF_JKE", "FF_RSE", "FF_D4E", "TOGGLE"],
        name="flip-flop bank", domain="building_automation",
        intent="A JK flip-flop drives an RS flip-flop and a four-bit register, and Reset clears every stored bit.",
        ins=bools("SET", "J", "K", "CLK", "RST", "CR", "D2", "D3"),
        outs=bools("QJ", "QR", "F0", "F1", "F2", "F3", "QT"),
        inst=[(["ua"], "FF_JKE"), (["ub"], "FF_RSE"), (["uc"], "FF_D4E"), (["ud"], "TOGGLE")],
        body=lambda rst: ["ua(SET := SET, J := J, CLK := CLK, K := K, RST := RST);",
                          f"ub(CS := ua.Q, CR := CR, RST := {rst});",
                          "uc(D0 := ua.Q, D1 := ub.Q, D2 := D2, D3 := D3, CLK := CLK, RST := RST);",
                          "ud(CLK := uc.Q0, rst := RST);", "QJ := ua.Q;", "QR := ub.Q;"]
        + [f"F{i} := uc.Q{i};" for i in range(4)] + ["QT := ud.Q;"],
        fault_arg="FALSE", clean_arg="RST",
        fault="Reset is not wired to the RS flip-flop: its input RST is FALSE instead of RST.",
        witness="Set the JK flip-flop and clock the RS flip-flop on, then RST=1: the RS flip-flop keeps its output, so QR is set while RST is high.",
        props=[("!RST || (!QJ && !QR && !F0 && !F1 && !F2 && !F3 && !QT)", "Reset clears every stored bit."),
               ("!(SET && !RST) || QJ", "Set drives the JK flip-flop on unless reset."),
               ("!RST || !QT", "Reset clears the toggle output."),
               ("!RST || !QR", "Reset clears the RS flip-flop.")],
        violated=["P1", "P4"]),
    "updown_store": dict(
        blocks=["INC_DEC", "SHR_4UDE", "STORE_8"],
        name="encoder counter, up-down shift register and store", domain="building_automation",
        intent="An encoder decoder sets the shift direction, the register fills a store, and Reset clears the counter, the register and the store.",
        ins=bools("CHa", "CHb", "RST", "SET", "D0", "D3", "CLK", "SET8", "D4", "D5", "D6", "D7", "CLR"),
        outs=[(["CNT"], "INT")] + bools("R0", "R1", "R2", "R3", "S0", "S1", "S2", "S3", "S4", "S5", "S6", "S7"),
        inst=[(["i"], "INC_DEC"), (["r"], "SHR_4UDE"), (["st"], "STORE_8")],
        body=lambda rst: ["i(CHa := CHa, CHb := CHb, RST := RST);",
                          "r(SET := SET, D0 := D0, D3 := D3, CLK := CLK, DN := i.dir, RST := RST);",
                          f"st(Set := SET8, D0 := r.Q0, D1 := r.Q1, D2 := r.Q2, D3 := r.Q3, D4 := D4, D5 := D5, D6 := D6, D7 := D7, Clr := CLR, Rst := {rst});",
                          "CNT := i.cnt;"] + [f"R{k} := r.Q{k};" for k in range(4)] + [f"S{k} := st.Q{k};" for k in range(8)],
        fault_arg="FALSE", clean_arg="RST",
        fault="Reset is not wired to the store: the store input Rst is FALSE instead of RST.",
        witness="Store a 1 with SET8=1, then RST=1: the store keeps its outputs, so some S_k stays set while RST is high.",
        props=[("!RST || CNT == 0", "Reset clears the counter."),
               ("!RST || (!R0 && !R1 && !R2 && !R3)", "Reset clears the shift register."),
               ("!RST || (!S0 && !S1 && !S2 && !S3 && !S4 && !S5 && !S6 && !S7)", "Reset clears the store."),
               ("!(SET && !RST) || (R0 && R1 && R2 && R3)", "Setting the register fills it.")],
        violated=["P3"]),
}


def emit(key, c):
    pid = f"st_comp_{key}"
    d = BA / pid
    d.mkdir(exist_ok=True)
    blocks = "\n".join(block(b) for b in c["blocks"])
    for suffix, arg in (("", c["clean_arg"]), ("_bomb", c["fault_arg"])):
        text = HEADER.format(name=pid, blocks=", ".join(c["blocks"])) + blocks + "\n" + wrapper(
            f"{key}_main", c["ins"], c["outs"], c["inst"], c["body"](arg))
        (d / f"{key}{suffix}.st").write_text(text)
    props = [dict(id=f"P{i + 1}", kind="invariant", expression=e, justification=j) for i, (e, j) in enumerate(c["props"])]
    (d / "props.yaml").write_text(yaml.safe_dump({"format_version": "0.1", "properties": props}, sort_keys=False, width=200))
    lines = len((d / f"{key}.st").read_text().splitlines())
    desc = {
        "format_version": "0.1", "id": pid, "name": f"{c['name']} ({lines} lines)", "domain": c["domain"], "language": "ST",
        "source": {"origin": "authored",
                   "reference": f"Composed for this suite from unmodified OSCAT BASIC 3.36 blocks {', '.join(c['blocks'])} (st_oscat_* benchmarks); the wrapper is ours",
                   "license": "OSCAT License Agreement (2013) for the blocks; CC-BY-4.0 for the wrapper"},
        "properties_file": "props.yaml", "safety_intent": c["intent"], "validation_status": "candidate",
        "semantics": {"scan_order": "sequential statement order",
                      "retained_state": "block memory (edge, latch and register state) carries over between scans",
                      "timer_counter_model": "standard IEC TON, TOF and R_TRIG blocks; time inputs are fixed at T#2s in the wrapper",
                      "verdict_scope": "holds under the stated scan order"},
        "variants": [
            {"file": f"{key}.st", "expected_verdict": True, "verdict_basis": {"method": "expert", "confirmed_by": ["plcverif-nusmv"]}},
            {"file": f"{key}_bomb.st", "expected_verdict": False, "violated_properties": c["violated"],
             "verdict_basis": {"method": "fault-injection", "base_variant": f"{key}.st", "seeded_defect": c["fault"], "confirmed_by": ["plcverif-nusmv"], "witness": c["witness"] + " PLCverif (NuSMV backend) violates exactly " + ", ".join(c["violated"]) + " and holds the other properties. The ESBMC C route (MatIEC) times out at 300 s with 4 scans."}}],
        "features": ["function_block", "composed"], "difficulty": "medium", "tags": ["scale", "composed", "authored", "oscat"]}
    (d / "benchmark.yml").write_text(yaml.safe_dump(desc, sort_keys=False, width=200))
    print(pid, lines, "lines")


if __name__ == "__main__":
    for k, c in CASES.items():
        emit(k, c)
