"""#167 rf1: the same abx commands from several trees (main's code, the branch before and after the fix wave), trees
alternating within each trial, on one throwaway Chrome (9335, own profile) and one local server (8773).
Usage: python3 rf1bench.py <www dir> <out dir> <trials> <scenarios: comma list or all> <name>=<tree>...
Every abx command runs in-process through drive.py, which logs each CDP message to cdp.jsonl (tagged with the
command), so AX reads, attaches and isolated worlds are counted per command. Heavy pages log their own main-thread
gaps > 250 ms (a worker ticks every 20 ms) with wall times, read back with `text` after the command."""
import json, os, re, statistics, subprocess, sys, tempfile, time
from pathlib import Path

WWW, OUT, TRIALS, WANT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), int(sys.argv[3]), sys.argv[4]
TREES = [(a.split("=", 1)[0], Path(a.split("=", 1)[1]).resolve()) for a in sys.argv[5:]]
OUT.mkdir(parents=True, exist_ok=True)
DRIVE = Path(__file__).resolve().parent / "drive.py"
BASE = "http://127.0.0.1:8773"
RUN = Path(tempfile.mkdtemp(prefix="rf1bench-"))
(RUN / "profile").mkdir(); (RUN / "home").mkdir()
CDPLOG = OUT / "cdp.jsonl"; CDPLOG.write_text("")
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="rf1", V167_CDPLOG=str(CDPLOG))
T = (OUT / "transcript.txt").open("w")
n = 0


def abx(tree, *a):
    global n
    n += 1
    cmd = f"{n}:{tree[0]}:{' '.join(a)}"
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(tree[1] / "abx"), "python", str(DRIVE), *a],
                       env=dict(ENV, V167_CMD=cmd), capture_output=True, text=True, timeout=120, cwd=tree[1])
    t1 = time.time()
    T.write(f"$ [{tree[0]}] abx {' '.join(repr(x) if ' ' in x else x for x in a)}\n[exit {p.returncode}] "
            f"[{t1 - t0:.2f}s] [t0={t0:.3f} t1={t1:.3f}]\n--- stdout\n{p.stdout[:1500]}--- stderr\n{p.stderr[-800:]}\n")
    T.flush()
    return {"cmd": cmd, "exit": p.returncode, "t0": t0, "t1": t1, "secs": round(t1 - t0, 2), "out": p.stdout}


def gaps_in(window, out):
    m = re.search(r"lag: (\{.*?\})\n", out)
    gaps = json.loads(m.group(1))["gaps"] if m else []
    inside = [g for g in gaps if window["t0"] <= g[0] / 1000 <= window["t1"]]
    return {"gaps": len(inside), "stalled_ms": sum(g[1] for g in inside), "max_gap_ms": max([g[1] for g in inside],
                                                                                              default=0)}


def after(row, out, pattern):
    m = re.search(pattern, out)
    return round(row["t1"] - int(m.group(1)) / 1000, 3) if m else None


def s1(tree, i):  # frameless heavy page: a 6 s wait for text that never comes, then `text` (which also reads the lag)
    abx(tree, "open", f"{BASE}/v-heavy2.html?tag=s1{i}")
    time.sleep(2)
    w = abx(tree, "wait", "--text", "never there", "--timeout", "6")
    t = abx(tree, "text", "--max", "3000")
    return [dict(scenario="S1 frameless: wait 6 s, text never comes", row=w, **gaps_in(w, t["out"])),
            dict(scenario="S7 frameless: text", row=t)]


def s2(tree, i):  # frameless heavy page: the page adds the awaited text itself 2.5-3.7 s after loading
    abx(tree, "open", f"{BASE}/v-heavy2.html?tag=s2{i}&late={2500 + 300 * i}")
    w = abx(tree, "wait", "--text", "needle top", "--timeout", "15")
    t = abx(tree, "text", "--max", "200")
    return [dict(scenario="S2 frameless: wait for text the page adds late", row=w,
                 returned_after_s=after(w, t["out"], r"needle top (\d+)"))]


def s3(tree, i):  # the same heavy page with one rendered cross-site iframe
    abx(tree, "open", f"{BASE}/v-heavyframe.html?tag=s3{i}")
    time.sleep(2)
    w = abx(tree, "wait", "--text", "never there", "--timeout", "6")
    t = abx(tree, "text", "--max", "3000")
    return [dict(scenario="S3 one iframe: wait 6 s, text never comes", row=w, **gaps_in(w, t["out"])),
            dict(scenario="S8 one iframe: text", row=t)]


