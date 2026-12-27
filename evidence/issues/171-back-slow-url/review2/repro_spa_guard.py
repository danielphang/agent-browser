"""review2, #171: `abx back` through the real CLI on a single-page app whose router cancels the back and puts the URL
it left back with history.replaceState in its popstate handler (a leave guard; Angular's router restores the URL this
way when a guard cancels a popstate navigation). The back commits in the same document at once; the page then shows
the URL it left again, at the history index the back moved to. Variant "pushguard" re-pushes instead (history index
moves forward again), as a control.

Usage: python3 repro_spa_guard.py <abx project dir> <label> <out.txt>
Throwaway Chrome on CDP 9341 (ABX_PACE=0), stealth-check/server.py on 8781 serving a scratch copy of stealth-check/www
plus spaguard.html below. Three runs per variant. Kills Chrome and the server at the end."""
import os
import re
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

TREE, LABEL, OUT = sys.argv[1:4]
ROOT = pathlib.Path(__file__).resolve().parents[4]
PORT, WEB = 9341, 8781
RUN = pathlib.Path(tempfile.mkdtemp(prefix=f"rev2-171-{LABEL}-"))
ENV = {**os.environ, "ABX_PORT": str(PORT), "ABX_PROFILE": str(RUN / "profile"), "ABX_HOME": str(RUN / "home"),
       "ABX_PACE": "0", "ABX_AGENT": "rev2171"}
BASE = f"http://127.0.0.1:{WEB}"
SPA = """<!doctype html><meta charset=utf-8><title>SPA guard</title>
<body><h1 id=h>Form</h1>
<p><a id=go href="spaguard.html?step=2">Step 2</a></p>
<script>
const mode = new URLSearchParams(location.search).get('mode') || 'replace';
go.href = 'spaguard.html?mode=' + mode + '&step=2';
go.addEventListener('click', e => { e.preventDefault(); history.pushState({}, '', go.href); h.textContent = 'Step 2'; });
addEventListener('popstate', () => {
  if (mode == 'replace') history.replaceState({}, '', go.href);
  else history.pushState({}, '', go.href);
});
</script></body>
"""

www = RUN / "www"
shutil.copytree(ROOT / "stealth-check" / "www", www)
(www / "spaguard.html").write_text(SPA)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(www), str(RUN / "probe.jsonl"),
                        str(WEB), str(RUN / "headers.jsonl")])
out = open(OUT, "w")


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", TREE, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120, cwd=ROOT)
    secs = time.time() - t0
    out.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{secs:.2f}s]\n--- stdout\n{p.stdout}"
              f"--- stderr\n{p.stderr}\n")
    out.flush()
    return p, secs


try:
    time.sleep(1)
    out.write(f"# tree {TREE} ({LABEL}); Chrome CDP {PORT}, web {WEB}, run dir {RUN}\n")
    for mode in ("replace", "pushguard"):
        for i in (1, 2, 3):
            abx("open", f"{BASE}/spaguard.html?mode={mode}&r={i}")
            s, _ = abx("snapshot")
            ref = next((m.group(1) for ln in s.stdout.splitlines() if '"Step 2"' in ln
                        for m in [re.search(r"\[(e\d+)\]", ln)] if m), "e0")
            abx("click", ref)
            b, secs = abx("back")
            url = next((ln for ln in b.stdout.splitlines() if ln.startswith("url=")), "")
            out.write(f"RESULT {mode} run {i}: exit {b.returncode}, back {secs:.2f}s, {url!r}\n")
finally:
    subprocess.run(["pkill", "-f", f"remote-debugging-port={PORT}"])
    srv.terminate()
    out.close()
