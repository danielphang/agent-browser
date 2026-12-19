"""#163 r1 verifier: commands t_abx.py checks 104/105 do not run (back, hover, scroll, press, screenshot, wait,
snapshot --find, text --max) on the local cutemoji.html, throwaway Chrome on 9335, local server on 8773.
Usage (from a tree root): uv run --project abx python <this file> <tree root> <scratch dir>
Prints, per command: exit code, line 1, actions.jsonl rows added, the cut line if shown, stderr tail."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT, SCRATCH = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
PORT, WEB = 9335, 8773
assert PORT not in (9222, 9333, 9334)
PROFILE, HOME = SCRATCH / "profile", SCRATCH / "home"
for d in (PROFILE, HOME):
    d.mkdir(parents=True, exist_ok=True)
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0", ABX_AGENT="vr")
BASE = f"http://127.0.0.1:{WEB}"
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(ROOT / "stealth-check/www"),
                        str(SCRATCH / "probe.jsonl"), str(WEB)])


def rows():
    return sum(len(f.read_text().splitlines()) for f in (HOME / "runs").glob("*/actions.jsonl"))


def abx(*a):
    before = rows()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, errors="backslashreplace", timeout=120)
    cut = next((ln.strip() for ln in p.stdout.splitlines() if "noodles" in ln), None)
    line1 = p.stdout.splitlines()[0] if p.stdout else ""
    print(json.dumps({"cmd": ["abx", *a], "exit": p.returncode, "line1": line1, "rows_added": rows() - before,
                      "cut_line": cut, "stderr_tail": p.stderr.strip()[-160:]}, ensure_ascii=False), flush=True)
    return p


def ref(out, role, name):
    for ln in out.splitlines():
        if f'{role} "{name}"' in ln and "[" in ln:
            return ln.rsplit("[", 1)[1].rstrip("]")


try:
    time.sleep(0.5)
    abx("open", f"{BASE}/cutemoji.html?tag=cutbody")
    s = abx("snapshot", "--find", "noodles")
    abx("text", "--max", "19")
    abx("wait", "--text", "noodles", "--timeout", "5")
    abx("open", f"{BASE}/cutemoji.html?tag=cuttitle")
    s = abx("snapshot")
    abx("hover", ref(s.stdout, "button", "Send reply") or "e0")
    abx("scroll", "down", "200")
    abx("press", "Tab")
    abx("screenshot", str(SCRATCH / "shot.png"))
    abx("open", f"{BASE}/page2.html?tag=vr")
    abx("back")
finally:
    srv.kill()
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
    time.sleep(2)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
