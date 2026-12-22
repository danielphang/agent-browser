"""Verifier r1 (#349): on a 16 000-element page (r1-coder's big.html plus a timer that enables Continue `en` ms after
load and logs `enabled at <Date.now()>`), does `wait --ref <Continue> --state enabled --timeout 8` see a change that
comes ~3 s into the wait, before its timeout? usage: repro.py <abx project> <scratch>; 3 fresh loads."""
import json, os, re, subprocess, sys, time
P, S = sys.argv[1:3]
env = dict(os.environ, ABX_PORT="9345", ABX_PROFILE=f"{S}/profile", ABX_HOME=f"{S}/home", ABX_PACE="0", ABX_AGENT="v349")


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", P, "abx", *a], env=env, capture_output=True, text=True)
    return p, t0, time.time()


for i in range(3):
    o, ot0, _ = abx("open", f"http://127.0.0.1:8790/bigen.html?en=7000&t=v{i}")
    snap, _, _ = abx("snapshot", "--find", "Continue")
    ref = re.search(r'button "Continue" \(disabled\) \[(e\d+)\]', snap.stdout)
    if not ref:
        print(json.dumps({"trial": i, "error": "Continue not disabled at snapshot", "snap": snap.stdout[-300:]}))
        continue
    w, t0, t1 = abx("wait", "--ref", ref[1], "--state", "enabled", "--timeout", "8")
    after, _, _ = abx("snapshot", "--find", "Continue")
    txt, _, _ = abx("text")
    m = re.search(r"enabled at (\d+)", txt.stdout)
    at = int(m[1]) if m else None
    print(json.dumps({"trial": i, "ref": ref[1], "wait_exit": w.returncode, "wait_line1": (w.stdout or w.stderr).splitlines()[0],
                      "wait_start_ms_before_change": at and round(at - t0 * 1000),
                      "wait_end_ms_after_change": at and round(t1 * 1000 - at),
                      "snapshot_after": [l for l in after.stdout.splitlines() if "Continue" in l]}), flush=True)
