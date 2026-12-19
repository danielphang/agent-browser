"""A mistyped ABX_MAX_WAIT (`10m`, the window syntax pacing.json caps use) on a non-paced observe command and on an
act, through the real CLI in its own process against a fake Chrome (abx_child.py). Fresh ABX_HOME, nothing paced.

Usage: python bad_max_wait.py <dir holding the abx package>"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

src, here = sys.argv[1], Path(__file__).resolve().parent
for value in ("10m", "abc"):
    for argv in (["snapshot"], ["scroll", "down"]):
        home = Path(tempfile.mkdtemp())
        (home / "agents").mkdir()
        (home / "agents" / "main.json").write_text(json.dumps({"targetId": "T"}))
        env = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {"ABX_HOME": str(home),
                                                                                   "ABX_MAX_WAIT": value}
        r = subprocess.run([sys.executable, str(here / "abx_child.py"), src, *argv], env=env, capture_output=True,
                           text=True, timeout=60)
        err = [line for line in r.stderr.splitlines() if not line.startswith(("abx from:", "cdp: "))]
        cdp = [line[5:] for line in r.stderr.splitlines() if line.startswith("cdp: ")]
        print(f"--- ABX_MAX_WAIT={value} abx {' '.join(argv)}: exit={r.returncode}")
        print("stdout line 1:", (r.stdout.splitlines() or ["(none)"])[0])
        print("stderr (fake-Chrome lines dropped):", " | ".join(err[-2:]) or "(none)")
        print("traceback:", "Traceback (most recent call last)" in r.stderr, "| CDP methods sent:", len(cdp))
