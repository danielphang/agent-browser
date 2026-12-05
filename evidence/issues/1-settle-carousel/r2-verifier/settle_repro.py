#!/usr/bin/env python3
"""Verifier r2 (#1): time `abx open` / `abx click` and read `abx text` right after, on local pages, for the branch abx
and the base (origin/main) abx.

usage: VSCRATCH=<scratch dir> uv run --project abx python <this> <base-abx-project-dir> <out.jsonl>
Throwaway Chrome on 127.0.0.1:9336 with a scratch profile per impl; local http.server on 8794 (pages/ next to this
file) and 8795 (stealth-check/www). Never touches 9222 or any real profile. Kills its Chrome and servers on exit.
"""
import json, os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
WT = HERE.parents[3]
BASE_ABX, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SCR = Path(os.environ["VSCRATCH"])
PORT = 9336
assert PORT != 9222
srv = [subprocess.Popen([sys.executable, "-m", "http.server", str(p), "--bind", "127.0.0.1", "-d", str(d)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
       for p, d in ((8794, HERE / "pages"), (8795, WT / "stealth-check" / "www"))]
time.sleep(1)
P, W = "http://127.0.0.1:8794/", "http://127.0.0.1:8795/"
CASES = [  # (url, button to click or None, marker proving the page finished, expectation)
    (W + "carousel.html", None, None, "issue page: settle fast"),
    (W + "carousel.html", "Carousel button", None, "issue page click: settle fast"),
    (P + "carousel-markup.html", None, None, "markup carousel (V2): settle fast"),
    (P + "carousel-clone.html", None, None, "node-moving carousel: settle fast"),
    (W + "slow.html", None, "Slow ready", "progressive page: wait for it"),
    (P + "stream.html", None, "STREAM-COMPLETE", "stream into one element (V1): wait for it"),
    (P + "stream.html", None, "STREAM-COMPLETE", "stream into one element (V1), repeat run for timing"),
    (P + "stream-carousel.html", None, "STREAM-COMPLETE", "carousel + stream: wait for the stream"),
    (P + "dots.html", None, "RESULT-READY", "documented trade-off (V3)"),
    (P + "hidden-nodes.html", None, None, "static text, invisible nodes appended forever: base settles fast"),
    (P + "hidden-burst.html", None, None, "static text, invisible nodes appended for 6 s"),
    (P + "refilter.html", "Apply filter", "NEWDONE", "same-href SPA re-render, rows rendered one by one"),
    (P + "carousel-spa.html", "Search tee times", "TEE-READY", "carousel + results 2.5 s after click (info)"),
]
REF = re.compile(r'^\s*- (\S+) "(.*)" \[(e\d+)\]')
rows = []
try:
    for impl, proj in (("branch", WT / "abx"), ("base", BASE_ABX)):
        prof = SCR / f"profile-{impl}"
        env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
        env.update(ABX_PORT=str(PORT), ABX_PROFILE=str(prof), ABX_HOME=str(SCR / f"home-{impl}"), ABX_PACE="0",
                   ABX_AGENT="vf2")
        def abx(*a):
            t0 = time.time()
            p = subprocess.run(["uv", "run", "--project", str(proj), "abx", *a], env=env, capture_output=True,
                               text=True, timeout=90)
            return p, time.time() - t0
        abx("open", "about:blank")  # launch Chrome first so launch time is not counted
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
            row.update(marker=marker, marker_in_text=(marker in t.stdout) if marker else None, text=t.stdout[:600])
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
