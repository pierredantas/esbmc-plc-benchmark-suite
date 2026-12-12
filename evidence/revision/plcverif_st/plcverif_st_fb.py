"""PLCverif on suite programs that define their own function blocks (the OSCAT wrappers) and on the postechsv programs.

plcverif_st.py skips any program with a user FUNCTION_BLOCK. This variant keeps the block text, converts the PROGRAM
wrapper to a FUNCTION_BLOCK that carries the //#ASSERT lines, and inserts BEGIN into each block.

    JAVA=... PLCVERIF=... NUSMV=... BUILTIN_SCL=... IEC_BLOCKS_SCL=... [PV_TIMEOUT=seconds] python3 plcverif_st_fb.py BENCHMARK_DIR OUT_DIR
"""
import os, sys, re, pathlib, importlib.util, yaml, json
_src = pathlib.Path(__file__).with_name("plcverif_st.py").read_text().replace('"-job.backend.timeout=120"', 'f"-job.backend.timeout={os.environ.get(\'PV_TIMEOUT\', \'120\')}"')
pst = type(sys)("pst"); exec(compile(_src, "plcverif_st.py", "exec"), pst.__dict__)
JAVA, PV, NU = os.environ["JAVA"], os.environ["PLCVERIF"], os.environ["NUSMV"]
BUILTIN = os.environ["BUILTIN_SCL"]
BLOCKS = os.environ["IEC_BLOCKS_SCL"]

def to_scl(st_text, props):
    st = re.sub(r"\(\*.*?\*\)", "", st_text, flags=re.S).split("CONFIGURATION", 1)[0]
    if re.search(r"\b(WHILE|REPEAT|FOR)\b", st, re.I): raise ValueError("loop")
    wrapper = re.search(r"PROGRAM\s+(\w+)(.*?)END_PROGRAM", st, re.S)
    pou, rest = wrapper.group(1), wrapper.group(2)
    last = list(re.finditer(r"END_VAR", rest))[-1].end()
    decls, body = pst.relocate(rest[:last]), rest[last:]
    asserts = [f"  //#ASSERT {pst.scl_expr(c)} : {i}" for i, c in pst.claims(props)]
    wrap = f"FUNCTION_BLOCK {pou.upper()}\n{decls}\nBEGIN\n{body.strip()}\n" + "\n".join(asserts) + "\nEND_FUNCTION_BLOCK\n"
    fbs = st[:wrapper.start()]
    def add_begin(m):
        blk = m.group(0); k = list(re.finditer(r"END_VAR", blk))[-1].end()
        return blk[:k] + "\nBEGIN" + blk[k:]
    fbs = re.sub(r"FUNCTION_BLOCK\s+\w+.*?END_FUNCTION_BLOCK", add_begin, fbs, flags=re.S)
    text = pst.S7_OPERAND.sub(lambda mm: "v_" + mm.group(1), fbs + wrap)
    uses = {k for k in ("TON", "TOF", "TP", "CTU", "CTD", "R_TRIG", "F_TRIG") if re.search(rf"\b{k}\b", st)}
    return text, pou.upper(), uses

if __name__ == "__main__":
    d = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    b = yaml.safe_load((d / "benchmark.yml").read_text()); props = yaml.safe_load((d / "props.yaml").read_text())["properties"]
    res = {}
    for v in b["variants"]:
        name = f"{b['id']}__{v['file'].split('.')[0]}"
        try: scl, entry, uses = to_scl((d / v["file"]).read_text(), props)
        except Exception as e: res[name] = {"status": "skipped", "reason": str(e)}; print(name, res[name]); continue
        f = out / f"{name}.scl"; f.write_text(scl); files = [f.as_posix()]
        if uses & {"TON", "TOF", "TP"}: files.append(BUILTIN)
        if uses & {"CTU", "CTD", "R_TRIG", "F_TRIG"}: files.append(BLOCKS)
        r, dt, txt = pst.run_plcverif(JAVA, PV, NU, files, entry, name, (out / "out" / name).as_posix())
        verdict = {"SATISFIED": "SAFE", "VIOLATED": "VIOLATION"}.get(r[0] if r else "", "unknown")
        res[name] = {"status": "run", "verdict": verdict, "raw": r, "time_s": dt, "expected": "SAFE" if v["expected_verdict"] else "VIOLATION"}
        print(name, res[name]); 
        if not r: print(txt[-600:])
