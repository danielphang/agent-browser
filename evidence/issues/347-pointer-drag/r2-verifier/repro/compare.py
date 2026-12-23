"""#347 r2: main vs this head on the r1 verifier's vrepro.py scenarios, and this head vs the rf1 coder's after.jsonl
(the fix commit a12e4eac). Per scenario: act exits, page state, where each pointerup landed (page log), first output
line of the last act command.

    python3 compare.py <main.jsonl> <branch.jsonl> <rf1 after.jsonl>"""
import json
import sys


def load(p):
    return {r["scenario"]: r for r in map(json.loads, open(p))}


def row(r):
    acts = r["cmds"][2:]
    st = r["state"]
    ups = [(e.get("f", "top"), e["id"]) for e in st["log"] if e["t"] == "pointerup"]
    page = " ".join(x for x in (st.get("order"), st.get("offset"), st.get("volume")) if x)
    out = (acts[-1]["out"] + acts[-1]["err"]).splitlines() if acts else []
    return [c["exit"] for c in acts], page, ups, (out[0][:120] if out else "")


main, branch, after = (load(p) for p in sys.argv[1:4])
print("# main (d2c53a0c) vs branch head, same scenarios: exits | page | pointerups | first line of the last act")
for name, r in branch.items():
    m = main.get(name)
    print(f"main   | {name:<50} | {row(m) if m else 'missing'}")
    print(f"branch | {name:<50} | {row(r)}")
print()
print("# rf1 coder after.jsonl (a12e4eac) vs branch head: SAME when exits and pointerup targets match")
for name, r in branch.items():
    a = after.get(name)
    same = a and row(a)[0] == row(r)[0] and [u[1] for u in row(a)[2]] == [u[1] for u in row(r)[2]]
    print(f"{'SAME   ' if same else 'CHANGED'} | {name:<50} | rf1 {row(a)[:1] + row(a)[2:3] if a else 'missing'} | head {row(r)[:1] + row(r)[2:]}")
