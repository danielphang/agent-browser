"""rf1 coder: reproduce V1 (#412) on demand and show what `type --clear` does after the same click.

    ABX_IT_CDP_PORT=9351 ABX_IT_WEB_PORT=8872 ABX_IT_BASE=$TMPDIR/abx-it-359c uv run --project abx python \
        evidence/issues/359-shop-journey/r1-coder/run_check.py . evidence/issues/359-shop-journey/rf1-coder/repro_spinner.py:repro

For each of 4 fresh loads of shop/index.html: open, snapshot, then `type <Maximum price> 150` through spin_abx.py
(the click lands on the field's spin-up arrow), twice as check_shop's r1 line types it and twice with `--clear`.
A snapshot after reads the field's value; the probe's record of the load gives the click's offset from the field's
centre, the input events with no inputType (a spin-button step fires one) and every change value."""
import re
import subprocess
from pathlib import Path

SPIN = Path(__file__).with_name("spin_abx.py")
ARMS = [("no flag", []), ("no flag", []), ("--clear", ["--clear"]), ("--clear", ["--clear"])]


def repro(t):
    got = []
    for i, (arm, flags) in enumerate(ARMS):
        o = t.abx("open", f"{t.BASE}/shop/index.html?tag=spin{i}")
        s = t.abx("snapshot")
        r = t.ref(s.out, "spinbutton", "Maximum price") or "e0"
        p = subprocess.run(["uv", "run", "--project", str(t.ABX), "python", str(SPIN), "type", r, "150", *flags],
                           env=t.ENV, cwd=t.ROOT, capture_output=True, text=True, timeout=120)
        after = t.abx("snapshot")
        m = re.search(r'spinbutton "Maximum price" = "([^"]*)"', after.out)
        got.append((i, arm, p.returncode, m and m[1]))
        print(f"spin{i} [{arm}]: open exit {o.code}; type {r} 150 {' '.join(flags)} -> exit {p.returncode} "
              f"stdout={p.stdout.strip()!r} stderr={p.stderr.strip()!r}; snapshot value={m and m[1]!r}")
    t.wait_for(lambda: len([p for p in t.latest_per_page() if str(p.get("tag", "")).startswith("spin")]) >= len(ARMS))
    for p in sorted(t.latest_per_page(), key=lambda p: p["wall"]):
        if not str(p.get("tag", "")).startswith("spin"):
            continue
        clicks = [(c.get("el"), c.get("dx"), c.get("dy")) for c in p["x"].get("clicks", [])]
        changes = [c["value"] for c in p["x"].get("changes", []) if c["ty"] == "change"]
        steps = [e for e in p["x"].get("inputEv", []) if e["ty"] == "input" and not e.get("it")]
        print(f"probe {p['tag']}: clicks={clicks} input events with no inputType={len(steps)} change values={changes}")
    for arm in ("no flag", "--clear"):
        rows = [g for g in got if g[1] == arm]
        print(f"RESULT [{arm}]: exits {[g[2] for g in rows]}, values {[g[3] for g in rows]}")
