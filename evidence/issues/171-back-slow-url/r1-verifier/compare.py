"""Main vs branch: per scenario, runs where back printed the previous page's url=, back seconds (min-max), server GETs."""
import json, sys, collections
def load(p):
    d = collections.defaultdict(list)
    for l in open(p):
        r = json.loads(l); d[r["scenario"]].append(r)
    return d
m, b = load(sys.argv[1]), load(sys.argv[2])
print("| scenario | main ok/runs | main back s | branch ok/runs | branch back s | GETs main/branch | exits all 0 |")
print("|---|---|---|---|---|---|---|")
same = True
for s in m:
    def agg(rs):
        ok = sum(r["back_reports_previous_page"] for r in rs); secs = [r["back_secs"] for r in rs]
        return ok, len(rs), f"{min(secs)}-{max(secs)}", sorted({r["server_gets_of_previous_page"] for r in rs}), all(r["exits"] == [0, 0, 0] for r in rs)
    am, ab = agg(m[s]), agg(b.get(s, []))
    same &= am[0] == am[1] and ab[0] == ab[1] and am[3] == ab[3] == [2]
    print(f"| {s} | {am[0]}/{am[1]} | {am[2]} | {ab[0]}/{ab[1]} | {ab[2]} | {am[3]}/{ab[3]} | {am[4] and ab[4]} |")
print("main and branch both print url=S in every run, every previous page fetched again (2 GETs):", same)
