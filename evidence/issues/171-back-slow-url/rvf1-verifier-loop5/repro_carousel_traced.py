"""rvf1-verifier-loop5, #171: a copy of r3-review/repro_carousel.py with a run count (argv 4) and an optional
"trace" mode (argv 5) that runs back through settle_trace.py. The rest is unchanged. Original docstring:
r3-review, #171: `abx back` through the real CLI from a page whose text cycles at random through three slides (a carousel) and whose cross-site
iframe's beforeunload holds that frame 3 s (backframe.html's V1 setup, held longer so settle has time to stop on the carousel). Settle stops on the page being left with
"cycling"; the back then commits to a calm page.

Usage: python3 repro_carousel.py <abx project dir> <label> <out.txt>
Throwaway Chrome on CDP 9344 (ABX_PACE=0), stealth-check/server.py on 8795 serving a scratch copy of stealth-check/www
plus backcarousel.html below. Two runs. Kills Chrome and the server at the end."""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

TREE, LABEL, OUT = sys.argv[1:4]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 3
TRACE = len(sys.argv) > 5 and sys.argv[5] == "trace"
ROOT = pathlib.Path(__file__).resolve().parents[4]
PORT, WEB = 9344, 8795
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"rvf1v-171-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "r3rev171"}
BASE = f"http://127.0.0.1:{WEB}"
CAROUSEL = """<!doctype html><meta charset=utf-8><title>Back carousel</title>
<body><h1>Back carousel</h1><p id=slide>Slide one</p>
<script>
if (location.search == '?frame') {
  addEventListener('beforeunload', () => { const t0 = Date.now(); while (Date.now() - t0 < 3000) {} });
} else {
  document.cookie = 'visit171c=' + Date.now();
  const slides = ['Slide one', 'Slide three', 'Slide eleven'];
  (function next() { slide.textContent = slides[Math.floor(Math.random() * 3)]; setTimeout(next, 40 + Math.random() * 120); })();
  const f = document.createElement('iframe');
  f.src = 'http://localhost:' + location.port + '/backcarousel.html?frame';
  document.body.appendChild(f);
}
</script></body>
"""

www = RUN / "www"
shutil.copytree(ROOT / "stealth-check" / "www", www)
(www / "backcarousel.html").write_text(CAROUSEL)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(www), str(RUN / "probe.jsonl"),
                        str(WEB), str(RUN / "headers.jsonl")])
out = open(OUT, "w")


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120, cwd=ROOT)
    out.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time() - t0:.2f}s]\n--- stdout\n{p.stdout}"
              f"--- stderr\n{p.stderr}\n")
    out.flush()
    return p


def traced_back():
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", TREE, "python", str(pathlib.Path(__file__).with_name("settle_trace.py")),
                        "back"], env=ENV, capture_output=True, text=True, timeout=120, cwd=ROOT)
    out.write(f"$ abx back  (via settle_trace.py)\n[exit {p.returncode}] [{time.time() - t0:.2f}s]\n--- stdout\n{p.stdout}"
              f"--- stderr\n{p.stderr}\n")
    out.flush()
    return p


try:
    time.sleep(1)
    out.write(f"# tree {TREE} ({LABEL}); Chrome CDP {PORT}, web {WEB}, run dir {RUN}\n")
    for i in range(1, N + 1):
        abx("open", f"{BASE}/back.html?nostore&r3rev={i}")
        abx("open", f"{BASE}/backcarousel.html")
        b = abx("back") if not TRACE else traced_back()
        out.write(f"RESULT run {i}: url line = {next((l for l in b.stdout.splitlines() if l.startswith('url=')), '')!r};"
                  f" cycling line = {any(l.startswith('settle: cycling') for l in b.stdout.splitlines())}\n")
        time.sleep(2.5)
finally:
    subprocess.run(["pkill", "-f", f"remote-debugging-port={PORT}"])
    srv.terminate()
    out.close()
