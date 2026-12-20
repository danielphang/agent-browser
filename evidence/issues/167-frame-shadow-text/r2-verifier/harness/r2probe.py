"""#167 r2 verifier: the fix wave's new paths on local pages, one tree (main's code or the branch).
Usage: python3 r2probe.py <tree> <outdir> [trials]. Throwaway Chrome on 9335 (own profile), server 127.0.0.1:8773.
N1-N4: frames listed by a running `wait` that then navigate (rf1 keeps their Tabs across listings).
N5: a cross-site iframe added inside an existing same-origin frame (FRAMES_SEEN_JS on the top page cannot see it) on a
heavy (~16 000-element) page and on a light one: how long after it is added does `wait` find its text?"""
import json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

TREE, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
TRIALS = int(sys.argv[3]) if len(sys.argv) > 3 else 3
OUT.mkdir(parents=True, exist_ok=True)
DRIVE = Path(__file__).resolve().parent / "drive.py"
WEB, BASE = 8773, "http://127.0.0.1:8773"
RUN = Path(tempfile.mkdtemp(prefix="r2v167-", dir=os.environ.get("V167_TMP")))
(RUN / "profile").mkdir(); (RUN / "home").mkdir()
CDPLOG = OUT / "cdp.jsonl"; CDPLOG.write_text("")
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="r2v167", V167_CDPLOG=str(CDPLOG))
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
            f"[t0={t0:.3f} t1={t1:.3f}]\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n")
    T.flush()
    return {"cmd": cmd, "exit": p.returncode, "t0": t0, "t1": t1, "out": p.stdout}


def stamp(out, pat):
    m = re.search(pat + r" (\d+)", out)
    return int(m.group(1)) / 1000 if m else None


srv = subprocess.Popen([sys.executable, str(TREE / "stealth-check/server.py"), str(TREE / "stealth-check/www"),
                        str(RUN / "probe.jsonl"), str(WEB)])
try:
    time.sleep(0.8)
    abx("open", BASE + "/index.html?tag=r2")
    for name in ("ss", "xx", "sx", "xs"):
        abx("open", BASE + f"/v-framenav.html?tag={name}&at=2500")
        w = abx("wait", "--text", f"{name}new frame button", "--timeout", "10")
        r = abx("text", "--max", "4000")
        nav = stamp(r["out"], "frames navigated")
        RES.append({"row": f"N {name}: frame navigates 2.5 s after load", "wait": w["cmd"], "exit": w["exit"],
                    "secs": round(w["t1"] - w["t0"], 2),
                    "returned_after_nav_s": round(w["t1"] - nav, 3) if nav else None,
                    "text_has_new": f"{name}new frame button" in r["out"]})
    for heavy in ("1", "0"):
        for i in range(TRIALS if heavy == "1" else 1):
            abx("open", BASE + f"/v-heavynest.html?tag=n{heavy}{i}&heavy={heavy}&nest={2500 + 300 * i}")
            w = abx("wait", "--text", "nested frame button", "--timeout", "20")
            r = abx("text", "--max", "300")
            added = stamp(r["out"], "nested added")
            RES.append({"row": f"N5 nested late frame, {'heavy' if heavy == '1' else 'light'} page", "wait": w["cmd"],
                        "exit": w["exit"], "secs": round(w["t1"] - w["t0"], 2),
                        "returned_after_add_s": round(w["t1"] - added, 3) if added else None})
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    time.sleep(1)
    calls = [json.loads(l) for l in CDPLOG.read_text().splitlines()]
    for row in RES:
        mine = [c["method"] for c in calls if c["cmd"] == row["wait"] and c["kind"] == "post"]
        row["cdp_counts"] = {m: mine.count(m) for m in sorted(set(mine))}
    (OUT / "results.json").write_text(json.dumps(RES, indent=1))
    (OUT / "cdp-methods.txt").write_text("\n".join(sorted({c["method"] for c in calls})) + "\n")
    print(json.dumps([{k: v for k, v in r.items() if k != "cdp_counts"} for r in RES], indent=1))
