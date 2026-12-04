"""Verifier edge cases for #4 (throwaway Chrome on 9335, local pages only; never 9222 / ~/.agent-chrome).

Samples `lsappinfo front` every ~0.1 s for the whole run and logs, per scenario, the frontmost bundle before, during
and after each `abx` command, so each verdict can be checked against the raw sample list (samples.json).
Scenarios:
  S1 cold launch, terminal frontmost              -> frontmost restored (repeat of coder's cold launch)
  S2 warm Chrome, NEW agent (new window via Target.createTarget newWindow/focus:false) -> no focus steal
  S3 warm Chrome, agent whose window was closed by the user (state targetId gone) -> no focus steal
  S4 late window.open 3 s after `abx click` returned -> does Chrome take the front and keep it?
"""
import json, os, re, subprocess, sys, threading, time, urllib.request
from pathlib import Path

WT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent / "edge"
S = Path(sys.argv[1])  # scratch dir
PORT, WWW_PORT = 9335, 8773
PROFILE = S / "profile"; HOME = S / "home"
OUT.mkdir(exist_ok=True); PROFILE.mkdir(parents=True, exist_ok=True); HOME.mkdir(parents=True, exist_ok=True)
SAMPLES, stop = [], threading.Event()
LOG = open(OUT / "edge.log", "w")

def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

def front():
    asn = subprocess.run(["lsappinfo", "front"], capture_output=True, text=True).stdout.strip()
    o = subprocess.run(["lsappinfo", "info", "-only", "pid", "-only", "bundleid", asn], capture_output=True, text=True).stdout
    p = re.search(r"\bpid\s*=\s*(\d+)", o); b = re.search(r'bundleID="([^"]+)"', o)
    return (int(p.group(1)) if p else None), (b.group(1) if b else None)

def chrome_pid():
    o = subprocess.run(["pgrep", "-f", f"MacOS/Google Chrome .*--user-data-dir={PROFILE}"], capture_output=True, text=True).stdout.split()
    return int(o[0]) if o else None

def monitor():
    while not stop.is_set():
        SAMPLES.append((time.time(), *front())); time.sleep(0.1)

def abx(agent, *argv):
    env = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0", ABX_AGENT=agent)
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(WT / "abx"), "abx", *argv], env=env, capture_output=True, text=True)
    t1 = time.time()
    log(f"$ ABX_AGENT={agent} abx {' '.join(argv)}  [exit {p.returncode}] [{t1-t0:.2f}s] t0={t0:.2f} t1={t1:.2f}")
    log("  stdout: " + p.stdout.strip().replace("\n", "\n          ")); p.stderr.strip() and log("  stderr: " + p.stderr.strip())
    return p, t0, t1

def chrome_front(a, b, cp):
    return [round(t, 2) for t, pid, _ in SAMPLES if a <= t <= b and pid == cp]

def report(name, t0, t1, tail, cp, expect_none_after=True):
    time.sleep(tail)
    before = [bid for t, _, bid in SAMPLES if t < t0][-1:]
    during = chrome_front(t0, t1, cp); after = chrome_front(t1, t1 + tail, cp)
    end = front()
    ok = not after and end[0] != cp
    log(f"{'PASS' if ok else 'FAIL'} {name}: before={before} chrome-front samples during={len(during)} "
        f"after (0..{tail}s)={len(after)} first_after={after[:1]} last_after={after[-1:]} front at +{tail}s={end}")
    return ok

def main():
    if subprocess.run(["nc", "-z", "127.0.0.1", str(PORT)]).returncode == 0:
        log("port 9335 busy - abort"); return 2
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(WWW_PORT), "--bind", "127.0.0.1", "-d",
                            str(Path(__file__).resolve().parent / "www")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    psrv = subprocess.Popen(["uv", "run", "--project", str(WT / "abx"), "python", str(WT / "stealth-check/server.py"),
                             str(WT / "stealth-check/www"), str(S / "probe.jsonl"), "8774"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    threading.Thread(target=monitor, daemon=True).start(); time.sleep(0.5)
    res = {}
    try:
        log(f"front before everything: {front()}")
        p, t0, t1 = abx("a", "open", f"http://127.0.0.1:8774/index.html?tag=cold"); cp = chrome_pid()
        log(f"test chrome pid={cp}")
        res["S1"] = report("S1 cold launch restores frontmost", t0, t1, 3.0, cp)
        log(f"  S1 chrome-front samples during launch: {chrome_front(t0, t1, cp)}")
        p, t0, t1 = abx("b", "open", f"http://127.0.0.1:8774/index.html?tag=second")
        res["S2"] = report("S2 new agent window in warm Chrome", t0, t1, 3.0, cp)
        # S3: the user closed agent b's window -> targetId in state no longer exists
        st = HOME / "agents" / "b.json"; d = json.loads(st.read_text())
        tid = d["targetId"]
        urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/close/{tid}").read()
        log(f"  closed agent b target {tid} via /json/close (simulates the user closing the window)")
        time.sleep(1)
        p, t0, t1 = abx("b", "snapshot")
        res["S3"] = report("S3 window closed -> abx recreates it", t0, t1, 3.0, cp)
        p, t0, t1 = abx("a", "open", f"http://127.0.0.1:{WWW_PORT}/late.html")
        p, t0, t1 = abx("a", "snapshot")
        ref = re.search(r'button "Open late" \[(e\d+)\]', p.stdout).group(1)
        p, t0, t1 = abx("a", "click", ref)
        res["S4"] = report("S4 late window.open (3 s after click) does not leave Chrome frontmost", t0, t1, 6.0, cp)
        p, t0b, t1b = abx("a", "snapshot")
        res["S4b"] = report("S4b next command after late popup gives the front back", t0b, t1b, 2.0, cp)
    finally:
        stop.set()
        (OUT / "samples.json").write_text(json.dumps(SAMPLES))
        subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"]); srv.terminate(); psrv.terminate(); time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"])
        log(f"front after cleanup: {front()}")
    log("RESULT " + json.dumps(res))
    return 0 if all(res.values()) else 1

sys.exit(main())
