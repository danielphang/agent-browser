"""#233 spike: t_abx.py check 199 (#287 grid.html: click Row 3, then `Export all` far below) failed 1 of 3 loads in
integration run 2. Repeat its sequence on main's abx code and on this branch, interleaved so both see the same machine
load. Each side gets its own headful throwaway Chrome that abx launches (ABX_PROFILE in a temp dir, free port), as in
t_abx.py; local pages only, never 9222/9335/8771. Usage, from the worktree root:

    python3 grid_wheel.py <main abx project dir> <branch abx project dir> <www dir> <runs per side>
"""
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MAIN, BRANCH, WWW, N = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(), int(sys.argv[4])


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


RUN = Path(tempfile.mkdtemp(prefix="abx-233g-"))
WPORT = free_port()
assert WPORT != 8771
srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(RUN / "probe.jsonl"), str(WPORT)])
sides = {}
for name, proj in (("main", MAIN), ("branch", BRANCH)):
    port = free_port()
    assert port not in (9222, 9335)
    sides[name] = (proj, dict(os.environ, ABX_HOME=str(RUN / name / "home"), ABX_PORT=str(port),
                              ABX_PROFILE=str(RUN / name / "prof"), ABX_PACE="0"))


def abx(side, *argv):
    proj, env = sides[side]
    p = subprocess.run(["uv", "run", "--no-sync", "--project", str(proj), "abx", *argv], env=env, capture_output=True,
                       text=True, timeout=180)
    return p.returncode, p.stdout


fails = {"main": 0, "branch": 0}
try:
    print(f"load before: {os.getloadavg()}", flush=True)
    for i in range(N):
        for side in ("main", "branch"):
            codes = []
            for argv in (("open", f"http://127.0.0.1:{WPORT}/grid.html?tag=g{side}{i}"), ("snapshot",)):
                code, out = abx(side, *argv)
                codes.append(code)
            snap = out
            row = re.search(r'button "Row 3".* \[(e\d+)\]', snap).group(1)
            far = re.search(r'button "Export all".* \[(e\d+)\]', snap).group(1)
            code_a, _ = abx(side, "click", row)
            t0 = time.time()
            code_b, out_b = abx(side, "click", far)
            secs = time.time() - t0
            _, text = abx(side, "text")
            st = dict(re.findall(r"(\w+)=(\S*)", next((ln for ln in text.splitlines() if ln.startswith("grid=")), "")))
            ok = codes + [code_a, code_b] == [0] * 4 and st.get("grid") == "0" and st.get("clicked") == "export" \
                and int(st.get("page") or 0) > 0
            fails[side] += not ok
            print(f"run {i} {side:6s} {'PASS' if ok else 'FAIL'} far click exit={code_b} ({secs:.1f}s) "
                  f"line1={out_b.splitlines()[0] if out_b else ''!r} state={st} load1={os.getloadavg()[0]:.1f}",
                  flush=True)
    print(f"failures: main {fails['main']}/{N}, branch {fails['branch']}/{N}; load after: {os.getloadavg()}")
finally:
    for name in sides:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / name / 'prof'}"])
    srv.kill()
    time.sleep(1)
    shutil.rmtree(RUN, ignore_errors=True)
