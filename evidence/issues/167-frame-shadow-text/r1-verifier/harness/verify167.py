"""#167 verifier reproduction: the same abx commands against local pages, on one tree (main's code or the branch).
Usage: python3 verify167.py <tree> <outdir>. Throwaway Chrome on 9335 (own profile), server on 127.0.0.1:8773."""
import json, os, re, subprocess, sys, tempfile, time
from pathlib import Path

TREE, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
DRIVE = Path(__file__).resolve().parent / "drive.py"
WEB, CDP_PORT = 8773, 9335
BASE = f"http://127.0.0.1:{WEB}"
RUN = Path(tempfile.mkdtemp(prefix="v167-", dir=os.environ.get("V167_TMP")))
PROFILE, HOME = RUN / "profile", RUN / "home"
PROFILE.mkdir(); HOME.mkdir()
CDPLOG = OUT / "cdp.jsonl"
CDPLOG.write_text("")
ENV = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0",
           ABX_AGENT="v167", V167_CDPLOG=str(CDPLOG))
T = (OUT / "transcript.txt").open("w")
RES = []
n = 0


def abx(*a, timeout=120):
    global n
    n += 1
    env = dict(ENV, V167_CMD=f"{n}:{' '.join(a)}")
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(TREE / "abx"), "python", str(DRIVE), *a], env=env,
                       capture_output=True, text=True, timeout=timeout, cwd=TREE)
    dt = time.time() - t0
    T.write(f"$ abx {' '.join(repr(x) if ' ' in x else x for x in a)}\n[exit {p.returncode}] [{dt:.2f}s]\n"
            f"--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n")
    T.flush()
    return p.returncode, p.stdout, p.stderr, dt, env["V167_CMD"]


def rec(name, r, **extra):
    code, out, err, dt, cmd = r
    RES.append({"name": name, "cmd": cmd, "exit": code, "secs": round(dt, 2), "out": out, "err": err[-400:], **extra})


srv = subprocess.Popen([sys.executable, str(TREE / "stealth-check/server.py"), str(TREE / "stealth-check/www"),
                        str(RUN / "probe.jsonl"), str(WEB), str(RUN / "headers.jsonl")])
try:
    time.sleep(0.8)
    rec("launch", abx("open", BASE + "/index.html?tag=v167"))
    # R0 frames.html: text only in the page -> how much listing does wait do?
    abx("open", BASE + "/frames.html?tag=v0")
    rec("R0 wait top-only text", abx("wait", "--text", "Top button", "--timeout", "5"))
    rec("R0 text frames.html", abx("text"))
    # R1 late cross-site iframe + late same-origin frame text
    abx("open", BASE + "/frames.html?tag=v1&late=1500")
    rec("R1 wait late frame", abx("wait", "--text", "late frame button", "--timeout", "10"))
    rec("R1 wait late same text", abx("wait", "--text", "same tee times loaded", "--timeout", "10"))
    rec("R1 text", abx("text"))
    # R2 shadow.html
    abx("open", BASE + "/shadow.html?tag=v2")
    rec("R2 wait shadow", abx("wait", "--text", "3 tee times found", "--timeout", "10"))
    rec("R2 wait nested shadow", abx("wait", "--text", "Nested note ready", "--timeout", "10"))
    rec("R2 text", abx("text"))
    # R3 iframe inside an open shadow root, late text in it
    abx("open", BASE + "/v-shadowframe.html?tag=v3")
    rec("R3 wait shadowed frame late text", abx("wait", "--text", "shadowed tee times loaded", "--timeout", "10"))
    rec("R3 text", abx("text"))
    # R4 slots
    abx("open", BASE + "/v-slot.html?tag=v4")
    rec("R4 text slots", abx("text"))
    rec("R4 wait slotted fallback", abx("wait", "--text", "Unfilled fallback shows", "--timeout", "3"))
    # R5 a page navigating every 250 ms (frames torn down) while waiting for text that never comes
    abx("open", BASE + "/v-navloop.html?tag=v5")
    rec("R5 wait through nav loop", abx("wait", "--text", "never there", "--timeout", "4"))
    rec("R5 wait through nav loop, frame text", abx("wait", "--text", "loopx frame button", "--timeout", "6"))
    # R6 search page -> results page whose widget iframe comes late
    abx("open", BASE + "/v-navresult.html?tag=v6")
    rec("R6 wait across navigation, late frame", abx("wait", "--text", "late frame button", "--timeout", "12"))
    # R7 12 cross-site iframes
    abx("open", BASE + "/v-many.html?tag=v7")
    time.sleep(1.5)
    rec("R7 text 12 frames", abx("text"))
    rec("R7 wait last frame", abx("wait", "--text", "f11 frame button", "--timeout", "10"))
    rec("R7 wait never (5 s)", abx("wait", "--text", "never there", "--timeout", "5"))
    # R8 heavy frameless page: text cost and what a page sees while abx waits
    abx("open", BASE + "/v-heavy.html?tag=v8")
    time.sleep(2)
    rec("R8 text heavy (before)", abx("text", "--max", "60"))
    rec("R8 wait never (5 s)", abx("wait", "--text", "never there", "--timeout", "5"))
    rec("R8 text heavy (after wait)", abx("text", "--max", "60"))
    rec("R8 text heavy again", abx("text", "--max", "60"))
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"])
    time.sleep(1)
    calls = [json.loads(l) for l in CDPLOG.read_text().splitlines()]
    for r in RES:
        mine = [c["method"] for c in calls if c["cmd"] == r["cmd"]]
        r["cdp_counts"] = {m: mine.count(m) for m in sorted(set(mine))}
    (OUT / "results.json").write_text(json.dumps(RES, indent=1))
    (OUT / "cdp-methods.txt").write_text("\n".join(sorted({c["method"] for c in calls})) + "\n")
    print(f"run dir {RUN}; {len(RES)} records -> {OUT}")
