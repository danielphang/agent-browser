"""#347 rvf1 coder (from r2-verifier/repro/partial.py): `drag --to` a target (y 100-180) under a fixed banner (y 60-170).
Only its bottom 10 px show, below every first point. Each run: fresh `abx open`, `snapshot`, `drag <Source card> --to <Half target>`, `snapshot`;
records the exit, first output line and the page's `Dropped on:` line.

    uv run --project <abx project> python partial.py <abx project dir> <label> <runs>

Ports: CDP 9343, web 8790 (lane ad hoc range). Serves only this folder's www/ with python's http.server."""
import os, re, subprocess, sys, tempfile, time, json
from pathlib import Path

proj, label, runs = Path(sys.argv[1]).resolve(), sys.argv[2], int(sys.argv[3])
CDP_PORT, WEB_PORT = 9343, 8790
scratch = Path(tempfile.mkdtemp(prefix=f"v347rvf1-{label}-"))
env = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(scratch / "profile"), ABX_HOME=str(scratch / "home"),
           ABX_PACE="0", ABX_AGENT="v347rvf1")
REF = re.compile(r'^\s*- (\S+) "(.*?)".*?\[((?:f\d+)?e\d+)\]')


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(proj), "abx", *a], env=env, capture_output=True, text=True,
                       timeout=120)
    return p.returncode, (p.stdout + p.stderr).strip()


def ref(snap, name):
    return next((m[3] for line in snap.splitlines() if (m := REF.match(line)) and m[2] == name), "e0")


www = Path(__file__).parent / "www"
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(WEB_PORT), "--bind", "127.0.0.1", "-d", str(www)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(0.7)
    for i in range(runs):
        abx("open", f"http://127.0.0.1:{WEB_PORT}/strip.html?r={i}")
        _, s = abx("snapshot")
        code, out = abx("drag", ref(s, "Source card"), "--to", ref(s, "Half target"))
        _, after = abx("snapshot")
        dropped = next((m[1] for m in re.finditer(r'"(Dropped on: [\w-]+)"', after)), None)
        print(json.dumps({"label": label, "run": i, "exit": code, "line1": out.splitlines()[0] if out else "",
                          "dropped": dropped}), flush=True)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
