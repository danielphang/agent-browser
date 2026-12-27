"""Run check_shop on shop/index.html as committed and with the result list's min-height removed, and print what the
probe on each index.html load saw: scrolls with no wheel in the second before (the C7/C11 probe-wide check counts these),
wheels, scrollY and the viewport size.

    uv run --project abx python <this file> <worktree>   (lane ports: CDP 9351, web 8881, base $TMPDIR/abx-it-359)"""
import os
import subprocess
import sys
from pathlib import Path


def report(t):
    t.check_shop()
    t.time.sleep(1.5)
    for line in t.latest_per_page():
        if line["page"] == "/shop/index.html":
            x = line["x"]
            print(f"PROBE {line['tag']}: scrollNoWheel={x['scrollNoWheel']} noWheelLog={x['noWheelLog']} "
                  f"wheels={x['wheels']} scrollY={line['scrollY']} inner={line['inner']}", flush=True)


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    page = root / "stealth-check" / "www" / "shop" / "index.html"
    here = Path(__file__).resolve().parent
    original = page.read_text()
    env = dict(os.environ, ABX_IT_CDP_PORT="9351", ABX_IT_WEB_PORT="8881",
               ABX_IT_BASE=str(Path(os.environ["TMPDIR"]) / "abx-it-359"))
    old = ";min-height:576px"
    assert original.count(old) == 1
    try:
        for name, text in (("as committed", original), ("min-height removed", original.replace(old, ""))):
            page.write_text(text)
            p = subprocess.run(["uv", "run", "--project", str(root / "abx"), "python", str(here / "run_check.py"),
                                str(root), f"{Path(__file__).resolve()}:report"], env=env, capture_output=True,
                               text=True, cwd=root)
            print(f"== {name}: exit {p.returncode}", flush=True)
            for line in p.stdout.splitlines():
                if line.startswith(("PROBE", "PASS", "FAIL")):
                    print("   " + line[:300], flush=True)
    finally:
        page.write_text(original)
