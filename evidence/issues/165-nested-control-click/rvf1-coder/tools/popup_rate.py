"""#165 rvf1: the t_abx #34 check alone (open waitpopup.html, snapshot, click "Open during wait", wait --text, snapshot),
N times per abx version, rotating the order, each with a fresh throwaway profile and a visible Chrome that abx launches on
port 9363 (never 9222/9333-9335). Local probe page only (stealth-check/www via server.py on 127.0.0.1:8799).
argv: <worktree> <out file> <trials per version> <label>=<abx dir> ...
A trial passes as t_abx's check does: the click and the wait print no `new tab:`, the next snapshot prints the popup's.
"""
import os, re, signal, subprocess, sys, tempfile, time
from pathlib import Path

ROOT, OUT, N = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3])
VERSIONS = [a.split("=", 1) for a in sys.argv[4:]]
WEB, PORT = 8799, 9363
BASE = f"http://127.0.0.1:{WEB}"
SC = ROOT / "stealth-check"
tmp = Path(tempfile.mkdtemp(prefix="abx-popup-rate-"))
log = tmp / "probe.jsonl"; log.touch(); hdr = tmp / "headers.jsonl"; hdr.touch()
srv = subprocess.Popen([sys.executable, str(SC / "server.py"), str(SC / "www"), str(log), str(WEB), str(hdr)])
time.sleep(1)


def abx(abx_dir, env, *a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", abx_dir, "abx", *a], env=env, capture_output=True, text=True,
                       timeout=60, cwd=ROOT)
    return p.returncode, p.stdout, time.time() - t0


def trial(label, abx_dir, i):
    run = tmp / f"{label}-{i}"
    env = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(run / "profile"), ABX_HOME=str(run / "home"),
               ABX_PACE="0", ABX_AGENT="it")
    (run / "home").mkdir(parents=True)
    try:
        abx(abx_dir, env, "open", BASE + "/waitpopup.html")
        _, s, _ = abx(abx_dir, env, "snapshot")
        m = re.search(r'button "Open during wait" \[(e\d+)\]', s)
        cc, co, cs = abx(abx_dir, env, "click", m.group(1) if m else "e0")
        wc, wo, ws = abx(abx_dir, env, "wait", "--text", "Opener done", "--timeout", "15")
        nc, no, _ = abx(abx_dir, env, "snapshot")
        ok = cc == 0 and "new tab:" not in co and wc == 0 and "new tab:" not in wo and nc == 0 and \
            f"new tab: {BASE}/waitpopup.html?popup=1" in no
        return f"{label} #{i}: {'PASS' if ok else 'FAIL'} click exit={cc} ({cs:.1f}s) wait exit={wc} ({ws:.1f}s) " \
               f"next snapshot new tab={'new tab:' in no}"
    finally:
        pids = subprocess.run(["pgrep", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True,
                              text=True).stdout.split()
        for pid in pids:
            try:
                os.kill(int(pid), signal.SIGTERM)
            except ProcessLookupError:
                pass
        time.sleep(1.5)


try:
    with OUT.open("w") as f:
        f.write(f"# {' '.join(sys.argv)}\n# front app at start: " + subprocess.run(
            "lsappinfo info -only bundleid \"$(lsappinfo front)\"", shell=True, capture_output=True,
            text=True).stdout.strip() + "\n")
        tally = {label: 0 for label, _ in VERSIONS}
        for i in range(N):
            for label, abx_dir in VERSIONS[i % len(VERSIONS):] + VERSIONS[:i % len(VERSIONS)]:
                line = trial(label, abx_dir, i)
                tally[label] += line.split(": ")[1].startswith("PASS")
                print(line, flush=True); f.write(line + "\n"); f.flush()
        summary = "SUMMARY " + ", ".join(f"{label} {n}/{N} PASS" for label, n in tally.items())
        print(summary); f.write(summary + "\n")
finally:
    srv.terminate()
