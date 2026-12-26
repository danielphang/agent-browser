"""rf1 coder: run check_shop with its `type ... 150` (the Maximum price) through spin_abx.py, so the click lands on
the field's spin-up arrow in both journey runs. Every other command is t_abx's own `abx`.

    ABX_IT_CDP_PORT=9351 ABX_IT_WEB_PORT=8872 ABX_IT_BASE=<dir> uv run --project abx python \
        evidence/issues/359-shop-journey/r1-coder/run_check.py <tree> <this file>:shop

<tree> is the worktree (the fix) or a `git archive` export of the r1 head (3a214612)."""
import subprocess
import time
from pathlib import Path

SPIN = Path(__file__).resolve().with_name("spin_abx.py")


def shop(t):
    own = t.abx

    def abx(*a, timeout=120, env=None):
        if a[:1] != ("type",) or a[2:3] != ("150",):
            return own(*a, timeout=timeout, env=env)
        t0 = time.time()
        p = subprocess.run(["uv", "run", "--project", str(t.ABX), "python", str(SPIN), *a], env=env or t.ENV,
                           capture_output=True, text=True, timeout=timeout, cwd=t.ROOT)
        r = t.R(a, p.returncode, p.stdout, p.stderr, t0, time.time())
        t.CMDS.append(r)
        print(f"spun: abx {' '.join(a)} -> exit {p.returncode} stdout={p.stdout.strip()!r} stderr={p.stderr.strip()!r}")
        return r

    t.abx = abx
    t.check_shop()
    for p in sorted(t.latest_per_page(), key=lambda p: p["wall"]):
        if p["page"] == "/shop/index.html":
            x = p["x"]
            steps = [e for e in x.get("inputEv", []) if e["ty"] == "input" and not e.get("it")]
            print(f"probe {p.get('tag')}: type's click {[(c['el'], c['dx'], c['dy']) for c in x['clicks'][4:5]]} "
                  f"input events with no inputType={len(steps)} "
                  f"change values={[c['value'] for c in x['changes'] if c['ty'] == 'change']}")
