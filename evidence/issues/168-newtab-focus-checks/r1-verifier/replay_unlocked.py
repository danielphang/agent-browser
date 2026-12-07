"""#168 r1 verifier: replay REAL unlocked t_abx.py runs (their recorded lsappinfo samples and command times, nothing
synthetic) through a harness's `check_focus`, to see whether the branch's step 14 agrees with main's on measured data.

For each run folder: CMDS from transcript.txt, SAMPLES from focus-samples.json, PRE_FRONT from the "frontmost before
launch" line of the run's console output, WAIT_POPUP from the #34 wait if the run has one. HARNESS_RESTORES (branch
only) is inferred from the samples: the harness restores before a command when the test Chrome is frontmost then, so
a restore is counted when the last sample before a command's t0 - 1.0 s (its restore sleep) shows the test Chrome.
Also prints, per new-tab click, every sample from its end to the next command's start, so the restore inference can
be read directly.

Usage: uv run --project abx python replay_unlocked.py <harness t_abx.py> <console.txt> <run folder> [...pairs]"""
import importlib.util
import json
import os
import re
import shlex
import sys
import tempfile
from pathlib import Path

ENTRY = re.compile(r"^\$ abx ([^\n]*)\n\[exit (-?\d+)\] \[([\d.]+)s\] \[t0=([\d.]+)\]\n--- stdout\n(.*?)--- stderr\n",
                   re.M | re.S)


def load(harness):
    os.environ["ABX_IT_BASE"] = tempfile.mkdtemp()
    sys.argv = [sys.argv[0]]
    spec = importlib.util.spec_from_file_location(f"t_abx_{abs(hash(harness))}", harness)
    t = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(t)
    return t


def replay(harness, console, run):
    t = load(harness)
    for m in ENTRY.finditer((run / "transcript.txt").read_text()):
        t0 = float(m[4])
        t.CMDS.append(t.R(tuple(shlex.split(m[1])), int(m[2]), m[5], "", t0, t0 + float(m[3])))
    t.SAMPLES.extend(tuple(s) for s in json.loads((run / "focus-samples.json").read_text()))
    pid, bundle = re.search(r"frontmost before launch: pid=(\d+) bundle=(\S+)", console.read_text()).groups()
    t.PRE_FRONT.update(pid=int(pid), bundle=bundle)
    if wait := next((c for c in t.CMDS if c.argv[:3] == ("wait", "--text", "Opener done")), None):
        t.WAIT_POPUP["cmd"] = wait
    cpid = next(cp for _, _, cp in t.SAMPLES if cp)
    inferred = []
    for c in t.CMDS[1:]:
        pre = [fp for ts, fp, _ in t.SAMPLES if ts < c.t0 - 1.0][-1:]
        if pre and pre[0] == cpid:
            inferred.append(c.t0 - 1.0)
    if hasattr(t, "HARNESS_RESTORES"):
        t.HARNESS_RESTORES.extend(inferred)
    print(f"== {run}\n   harness={harness}\n   PRE_FRONT pid={pid} bundle={bundle}; test chrome={cpid}; "
          f"{len(t.CMDS)} commands, {len(t.SAMPLES)} samples; inferred harness restores: {len(inferred)}")
    for i, c in enumerate(t.CMDS):
        if c.argv[:1] == ("click",) and "new tab:" in c.out:
            nxt = t.CMDS[i + 1].t0 if i + 1 < len(t.CMDS) else c.t1 + 3
            tail = [(round(ts - c.t1, 2), fp) for ts, fp, _ in t.SAMPLES if c.t1 <= ts <= nxt]
            print(f"   new-tab {' '.join(c.argv)}: next command starts {nxt - c.t1:.2f} s after it returns; "
                  f"(s after return, front pid) until then: {tail}")
    t.check_focus(t.CMDS[0].t1)
    for st, name, detail, _ in t.RESULTS:
        print(f"   {st} {name} — {detail}")


args = sys.argv[1:]
for h, con, run in zip(args[0::3], args[1::3], args[2::3]):
    replay(Path(h), Path(con), Path(run))
