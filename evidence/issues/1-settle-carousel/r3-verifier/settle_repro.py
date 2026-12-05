#!/usr/bin/env python3
"""Verifier r3 (#1): time `abx open` / `abx click` and read `abx text` after, on local pages, branch abx vs base
(origin/main) abx. Adapted from r3-coder/settle_repro.py with verifier r3's own pages (pages/ next to this file).

usage: VSCRATCH=<scratch dir> uv run --project abx python <this> <base-abx-project-dir> <out.jsonl>
Throwaway Chrome on 127.0.0.1:9338 with a scratch profile per impl; http.server on 8796 (r3-verifier/pages),
8794 (r3-coder/pages) and 8795 (stealth-check/www). Never touches 9222 or any real profile.
"""
import json, os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
WT = HERE.parents[3]
BASE_ABX, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SCR = Path(os.environ["VSCRATCH"])
PORT = 9338
assert PORT != 9222
srv = [subprocess.Popen([sys.executable, "-m", "http.server", str(p), "--bind", "127.0.0.1", "-d", str(d)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
       for p, d in ((8796, HERE / "pages"), (8794, HERE.parent / "r3-coder" / "pages"),
                    (8795, WT / "stealth-check" / "www"))]
time.sleep(1)
V, P, W = "http://127.0.0.1:8796/", "http://127.0.0.1:8794/", "http://127.0.0.1:8795/"
CASES = [  # (url, button or None, marker, why)
    (W + "carousel.html", None, None, "issue page open: settle fast"),
    (W + "carousel.html", "Carousel button", None, "issue page click: settle fast"),
    (W + "slow.html", None, "Slow ready", "progressive page: wait"),
    (P + "stream-carousel.html", None, "STREAM-COMPLETE", "R2-1 regression check"),
    (P + "refilter.html", "Apply filter", "NEWDONE", "R2-2 regression check"),
    (P + "hidden-nodes.html", None, None, "R2-3 regression check"),
    (V + "clock-sec.html", None, "SALE-READY", "static page + 1 s HH:MM:SS countdown"),
    (V + "clock-heavy.html", None, None, "6000-row page + 1 s countdown"),
    (V + "clock-tenths.html", None, "DEAL-READY", "static page + 100 ms same-length countdown"),
    (V + "viewers.html", None, "ROOM-READY", "static page + random 3-digit counter every 500 ms"),
    (V + "big-static.html", None, "BIG-READY", "~3 MB static text: hash cost"),
    (V + "carousel-clock.html", None, None, "carousel + 1 s countdown"),
    (V + "two-carousels.html", None, None, "two fast carousels (12 combined states)"),
    (V + "two-carousels.html", "Two button", None, "two fast carousels, click"),
    (V + "blink-loading.html", None, "RESULT-READY", "blinking loading text then results at 4 s"),
]
REF = re.compile(r'^\s*- (\S+) "(.*)" \[(e\d+)\]')
rows = []
try:
    for impl, proj in (("branch", WT / "abx"), ("base", BASE_ABX)):
        prof = SCR / f"profile-{impl}"
        env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
        env.update(ABX_PORT=str(PORT), ABX_PROFILE=str(prof), ABX_HOME=str(SCR / f"home-{impl}"), ABX_PACE="0",
                   ABX_AGENT="vf3")
        def abx(*a):
            t0 = time.time()
            p = subprocess.run(["uv", "run", "--project", str(proj), "abx", *a], env=env, capture_output=True,
                               text=True, timeout=90)
            return p, time.time() - t0
        abx("open", "about:blank")
        for url, button, marker, why in CASES:
            o, osecs = abx("open", url)
            row = {"impl": impl, "url": url, "why": why, "cmd": "open", "exit": o.returncode, "secs": round(osecs, 2),
                   "settle_timeout": "settle: timeout" in o.stdout, "stdout": o.stdout, "stderr": o.stderr[-300:]}
            if button:
                s, _ = abx("snapshot")
                r = next((m.group(3) for m in map(REF.match, s.stdout.splitlines())
                          if m and m.group(1) == "button" and m.group(2) == button), None)
                c, csecs = abx("click", r or "e0")
                row.update(open_secs=row["secs"], open_timeout=row["settle_timeout"], cmd="click", ref=r,
                           exit=c.returncode, secs=round(csecs, 2), settle_timeout="settle: timeout" in c.stdout,
                           stdout=c.stdout, stderr=c.stderr[-300:])
            t, _ = abx("text")
            row.update(marker=marker, marker_in_text=(marker in t.stdout) if marker else None, text=t.stdout[:400])
            rows.append(row)
            print(json.dumps({k: row[k] for k in ("impl", "url", "cmd", "exit", "secs", "settle_timeout",
                                                    "marker_in_text")}), flush=True)
        subprocess.run(["pkill", "-f", f"user-data-dir={prof}"])
        time.sleep(2)
finally:
    OUT.write_text("".join(json.dumps(r) + "\n" for r in rows))
    for s in srv:
        s.kill()
    subprocess.run(["pkill", "-f", f"user-data-dir={SCR}"])
