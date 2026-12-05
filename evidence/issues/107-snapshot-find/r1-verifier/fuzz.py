"""Fuzz format_snapshot(find=...) against a brute-force oracle built from the full outline's indentation."""
import random, re
from abx import page
ROLES = ["button", "link", "generic", "StaticText", "listbox", "option", "navigation", "heading", "dialog", "none"]
NAMES = ["", "Close modal", "close", "Book", "7:10 AM", "Ärger", "STRASSE", "x y"]
def tree(rng, n):
    nodes = [{"nodeId": "1", "role": {"value": "RootWebArea"}, "name": {"value": "root"}, "childIds": [], "backendDOMNodeId": 1}]
    for i in range(2, n + 1):
        p = rng.choice(nodes)
        nd = {"nodeId": str(i), "role": {"value": rng.choice(ROLES)}, "name": {"value": rng.choice(NAMES)}, "childIds": [], "backendDOMNodeId": i}
        p["childIds"].append(str(i)); nodes.append(nd)
    return nodes
LINE = re.compile(r'^( *)- (\S+) "(.*)" \[e\d+\]')
def oracle(full, needle):
    ls = full.split("\n")[1:]
    keep = set()
    for i, ln in enumerate(ls):
        m = LINE.match(ln); d = len(m.group(1)) // 2
        if needle.casefold() in m.group(2).casefold() or needle.casefold() in m.group(3).casefold():
            keep.add(i); want = d - 1
            for j in range(i - 1, -1, -1):
                if want < 0: break
                dj = len(LINE.match(ls[j]).group(1)) // 2
                if dj == want: keep.add(j); want -= 1
    return [ls[i] for i in sorted(keep)]
rng = random.Random(107); bad = 0; cases = 0
for t in range(3000):
    nodes = tree(rng, rng.randint(1, 60))
    for all_nodes in (False, True):
        full = page.format_snapshot(nodes, "u", "t", all_nodes=all_nodes, max_chars=10**9)
        for needle in ["close", "BUTTON", "ä", "strasse", "7:10", "x y", "option"]:
            cases += 1
            got = page.format_snapshot(nodes, "u", "t", all_nodes=all_nodes, max_chars=10**9, find=needle).split("\n")[1:]
            want = oracle(full, needle) or [f'(nothing matches "{needle}")']
            nonempty = globals().get("nonempty", 0) + (not got[0].startswith("(nothing")); globals()["nonempty"] = nonempty; deep = globals().get("deep", 0) + any(l.startswith("    ") for l in got); globals()["deep"] = deep
            if got != want:
                bad += 1
                if bad <= 3: print("MISMATCH", needle, all_nodes, got, want)
print(f"cases={cases} mismatches={bad} with_matches={nonempty} with_depth>=2_lines={deep}")