def s4(tree, i):
    abx(tree, "open", f"{BASE}/v-heavyframe.html?tag=s4{i}&late={2500 + 300 * i}")
    w = abx(tree, "wait", "--text", "needle top", "--timeout", "15")
    t = abx(tree, "text", "--max", "200")
    return [dict(scenario="S4 one iframe: wait for text the page adds late", row=w,
                 returned_after_s=after(w, t["out"], r"needle top (\d+)"))]


def s5(tree, i):  # a cross-site booking widget iframe the heavy page adds 2.5-3.7 s after loading
    abx(tree, "open", f"{BASE}/v-heavyframe.html?tag=s5{i}&wlate={2500 + 300 * i}")
    w = abx(tree, "wait", "--text", "widget frame button", "--timeout", "15")
    t = abx(tree, "text", "--max", "200")
    return [dict(scenario="S5 one iframe: wait for a late widget iframe's text", row=w,
                 returned_after_s=after(w, t["out"], r"widget added (\d+)"))]


def s9(tree, i):  # the widget iframe comes empty (initial about:blank) and gets its cross-site src 1.5 s later
    abx(tree, "open", f"{BASE}/v-heavyframe.html?tag=s9{i}&wlate={1500 + 300 * i}&blank=1500")
    w = abx(tree, "wait", "--text", "widget frame button", "--timeout", "15")
    t = abx(tree, "text", "--max", "200")
    return [dict(scenario="S9 one iframe: wait for a late widget that is about:blank for 1.5 s first", row=w,
                 returned_after_s=after(w, t["out"], r"widget src set (\d+)"))]


def s6(tree, i):  # 12 cross-site iframes: what a 5 s wait for absent text sends
    abx(tree, "open", f"{BASE}/v-many.html?tag=s6{i}")
    time.sleep(1.5)
    return [dict(scenario="S6 12 iframes: wait 5 s, text never comes", row=abx(tree, "wait", "--text", "never there",
                                                                                 "--timeout", "5"))]


SCEN = {"S1": s1, "S2": s2, "S3": s3, "S4": s4, "S5": s5, "S6": s6, "S9": s9}
want = list(SCEN) if WANT == "all" else WANT.split(",")
res = []
srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(RUN / "probe.jsonl"), "8773"])
try:
    time.sleep(0.8)
    abx(TREES[0], "open", f"{BASE}/index.html?tag=rf1")
    for i in range(TRIALS):
        for tree in (TREES if i % 2 == 0 else TREES[::-1]):
            for s in want:
                for r in SCEN[s](tree, i):
                    res.append({"tree": tree[0], "trial": i, **r})
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    time.sleep(1)
    calls = [json.loads(l) for l in CDPLOG.read_text().splitlines()]
    for r in res:
        mine = [c for c in calls if c["cmd"] == r["row"]["cmd"] and c["kind"] == "post"]
        count = lambda m: sum(1 for c in mine if c["method"] == m)
        r.update(exit=r["row"]["exit"], secs=r["row"]["secs"], cmd=r["row"]["cmd"],
                 ax_reads=count("Accessibility.getFullAXTree"), attach=count("Target.attachToTarget"),
                 worlds=count("Page.createIsolatedWorld"), evals=count("Runtime.evaluate"))
        del r["row"]
    (OUT / "results.json").write_text(json.dumps(res, indent=1))
    lines = [f"rf1bench: {TRIALS} trials, trees alternating per trial; {' '.join(f'{k}={v}' for k, v in TREES)}"]
    for scen in sorted({r["scenario"] for r in res}):
        lines.append(f"\n## {scen}")
        for name, _ in TREES:
            rows = [r for r in res if r["scenario"] == scen and r["tree"] == name]
            keys = [k for k in ("exit", "secs", "returned_after_s", "gaps", "stalled_ms", "max_gap_ms", "ax_reads",
                                "attach", "worlds", "evals") if k in rows[0]] if rows else []
            vals = "; ".join(f"{k}={[r[k] for r in rows]}" for k in keys)
            lines.append(f"{name}: {vals}")
            med = {k: statistics.median([r[k] for r in rows if isinstance(r[k], (int, float))] or [0])
                   for k in keys if k != "exit"}
            lines.append(f"{name} median: {med}")
    (OUT / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
