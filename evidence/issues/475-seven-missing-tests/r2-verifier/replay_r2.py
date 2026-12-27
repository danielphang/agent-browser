"""#475 verifier round 2: replay t_abx.py's nav_headers_checks() and check_type_settle() with each harness's own code
on the logs of recorded integration runs. No Chrome, server or port: `abx` returns the recorded commands from
transcript.txt, and LOG / HDRLOG point at the recorded probe and header logs.

    uv run --project abx python replay_r2.py <scratch dir> main=<t_abx.py> prefix=<t_abx.py> head=<t_abx.py> -- <run dir>...

Prints, per run and harness, every check those two functions record. Then:
  regression: each check name main records gets the same status from head (main vs branch on the same logs);
  fix (V475-1): for every settle run of every recorded run, a copy with 3 mousemoves added to the first probe line
    after the last key and every later line of that load must FAIL the #372 check under head; prefix is printed too;
  margin: per settle run, how long before the last key the baseline line (last line before the last key) was posted,
    how long after the type's click it was posted, and whether its counts equal the first line after the last key
    (a stale baseline would make the fixed check fail on a clean run).
"""
import copy
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

SETTLE = "type --settle: in those runs the probe's mousemove"
ENTRY = re.compile(r"^\$ abx (.*?)\n\[exit (-?\d+)\] \[([\d.]+)s\] \[t0=([\d.]+)\]\n--- stdout\n(.*?)--- stderr\n",
                   re.M | re.S)
split = sys.argv.index("--")
OUT = Path(sys.argv[1])
HARNESSES = dict(a.split("=", 1) for a in sys.argv[2:split])
RUNS = [Path(p) for p in sys.argv[split + 1:]]
N = 0


def load(path, port):
    global N
    N += 1
    scratch = OUT / f"s{N}"
    sys.argv = [path]
    os.environ.update(ABX_IT_BASE=str(scratch), ABX_IT_WEB_PORT=str(port), ABX_IT_CDP_PORT="9399")
    spec = importlib.util.spec_from_file_location(f"t_abx_{N}", path)
    t = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t)
    return t


def entries_of(run):
    return [(a, int(c), float(s), float(t0), out) for a, c, s, t0, out in ENTRY.findall((run / "transcript.txt").read_text())]


def replay(harness, run, probe):
    entries = entries_of(run)
    port = int(re.search(r"127\.0\.0\.1:(\d+)/", entries[0][0]).group(1))
    t = load(harness, port)
    start = next(i for i, e in enumerate(entries) if e[0].startswith("open ") and e[0].endswith("tag=settle0"))
    queue = entries[start:start + 12]

    def abx(*a, **kw):
        argv, code, secs, t0, out = queue.pop(0)
        assert argv.split()[0] == a[0], (argv, a)
        return t.R(a, code, out, "", t0, t0 + secs)
    t.abx, t.LOG, t.HDRLOG = abx, probe, run / "headers.jsonl"
    t.nav_headers_checks()
    t.check_type_settle()
    return t, {name: status for status, name, *_ in t.RESULTS}, entries[start:start + 12]


def margin(t, entries):
    rows = []
    for i in range(3):
        argv, code, secs, t0, out = entries[4 * i + 2]
        r = t.R(tuple(argv.split()), code, out, "", t0, t0 + secs)
        tag = f"settle{i}"
        last = max(k["wall"] for k in t.keys_in(r))
        load_ = sorted((l for l in t.lines() if l.get("tag") == tag and "pid" in l), key=lambda l: l["wall"])
        before = [l for l in load_ if l["wall"] < last]
        after = [l for l in load_ if last <= l["wall"] <= r.t1 * 1000 + 300]
        c = lambda l: [l["x"]["mmEv"], l["x"]["wheels"], l["x"]["scrolls"]]
        click = max((k["wall"] for k in t.clicks_in(r)), default=None)
        b = before[-1]
        rows.append(dict(tag=tag, base_before_last_key_ms=last - b["wall"],
                         base_after_click_ms=None if click is None else b["wall"] - click,
                         base=c(b), first_after=c(after[0]), last=c(after[-1]), equal=c(b) == c(after[0]) == c(after[-1])))
    return rows


def blind(run, i):
    rows = [json.loads(x) for x in (run / "probe-abx.jsonl").read_text().splitlines() if x.strip()]
    load_ = sorted((r for r in rows if r.get("tag") == f"settle{i}" and "pid" in r), key=lambda r: r["wall"])
    key = max(k["wall"] for r in load_ for k in r["x"]["keys"])
    first = next(r for r in load_ if r["wall"] >= key)
    for r in rows:
        if r.get("pid") == first["pid"] and r["wall"] >= first["wall"]:
            r["x"]["mmEv"] += 3
    path = OUT / f"blind-{run.parent.parent.name}-{run.parent.name}-{run.name}-settle{i}.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    return path, first["wall"] - key


def main():
    ok, done = True, 0
    for run in RUNS:
        print(f"### {run}")
        got = {}
        try:
            for h, path in HARNESSES.items():
                t, got[h], entries = replay(path, run, run / "probe-abx.jsonl")
        except Exception as e:  # a run whose transcript the replay cannot follow
            print(f"  SKIPPED: {type(e).__name__}: {e}")
            continue
        done += 1
        for h in HARNESSES:
            for name, st in got[h].items():
                if name.startswith(("nav headers", "type --settle")):
                    print(f"  [{h}] {st} {name[:110]}")
        diff = {n: (s, got['head'].get(n)) for n, s in got["main"].items() if got["head"].get(n) != s}
        new = {n: s for n, s in got["head"].items() if n not in got["main"]}
        good = not diff and all(s == "PASS" for s in new.values())
        ok &= good
        print(f"  regression main vs head: {len(got['main'])} shared checks, differing {diff or 'none'}; "
              f"head-only {sorted(set(new.values()))}: {'OK' if good else 'UNEXPECTED'}")
        for m in margin(t, entries):
            ok &= m["equal"]
            print(f"  margin {m}")
        for i in range(3):
            probe, gap = blind(run, i)
            res = {h: replay(path, run, probe)[1] for h, path in HARNESSES.items() if h != "main"}
            st = {h: next(s for n, s in r.items() if n.startswith(SETTLE)) for h, r in res.items()}
            good = st["head"] == "FAIL"
            ok &= good
            print(f"  blind settle{i} (+3 mousemoves from the first line after the last key, {gap} ms after it): "
                  f"{st} want head FAIL: {'OK' if good else 'UNEXPECTED'}")
    ok &= done > 0
    print(f"replayed {done} of {len(RUNS)} runs")
    print("RESULT: " + ("as expected" if ok else "UNEXPECTED: see above"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
