"""#271 verifier: does the new pgrep pattern change the harness's per-command timing? Launch a throwaway Chrome
(ad hoc port from ABX_IT_CDP_PORT, scratch ABX_IT_BASE) with local pages and time 50 calls of each pattern."""
import os, statistics, subprocess, sys, time
from pathlib import Path
from abx import chrome
PORT, BASE = int(os.environ["ABX_IT_CDP_PORT"]), Path(os.environ["ABX_IT_BASE"])
WWW = Path(__file__).resolve().parents[4] / "stealth-check" / "www"
prof = BASE / time.strftime("timing-%Y%m%d-%H%M%S")
prof.mkdir(parents=True)
subprocess.run(["open", "-gna", "Google Chrome", "--args", f"--user-data-dir={prof}", f"--remote-debugging-port={PORT}",
                "--remote-debugging-address=127.0.0.1", "--no-first-run", "--no-default-browser-check",
                *[f"file://{WWW}/{p}" for p in ("index.html", "page2.html", "fields.html")]], check=True)
try:
    for _ in range(100):
        if chrome.chrome_pid(PORT):
            break
        time.sleep(0.2)
    time.sleep(3)
    for label, pat in (("old", f"MacOS/Google Chrome .*--user-data-dir={prof}"), ("new", f"MacOS/Google Chrome --.*user-data-dir={prof}")) * 2:
        ms, n = [], None
        for _ in range(50):
            t0 = time.perf_counter()
            out = subprocess.run(["pgrep", "-f", pat], capture_output=True, text=True).stdout.split()
            ms.append((time.perf_counter() - t0) * 1000)
            n = len(out)
        print(f"{label}: {n} matches; 50 calls median {statistics.median(ms):.1f} ms, min {min(ms):.1f}, max {max(ms):.1f}")
finally:
    for sig in ("-TERM", "-KILL"):
        subprocess.run(["pkill", sig, "-f", f"user-data-dir={prof}"], capture_output=True)
        time.sleep(1.5)
    print("left running:", subprocess.run(["pgrep", "-f", f"user-data-dir={prof}"], capture_output=True, text=True).stdout.split())
