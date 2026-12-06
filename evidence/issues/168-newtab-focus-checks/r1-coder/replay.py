"""#168 dry check on recorded data. Replays the commands of a recorded full t_abx.py run through the harness's focus
checks (`check_focus`), with lsappinfo samples at the recorded times but the test Chrome frontmost during each new-tab
click and during the #34 wait, as every unlocked run measured (`stole=True`). The recorded runs that include the #106
leave-guard checks were all locked, so their own samples show only loginwindow.

--left N: abx leaves Chrome in front after the N-th new-tab click until the harness's own restore before the next
command (0.25 s later), the case the restored-after check must fail.

Usage, from the worktree root: uv run --project abx python <this file> <transcript.txt> [--left N]"""
import argparse
import importlib.util
import json
import os
import re
import shlex
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ap = argparse.ArgumentParser()
ap.add_argument("transcript", type=Path)
ap.add_argument("--left", type=int)
a = ap.parse_args()

os.environ["ABX_IT_BASE"] = tempfile.mkdtemp()
sys.argv = [sys.argv[0]]
spec = importlib.util.spec_from_file_location("t_abx_replay", ROOT / "stealth-check" / "t_abx.py")
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)

ENTRY = re.compile(r"^\$ abx ([^\n]*)\n\[exit (-?\d+)\] \[([\d.]+)s\] \[t0=([\d.]+)\]\n--- stdout\n(.*?)--- stderr\n",
                   re.M | re.S)
for m in ENTRY.finditer(a.transcript.read_text()):
    t0 = float(m[4])
    t.CMDS.append(t.R(tuple(shlex.split(m[1])), int(m[2]), m[5], "", t0, t0 + float(m[3])))
newtabs = [c for c in t.CMDS if c.argv[:1] == ("click",) and "new tab:" in c.out]
wait = next(c for c in t.CMDS if c.argv[:3] == ("wait", "--text", "Opener done"))
t.WAIT_POPUP["cmd"] = wait

front = [(c.t0 + 0.5, c.t1 - 0.3) for c in newtabs] + [(wait.t0 + 4.0, wait.t1)]
if a.left is not None:
    left = newtabs[a.left]
    front.append((left.t1 - 0.3, left.t1 + 0.25))
    if hasattr(t, "HARNESS_RESTORES"):
        t.HARNESS_RESTORES.append(left.t1 + 0.1)
recorded = json.loads((a.transcript.parent / "focus-samples.json").read_text())
operator = recorded[0][1]
chrome_pid = next(cp for _, _, cp in recorded if cp)
t.SAMPLES.extend((ts, chrome_pid if any(x <= ts <= y for x, y in front) else operator, cp) for ts, _, cp in recorded)
t.PRE_FRONT.update(pid=operator, bundle="com.example.operator-app")

print(f"replayed {len(t.CMDS)} commands, {len(t.SAMPLES)} samples from {a.transcript}")
print(f"new-tab clicks: {[(' '.join(c.argv), round(c.t0 - t.CMDS[0].t0, 1)) for c in newtabs]}; "
      f"#34 wait at {round(wait.t0 - t.CMDS[0].t0, 1)} s; left in front after: "
      f"{'n/a' if a.left is None else ' '.join(newtabs[a.left].argv) + f' #{a.left}'}")
t.check_focus(t.CMDS[0].t1)
print(t.summary(t.RESULTS, t.exit_code(t.RESULTS)))
