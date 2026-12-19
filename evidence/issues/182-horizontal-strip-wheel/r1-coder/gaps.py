#!/usr/bin/env python3
"""#182 coder: clicks on r1-coder/pages/strip-gaps.html (layouts outside this change) in a throwaway Chrome (port
9335, scratch profile, server on 8783 serving a copy of stealth-check/www plus the page). Run from the worktree root:

    uv run --project abx python evidence/issues/182-horizontal-strip-wheel/r1-coder/gaps.py
"""
import importlib.util
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("repro", HERE / "repro.py")
repro = importlib.util.module_from_spec(spec)
spec.loader.exec_module(repro)
repro.WEB, repro.BASE = 8783, "http://127.0.0.1:8783"


def main():
    shutil.copytree(repro.ROOT / "stealth-check/www", repro.WWW)
    shutil.copy(HERE / "pages/strip-gaps.html", repro.WWW)
    srv = subprocess.Popen([sys.executable, str(repro.ROOT / "stealth-check/server.py"), str(repro.WWW),
                            str(repro.LOG), str(repro.WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(repro.BASE + "/index.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "diff", "--stat", "--", "abx/abx"], capture_output=True, text=True).stdout
        print(f"git HEAD: {head}; abx/abx changes vs HEAD: {dirty.strip() or 'none'}")
        print("\n== strip-gaps.html: E Fixed in pane, F Slot card 7 (slotted carousel), G Cell 3 (under a sticky column)")
        repro.abx("open", repro.BASE + "/strip-gaps.html")
        s = repro.abx("snapshot").stdout
        for name in ("Fixed in pane", "Slot card 7", "Cell 3"):
            t0 = time.time()
            repro.abx("click", repro.ref(s, "button", name))
            print(f"  page: {repro.page_state()}  ({time.time() - t0:.1f} s)")
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={repro.RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={repro.RUN / 'profile'}"], capture_output=True)


if __name__ == "__main__":
    main()
