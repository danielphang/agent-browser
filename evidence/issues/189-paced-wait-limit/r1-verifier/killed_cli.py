"""#189 killed-wait reproduction through the real CLI in real processes on the real clock. The user cap is
{"*": {"1h": 1}} and one act ran on paced.test 10 s ago. The agent runs `abx open https://paced.test/` three times;
its tool kills a command after KILL_S seconds (SIGKILL, as a tool timeout does; KILL_S stands in for the 600 s cap,
which only has to be shorter than the wait). Chrome is fake (abx_child.py), so nothing launches and nothing is fetched.

Usage: python killed_cli.py <dir holding the abx package> [ABX_MAX_WAIT]"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

KILL_S = 5
src, here = sys.argv[1], Path(__file__).resolve().parent
home = Path(tempfile.mkdtemp())
(home / "agents").mkdir()
(home / "agents" / "main.json").write_text(json.dumps({"targetId": "T"}))
t0 = time.time()
(home / "pacing.json").write_text(json.dumps({"caps": {"*": {"1h": 1}}, "next": {"paced.test": t0 - 5},
                                              "hist": {"paced.test": [t0 - 10]}}))
env = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {"ABX_HOME": str(home)}
if len(sys.argv) > 2:
    env["ABX_MAX_WAIT"] = sys.argv[2]
print(f"src={src} ABX_MAX_WAIT={env.get('ABX_MAX_WAIT', '(unset)')} t0={t0:.0f}; seeded hist=[-10] (s from t0)")
for attempt in (1, 2, 3):
    before = (home / "pacing.json").read_bytes()
    start = time.time()
    try:
        r = subprocess.run([sys.executable, str(here / "abx_child.py"), src, "open", "https://paced.test/"], env=env,
                           capture_output=True, text=True, timeout=KILL_S)
        how, out, err = f"exit={r.returncode}", r.stdout, r.stderr
    except subprocess.TimeoutExpired as e:
        how = f"KILLED (SIGKILL) after {KILL_S}s"
        out, err = (e.stdout or b"").decode(), (e.stderr or b"").decode()
    st = json.loads((home / "pacing.json").read_text())
    hist = [round(x - t0) for x in st.get("hist", {}).get("paced.test", [])]
    print(f"\n--- attempt {attempt} at t0+{start - t0:.1f}s: {how} after {time.time() - start:.1f}s")
    print("stdout:", out.strip().replace("\n", " | ") or "(none)")
    print("stderr:", err.strip().replace("\n", " | ") or "(none)")
    print(f"pacing.json unchanged: {before == (home / 'pacing.json').read_bytes()}; hist (s from t0)={hist}; "
          f"next (s from t0)={st['next']['paced.test'] - t0:.0f}")
log = sorted((home / "runs").glob("*/actions.jsonl"))
print("\nactions.jsonl rows:", *(log[0].read_text().splitlines() if log else ["(none)"]), sep="\n")
