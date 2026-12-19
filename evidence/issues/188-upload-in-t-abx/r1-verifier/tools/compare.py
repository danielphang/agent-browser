"""Main vs branch t_abx.py results, per gating check name (duplicates counted), plus ALL_CHECKS names that never
reported, plus the probe fields a bot script reads on every upload page (upload.html, upframe(s).html).
usage: compare.py <main results.json> <branch results.json> <branch t_abx.py> <branch probe-abx.jsonl>"""
import ast, json, sys
from collections import Counter, defaultdict
main, br = (json.load(open(p)) for p in sys.argv[1:3])
g = lambda rs: [(st, n) for st, n, *_ in rs if st != "INFO"]
def by(rs):
    d = defaultdict(Counter)
    for st, n in g(rs): d[n][st] += 1
    return d
m, b = by(main), by(br)
print("== totals"); print(" main  ", Counter(st for st, _ in g(main))); print(" branch", Counter(st for st, _ in g(br)))
print("== checks whose result differs (main -> branch)")
diff = [(n, dict(m.get(n, {})), dict(b.get(n, {}))) for n in sorted(set(m) | set(b)) if m.get(n) != b.get(n)]
for n, x, y in diff: print(f" {n[:110]!r}: {x} -> {y}")
worse = [n for n, x, y in diff if x and (y.get("FAIL", 0) > x.get("FAIL", 0) or y.get("PASS", 0) < x.get("PASS", 0))]
print("== on main, better than on the branch:", worse or "none")
tree = ast.parse(open(sys.argv[3]).read())
allc = next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n, ast.Assign)
            and getattr(n.targets[0], "id", None) == "ALL_CHECKS")
names = {n for _, n in g(br)}
print(f"== ALL_CHECKS names ({len(allc)}) never reported by the branch run:", [n for n in allc if n not in names] or "none")
print("== probe fields on upload pages (latest line per page load)")
best = {}
for ln in open(sys.argv[4]):
    try: l = json.loads(ln)
    except ValueError: continue
    if "pid" in l and any(p in l.get("page", "") for p in ("upload.html", "upframe")):
        if l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]: best[l["pid"]] = l
for l in sorted(best.values(), key=lambda l: l["wall"]):
    print(f" {l['page']:<16} tag={l.get('tag'):<11} webdriver={l.get('webdriver')} cdpNow={l.get('cdpNow')} "
          f"cdpEver={l.get('cdpEver')} untrustedInput={l.get('untrustedInput')} globals={l.get('globals')} "
          f"up={[(e['ty'], e.get('el'), e['tr']) for e in l.get('up') or []]}")
