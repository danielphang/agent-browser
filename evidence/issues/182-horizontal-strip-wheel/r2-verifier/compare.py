#!/usr/bin/env python3
"""#182 verifier r2: line up hunt.py's click/hover commands across runs (same script, same order): section, the
command's ordinal in it, exit code, first output line and the page's `picked/hovered` afterwards.

    python3 compare.py <label>=<hunt output> ..."""
import re, sys

def rows(path):
    out, sec, n, cur, last = [], "", 0, None, None
    for ln in open(path):
        if ln.startswith("== "):
            sec, n = ln[3:5].strip(), 0
        elif m := re.match(r"\$ abx (click|hover) \S+", ln):
            n += 1
            cur = {"k": f"{sec}{n} {m[1]}"}
            out.append(cur)
            last = cur
        elif ln.startswith("$ abx "):
            cur = None  # another command's exit line must not overwrite the click's
        elif cur and (m := re.match(r"\s+exit=(\d+) \(([\d.]+) s\) out='([^'|]*)", ln)):
            cur.update(exit=m[1], out=m[3].strip()[:40])
        elif cur and ln.startswith("  page:"):
            cur["page"] = ", ".join(re.findall(r"(?:picked|hovered) \S+", ln))
        elif last and (m := re.search(r"mousedowns=(\[.*?\])", ln)):
            last["page"] = (last.get("page", "") + " mousedowns=" + m[1]).strip()
    return out

runs = [(a.split("=", 1)[0], rows(a.split("=", 1)[1])) for a in sys.argv[1:]]
print("cmd | " + " | ".join(l for l, _ in runs))
for i, r in enumerate(runs[0][1]):
    cells = [f"exit={x[i].get('exit')} {x[i].get('out', '')} [{x[i].get('page', '')}]" if i < len(x) else "-" for _, x in runs]
    flag = "" if len({c.split(' ')[0] for c in cells}) == 1 else "   <- differs"
    print(f"{r['k']} | " + " | ".join(cells) + flag)
