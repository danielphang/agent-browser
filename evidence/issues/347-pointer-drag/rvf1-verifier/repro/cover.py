"""#347 rvf1 verifier: `drag <Source card> --to <Half target>` where a fixed banner covers part or all of the target
(www/cover.html?case=<case>; the cases are listed there). Each run: fresh `abx open`, `snapshot`, `drag`, `snapshot`;
records the exit, the first output line and the page's `Dropped on: ...; presses: N` line.

    uv run --project <abx project> python cover.py <abx project dir> <case>:<runs> [<case>:<runs> ...]

Ports: CDP 9347, web 8790 (lane ad hoc range). Serves only this folder's www/ with python's http.server."""
import os, re, subprocess, sys, tempfile, time, json
from pathlib import Path

proj, plan = Path(sys.argv[1]).resolve(), [(c, int(n)) for c, n in (a.split(":") for a in sys.argv[2:])]
CDP_PORT, WEB_PORT = 9347, 8790
scratch = Path(tempfile.mkdtemp(prefix="v347rvf1v-"))
env = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(scratch / "profile"), ABX_HOME=str(scratch / "home"),
           ABX_PACE="0", ABX_AGENT="v347rvf1v")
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
    for case, runs in plan:
        for i in range(runs):
            abx("open", f"http://127.0.0.1:{WEB_PORT}/cover.html?case={case}&r={i}")
            _, s = abx("snapshot")
            code, out = abx("drag", ref(s, "Source card"), "--to", ref(s, "Half target"))
            _, after = abx("snapshot")
            seen = next((m[1] for m in re.finditer(r'"(Dropped on: [\w-]+; presses: \d+)"', after)), None)
            print(json.dumps({"case": case, "run": i, "exit": code, "line1": out.splitlines()[0] if out else "",
                              "page": seen}), flush=True)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={scratch / 'profile'}"], capture_output=True)
