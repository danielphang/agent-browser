#!/usr/bin/env python3
"""Coder r2 re-run of the r1 verifier repro (#1; pkill pattern fixed, pages from r1-verifier/pages): time `abx open` + read `abx text` on local pages, for the branch abx and the base (main) abx.

usage: uv run --project abx python <this> <base-abx-project-dir> <out.jsonl>
Throwaway Chrome on 127.0.0.1:9336 with a scratch profile; local http.server on 8792 (verifier pages) and 8793
(stealth-check/www). Never touches 9222 or any real profile. Kills its Chrome and servers on exit.
"""
import json, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
WT = HERE.parents[3]
BASE_ABX, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SCR = Path(os.environ["VSCRATCH"])
PORT = 9336
assert PORT != 9222
srv = [subprocess.Popen([sys.executable, "-m", "http.server", str(p), "--bind", "127.0.0.1", "-d", str(d)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
       for p, d in ((8792, HERE.parent / "r1-verifier" / "pages"), (8793, WT / "stealth-check" / "www"))]
time.sleep(1)
PAGES = [  # (url, marker that proves the page finished, expectation)
    ("http://127.0.0.1:8793/carousel.html", None, "issue page: settle fast"),
    ("http://127.0.0.1:8792/carousel-clone.html", None, "carousel rotating by moving nodes: settle fast"),
    ("http://127.0.0.1:8792/carousel-markup.html", None, "carousel swapping markup (element count oscillates)"),
    ("http://127.0.0.1:8793/slow.html", "Slow ready", "progressive page: wait for it"),
    ("http://127.0.0.1:8792/stream.html", "STREAM-COMPLETE", "text streamed into one element ~5 s: wait for it?"),
    ("http://127.0.0.1:8792/dots.html", "RESULT-READY", "animated 'Searching...' 4 s then results (documented trade-off)"),
]
rows = []
try:
    for impl, proj in (("branch", WT / "abx"), ("base", BASE_ABX)):
        prof = SCR / f"profile-{impl}"
        env = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(prof), ABX_HOME=str(SCR / f"home-{impl}"),
                   ABX_PACE="0", ABX_AGENT="vf")
        def abx(*a):
            t0 = time.time()
            p = subprocess.run(["uv", "run", "--project", str(proj), "abx", *a], env=env, capture_output=True,
                               text=True, timeout=90)
            return p, time.time() - t0
        abx("open", "about:blank")  # launch Chrome first so launch time is not counted
        for url, marker, why in PAGES:
            o, secs = abx("open", url)
            t, _ = abx("text")
            row = {"impl": impl, "url": url, "why": why, "open_exit": o.returncode, "open_secs": round(secs, 2),
                   "settle_timeout": "settle: timeout" in o.stdout,
                   "marker": marker, "marker_in_text_after_open": (marker in t.stdout) if marker else None,
                   "open_stdout": o.stdout, "open_stderr": o.stderr[-300:], "text_after_open": t.stdout[:400]}
            rows.append(row)
            print(json.dumps({k: row[k] for k in ("impl", "url", "open_exit", "open_secs", "settle_timeout",
                                                    "marker_in_text_after_open")}), flush=True)
        subprocess.run(["pkill", "-f", f"user-data-dir={prof}"])
        time.sleep(2)
finally:
    OUT.write_text("".join(json.dumps(r) + "\n" for r in rows))
    for s in srv:
        s.kill()
    subprocess.run(["pkill", "-f", f"user-data-dir={SCR}"])
