#!/usr/bin/env python3
"""rvf2-coder #8 R2-1: upload on a file input in a same-site frame nested inside a cross-site (out-of-process) frame,
end to end on a throwaway Chrome (port 9351, web 8801), local pages only.
usage: uv run --project abx python nested_oopif.py <tree> <outdir>"""
import json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
ROOT, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
HERE = Path(__file__).resolve().parent
SCR = Path(tempfile.gettempdir()) / ("r2nest-" + time.strftime("%H%M%S"))
WWW, HOME, FILES, LOG = SCR / "www", SCR / "home", SCR / "files", OUT / "events.jsonl"
PORT, WEB = 9351, 8801
assert PORT not in {9222, 9333, 9334, 9335, 9336, 9337, 9338, 9339, 9346}
shutil.copytree(ROOT / "stealth-check/www", WWW)
for p in ("nest-top.html", "nest-mid.html", "nest-in.html"):
    shutil.copy(HERE / p, WWW)
HOME.mkdir(parents=True); FILES.mkdir(); OUT.mkdir(parents=True, exist_ok=True); LOG.write_text("")
TR = (OUT / "transcript.txt").open("w")
ENV = {k: v for k, v in os.environ.items() if not k.startswith("ABX_") and k != "VIRTUAL_ENV"}
ENV.update(ABX_HOME=str(HOME), ABX_PROFILE=str(SCR / "profile"), ABX_PORT=str(PORT), ABX_PACE="0", ABX_AGENT="r2nest")
BASE = f"http://127.0.0.1:{WEB}"


def abx(*a):
    t = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], capture_output=True, text=True,
                       env=ENV, timeout=120)
    TR.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time()-t:.2f}s]\n--- stdout\n{p.stdout}--- stderr\n"
             f"{p.stderr}\n"); TR.flush()
    return p, time.time() - t


def report(name, data):
    line = f"CASE {name} :: {json.dumps(data, default=str)}"
    print(line, flush=True); TR.write(line + "\n\n")


def events(tag):
    time.sleep(2)
    return [(e["ty"], e["tr"], e["files"]) for e in map(json.loads, filter(str.strip, LOG.read_text().splitlines()))
            if e.get("tag") == tag]


srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check/server.py"), str(WWW), str(LOG), str(WEB)])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(BASE + "/nest-top.html", timeout=0.5); break
        except OSError:
            time.sleep(0.1)
    a = FILES / "a.txt"; a.write_text("AAA\n")
    abx("open", f"{BASE}/nest-top.html?tag=n1")
    s = ""
    for _ in range(10):  # the frames load after the page
        s = abx("snapshot")[0].stdout
        if "Nested file" in s:
            break
        time.sleep(0.5)
    report("snapshot", s)
    m = re.search(r'^\s*- button "Nested file"[^\n\[]* \[(f\d+e\d+)\]', s, re.M)
    report("nested file-input ref", m and m.group(1))
    p, dt = abx("upload", m.group(1) if m else "e0", str(a))
    report("upload on the nested ref (want: refused before any click, cross-site iframe)",
           [p.returncode, p.stdout.strip().splitlines()[:3], round(dt, 1)])
    report("events on the nested input (want: none)", events("n1"))
finally:
    for sig in ("-TERM", "-9"):
        subprocess.run(["pkill", sig, "-f", f"user-data-dir={SCR}"], capture_output=True); time.sleep(1)
    srv.terminate()
