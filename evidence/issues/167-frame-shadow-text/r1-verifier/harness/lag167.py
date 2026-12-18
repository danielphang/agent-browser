"""#167 verifier: what a heavy frameless page sees while `abx wait --text` waits, and how soon wait notices text that
arrives in the page itself. Usage: python3 lag167.py <tree> <outdir> [trials]. Chrome on 9335 (throwaway), web 8773."""
import json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

TREE, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
TRIALS = int(sys.argv[3]) if len(sys.argv) > 3 else 5
OUT.mkdir(parents=True, exist_ok=True)
DRIVE = Path(__file__).resolve().parent / "drive.py"
WEB, BASE = 8773, "http://127.0.0.1:8773"
RUN = Path(tempfile.mkdtemp(prefix="lag167-", dir=os.environ.get("V167_TMP")))
(RUN / "profile").mkdir(); (RUN / "home").mkdir()
CDPLOG = OUT / "cdp.jsonl"; CDPLOG.write_text("")
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="lag167", V167_CDPLOG=str(CDPLOG))
T = (OUT / "transcript.txt").open("w")
n = 0


def abx(*a):
    global n
    n += 1
    cmd = f"{n}:{' '.join(a)}"
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(TREE / "abx"), "python", str(DRIVE), *a],
                       env=dict(ENV, V167_CMD=cmd), capture_output=True, text=True, timeout=120, cwd=TREE)
    t1 = time.time()
    T.write(f"$ abx {' '.join(repr(x) if ' ' in x else x for x in a)}\n[exit {p.returncode}] [{t1 - t0:.2f}s] "
            f"[t0={t0:.3f} t1={t1:.3f}]\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n")
    T.flush()
    return {"cmd": cmd, "exit": p.returncode, "t0": t0, "t1": t1, "out": p.stdout}


def lag_of(out):
    m = re.search(r"lag: (\{.*?\})\n", out)
    return json.loads(m.group(1)) if m else None


res = {"stall": [], "latency": []}
srv = subprocess.Popen([sys.executable, str(TREE / "stealth-check/server.py"), str(TREE / "stealth-check/www"),
                        str(RUN / "probe.jsonl"), str(WEB)])
try:
    time.sleep(0.8)
    abx("open", BASE + "/index.html?tag=lag")
    for i in range(TRIALS):
        # A: a 6 s wait for text that never comes: main-thread gaps > 250 ms the page logged inside the wait's window
        abx("open", BASE + f"/v-heavy2.html?tag=stall{i}")
        time.sleep(2)
        w = abx("wait", "--text", "never there", "--timeout", "6")
        r = abx("text", "--max", "3000")
        lag = lag_of(r["out"]) or {"gaps": []}
        inside = [g for g in lag["gaps"] if w["t0"] <= g[0] / 1000 <= w["t1"]]
        res["stall"].append({"wait": w["cmd"], "exit": w["exit"], "secs": round(w["t1"] - w["t0"], 2),
                             "gaps_in_wait": len(inside), "stalled_ms_in_wait": sum(g[1] for g in inside),
                             "max_gap_ms": max([g[1] for g in inside], default=0), "ticks_total": lag.get("ticks")})
        # B: text arrives in the page itself 3 s after loading: how long after it appears does wait return?
        abx("open", BASE + f"/v-heavy2.html?tag=lat{i}&late={2500 + 300 * i}")
        w = abx("wait", "--text", "needle top", "--timeout", "15")
        r = abx("text", "--max", "200")
        m = re.search(r"needle top (\d+)", r["out"])
        res["latency"].append({"wait": w["cmd"], "exit": w["exit"], "inserted_wall": int(m.group(1)) / 1000 if m else None,
                               "wait_end_wall": w["t1"],
                               "returned_after_insert_s": round(w["t1"] - int(m.group(1)) / 1000, 3) if m else None})
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    time.sleep(1)
    calls = [json.loads(l) for l in CDPLOG.read_text().splitlines()]
    ax = [c["ms"] for c in calls if c["kind"] == "send" and c["method"] == "Accessibility.getFullAXTree"]
    res["ax_read_ms"] = {"n": len(ax), "min": min(ax, default=None), "median": sorted(ax)[len(ax) // 2] if ax else None,
                         "max": max(ax, default=None)}
    for k in ("stall", "latency"):
        for row in res[k]:
            mine = [c for c in calls if c["cmd"] == row["wait"]]
            row["ax_reads"] = sum(1 for c in mine if c["kind"] == "post" and c["method"] == "Accessibility.getFullAXTree")
            row["page_text_polls"] = sum(1 for c in mine if c["kind"] == "post" and c["method"] == "Runtime.evaluate")
    (OUT / "results.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
