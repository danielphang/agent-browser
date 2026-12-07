"""V1/V3 re-check: ABX_MAX_WAIT values through the real CLI in its own process against a fake Chrome
(../r1-verifier/abx_child.py). Fresh ABX_HOME per run, nothing paced. Bad values (10m, abc, nan, -1, empty) must give
an `error: ABX_MAX_WAIT` line, exit 2, no traceback and no CDP; good values (0, 30, inf, unset) must reach Chrome.

Usage: python max_wait_values.py <dir holding the abx package>"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

src = sys.argv[1]
child = Path(__file__).resolve().parent.parent / "r1-verifier" / "abx_child.py"
for value in ("10m", "abc", "nan", "-1", "", "0", "30", "inf", None):
    for argv in (["snapshot"], ["open", "http://127.0.0.1:1/"]):
        home = Path(tempfile.mkdtemp())
        (home / "agents").mkdir()
        (home / "agents" / "main.json").write_text(json.dumps({"targetId": "T"}))
        env = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")} | {"ABX_HOME": str(home)}
        if value is not None:
            env["ABX_MAX_WAIT"] = value
        r = subprocess.run([sys.executable, str(child), src, *argv], env=env, capture_output=True, text=True,
                           timeout=60)
        cdp = [line[5:] for line in r.stderr.splitlines() if line.startswith("cdp: ")]
        shown = "(unset)" if value is None else repr(value)
        print(f"--- ABX_MAX_WAIT={shown} abx {' '.join(argv)}: exit={r.returncode}")
        print("  stdout line 1:", (r.stdout.splitlines() or ["(none)"])[0])
        print("  traceback:", "Traceback (most recent call last)" in r.stderr, "| CDP methods sent:", len(cdp),
              "| pacing.json written:", (home / "pacing.json").exists())
