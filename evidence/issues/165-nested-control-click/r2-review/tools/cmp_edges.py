"""Compare the mousedown of each edge case between main (rvf1-verifier/r1-edge-points.txt) and the prototype."""
import re, sys
def parse(path, want):
    out, side, case = {}, None, None
    for ln in open(path):
        m = re.match(r"=== (\S+) dpr (\d)", ln)
        if m: side = (m[1], m[2]); continue
        if ln.startswith("  abx click_node:") and side and side[0].startswith(want):
            md = re.search(r"; mousedown on (\[[^\]]*\])", ln)[1]
            res = "ok" if "ok (returned" in ln else ln.split("abx click_node: ")[1].split(";")[0]
            out[(side[1], case)] = (md, res)
        elif not ln.startswith(" ") and ":" in ln and not ln.startswith("abx ") and not ln.startswith("exit"):
            case = ln.split(":")[0]
    return out
main, proto = parse(sys.argv[1], sys.argv[2]), parse(sys.argv[3], "proto")
same = 0
for k in sorted(proto):
    eq = main.get(k, (None,))[0] == proto[k][0]
    same += eq
    print(f"dpr {k[0]} | {k[1][:95]:95} | main {main.get(k)} | proto {proto[k]} | {'same' if eq else 'DIFF'}")
print(f"mousedown equal to main: {same}/{len(proto)}")
