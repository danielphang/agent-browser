#!/usr/bin/env python3
"""Verifier rH (#1, loop 3): the design.md matrix in real Chrome, branch abx vs base (origin/main) abx, same pages, same
order. Times `abx open` / `abx click`, records every `settle:` line, then reads `abx text` for the row's marker.
Adapted from r3-verifier/settle_repro.py; adds the matrix rows r3 lacked and this verifier's hunt pages (pages/).

usage: VSCRATCH=<scratch dir> uv run --project abx python <this> <base-abx-project-dir> <out.jsonl>
Throwaway Chrome on 127.0.0.1:9338 with a scratch profile per impl; http.server on 8797..8800. Never 9222 / real profiles.
"""
import json, os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
WT = HERE.parents[3]
EV = HERE.parent
BASE_ABX, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SCR = Path(os.environ["VSCRATCH"])
PORT = 9338
assert PORT not in (9222, 9335)
DIRS = {"H": (8797, HERE / "pages"), "P": (8798, EV / "r3-coder" / "pages"), "V": (8799, EV / "r3-verifier" / "pages"),
        "W": (8800, WT / "stealth-check" / "www")}
srv = [subprocess.Popen([sys.executable, "-m", "http.server", str(p), "--bind", "127.0.0.1", "-d", str(d)],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for p, d in DIRS.values()]
time.sleep(1)
U = {k: f"http://127.0.0.1:{p}/" for k, (p, _) in DIRS.items()}
CASES = [  # (row, url, button or None, marker, why)
    ("1", U["W"] + "carousel.html", None, None, "issue page open"),
    ("1", U["W"] + "carousel.html", "Carousel button", None, "issue page click"),
    ("2", U["P"] + "carousel-markup.html", None, None, "markup carousel"),
    ("2", U["P"] + "carousel-clone.html", None, None, "equal-length carousel"),
    ("2", U["V"] + "two-carousels.html", None, None, "two carousels open"),
    ("2", U["V"] + "two-carousels.html", "Two button", None, "two carousels click"),
    ("3", U["P"] + "stream.html", None, "STREAM-COMPLETE", "stream in one element"),
    ("4", U["P"] + "stream-carousel.html", None, "STREAM-COMPLETE", "carousel + stream (R2-1)"),
    ("4b", U["H"] + "stream-carousel-stall.html", None, "STREAM-COMPLETE", "carousel + stream with a 1.5 s stall (A1)"),
    ("5", U["P"] + "refilter.html", "Apply filter", "NEWDONE", "same-href re-render (R2-2)"),
    ("6", U["P"] + "hidden-nodes.html", None, None, "invisible nodes appended (R2-3)"),
    ("6", U["P"] + "hidden-burst.html", None, None, "invisible node bursts (R2-3)"),
    ("7", U["V"] + "clock-tenths.html", None, "DEAL-READY", "tenths countdown (V3-1)"),
    ("7", U["V"] + "viewers.html", None, "ROOM-READY", "random counter (V3-1)"),
    ("7", U["V"] + "clock-sec.html", None, "SALE-READY", "1 s countdown"),
    ("7", U["W"] + "ticker.html", None, "DEAL-READY", "new integration ticker page"),
    ("7", U["V"] + "clock-heavy.html", None, None, "6000 rows + 1 s countdown"),
    ("8a", U["P"] + "dots.html", None, "RESULT-READY 9", "dots loading (trade-off)"),
    ("8b", U["V"] + "blink-loading.html", None, "RESULT-READY 9", "blink loading (trade-off)"),
    ("8c", U["P"] + "carousel-spa.html", "Search tee times", "TEE-READY 7", "carousel + batch at 2.5 s (trade-off)"),
    ("9", U["V"] + "carousel-clock.html", None, None, "carousel + 1 s clock (out of scope)"),
    ("-", U["W"] + "slow.html", None, "Slow ready", "progressive page"),
    ("-", U["V"] + "big-static.html", None, "BIG-READY", "~3 MB static page"),
    ("hunt", U["H"] + "carousel-rows.html", None, "ROWS-DONE", "carousel + rows one by one for 3 s"),
    ("hunt", U["H"] + "progress-dots.html", None, "ALL-ROWS-DONE", "dots + a row every 1.5 s (pause in loading)"),
    ("hunt", U["H"] + "typewriter.html", None, "TYPE-READY", "typewriter headline loop (~5 s cycle)"),
    ("hunt", U["H"] + "carousel-nav.html", "Go soon", "LANDED-PAGE", "carousel + JS navigation 1.0 s after click"),
    ("hunt", U["H"] + "carousel-nav.html", "Go late", "LANDED-PAGE", "carousel + JS navigation 2.5 s after click"),
    ("hunt", U["H"] + "plain-nav.html", "Go late", "LANDED-PAGE", "control: no carousel, JS navigation 2.5 s after click"),
    ("hunt", U["H"] + "hash-cost.html", None, "HASHCOST", "page-side cost of the poll on ~3 MB"),
]
# Optional re-run of a subset: ONLY=<comma list of page names> REPEAT=<n> (default: every case once).
ONLY = [x for x in os.environ.get("ONLY", "").split(",") if x]
CASES = [c for c in CASES if not ONLY or c[1].rsplit("/", 1)[1] in ONLY] * int(os.environ.get("REPEAT", "1"))
REF = re.compile(r'^\s*- (\S+) "(.*)" \[(e\d+)\]')
rows = []
try:
    for impl, proj in (("branch", WT / "abx"), ("base", BASE_ABX)):
        prof = SCR / f"profile-{impl}"
        env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
        env.update(ABX_PORT=str(PORT), ABX_PROFILE=str(prof), ABX_HOME=str(SCR / f"home-{impl}"), ABX_PACE="0",
                   ABX_AGENT="vfH")
        def abx(*a):
            t0 = time.time()
            p = subprocess.run(["uv", "run", "--project", str(proj), "abx", *a], env=env, capture_output=True,
                               text=True, timeout=90)
            return p, time.time() - t0
        abx("open", "about:blank")
        for row_id, url, button, marker, why in CASES:
            o, osecs = abx("open", url)
            row = {"impl": impl, "row": row_id, "url": url, "why": why, "cmd": "open", "exit": o.returncode,
                   "secs": round(osecs, 2), "settle": [l for l in o.stdout.splitlines() if l.startswith("settle:")],
                   "stdout": o.stdout, "stderr": o.stderr[-300:]}
            if button:
                s, _ = abx("snapshot")
                r = next((m.group(3) for m in map(REF.match, s.stdout.splitlines())
                          if m and m.group(1) == "button" and m.group(2) == button), None)
                c, csecs = abx("click", r or "e0")
                row.update(open_secs=row["secs"], open_settle=row["settle"], cmd="click", ref=r, exit=c.returncode,
                           secs=round(csecs, 2), settle=[l for l in c.stdout.splitlines() if l.startswith("settle:")],
                           stdout=c.stdout, stderr=c.stderr[-300:])
            t, _ = abx("text")
            row.update(marker=marker, marker_in_text=(marker in t.stdout) if marker else None,
                       text=(next((l for l in t.stdout.splitlines() if "HASHCOST" in l), "") if marker == "HASHCOST"
                             else t.stdout[:400]))
            rows.append(row)
            print(json.dumps({k: row.get(k) for k in ("impl", "row", "url", "cmd", "exit", "secs", "settle",
                                                        "marker_in_text")}), flush=True)
        subprocess.run(["pkill", "-f", f"user-data-dir={prof}"])
        time.sleep(2)
finally:
    OUT.write_text("".join(json.dumps(r) + "\n" for r in rows))
    for s in srv:
        s.kill()
    subprocess.run(["pkill", "-f", f"user-data-dir={SCR}"])
