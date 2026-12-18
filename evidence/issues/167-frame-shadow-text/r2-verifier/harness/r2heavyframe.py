"""#167 r2 verifier: rf1's residual cost (coder finding RF1) measured independently. v-heavyframe.html (rf1-coder's page:
~16 000 elements plus one rendered cross-site iframe, page-logged main-thread gaps). Per trial: a 6 s wait for absent
text (gaps > 250 ms inside it), then `text` (time, and whether the frame's text is printed).
Usage: python3 r2heavyframe.py <tree> <outdir> [trials]. Throwaway Chrome on 9335, server 127.0.0.1:8773."""
import json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

TREE, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
TRIALS = int(sys.argv[3]) if len(sys.argv) > 3 else 3
OUT.mkdir(parents=True, exist_ok=True)
DRIVE = Path(__file__).resolve().parent / "drive.py"
BASE = "http://127.0.0.1:8773"
RUN = Path(tempfile.mkdtemp(prefix="r2hf167-", dir=os.environ.get("V167_TMP")))
(RUN / "profile").mkdir(); (RUN / "home").mkdir()
CDPLOG = OUT / "cdp.jsonl"; CDPLOG.write_text("")
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="r2hf167", V167_CDPLOG=str(CDPLOG))
T = (OUT / "transcript.txt").open("w")
RES, n = [], 0


def abx(*a):
    global n
    n += 1
    cmd = f"{n}:{' '.join(a)}"
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(TREE / "abx"), "python", str(DRIVE), *a],
                       env=dict(ENV, V167_CMD=cmd), capture_output=True, text=True, timeout=120, cwd=TREE)
    t1 = time.time()
    T.write(f"$ abx {' '.join(repr(x) if ' ' in x else x for x in a)}\n[exit {p.returncode}] [{t1 - t0:.2f}s] "
            f"[t0={t0:.3f} t1={t1:.3f}]\n--- stdout\n{p.stdout[:600]}--- stderr\n{p.stderr}\n")
    T.flush()
    return {"cmd": cmd, "exit": p.returncode, "t0": t0, "t1": t1, "out": p.stdout}


srv = subprocess.Popen([sys.executable, str(TREE / "stealth-check/server.py"), str(TREE / "stealth-check/www"),
                        str(RUN / "probe.jsonl"), "8773"])
try:
    time.sleep(0.8)
    abx("open", BASE + "/index.html?tag=r2hf")
    for i in range(TRIALS):
        abx("open", BASE + f"/v-heavyframe.html?tag=hf{i}")
        time.sleep(2)
        w = abx("wait", "--text", "never there", "--timeout", "6")
        r = abx("text", "--max", "100000")
        m = re.search(r"lag: (\{.*?\})\n", r["out"])
        gaps = [g for g in (json.loads(m.group(1))["gaps"] if m else []) if w["t0"] <= g[0] / 1000 <= w["t1"]]
        RES.append({"trial": i, "wait": w["cmd"], "text": r["cmd"], "wait_exit": w["exit"],
                    "wait_secs": round(w["t1"] - w["t0"], 2), "gaps_in_wait": len(gaps),
                    "stalled_ms_in_wait": sum(g[1] for g in gaps), "text_secs": round(r["t1"] - r["t0"], 2),
                    "text_prints_frame": "ad frame button" in r["out"]})
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    time.sleep(1)
    calls = [json.loads(l) for l in CDPLOG.read_text().splitlines()]
    for row in RES:
        for k in ("wait", "text"):
            row[f"{k}_ax_reads"] = sum(1 for c in calls if c["cmd"] == row[k] and c["kind"] == "post"
                                       and c["method"] == "Accessibility.getFullAXTree")
    (OUT / "results.json").write_text(json.dumps(RES, indent=1))
    print(json.dumps(RES, indent=1))
