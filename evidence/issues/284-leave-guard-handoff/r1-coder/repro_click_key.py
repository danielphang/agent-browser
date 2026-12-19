"""#284: the same hand-off for a click on a link and an Enter that submits a form on a guarded page (not only back/open).

    uv run --project <tree>/abx python repro_click_key.py <tree> <www dir with leavelink.html>

leavelink.html (a scratch page, not a test fixture): a form with one field and a link to page2.html, and a beforeunload
handler that cancels. Throwaway Chrome on 9335, server on 8791."""
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TREE, WWW = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
BASE = "http://127.0.0.1:8791"
RUN = Path(tempfile.mkdtemp(prefix="abx284k-"))
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="repro")


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(TREE / "abx"), "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time() - t0:.1f}s]\n{p.stdout}{p.stderr}", flush=True)
    return p


srv = subprocess.Popen([sys.executable, str(TREE / "stealth-check" / "server.py"), str(WWW), str(RUN / "probe.jsonl"),
                        "8791", str(RUN / "headers.jsonl")])
try:
    time.sleep(1)
    print(f"tree={TREE} head={subprocess.run(['git', '-C', str(TREE), 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()}")
    abx("open", BASE + "/leavelink.html")
    s = abx("snapshot").stdout
    field = re.search(r'textbox "Query" \[(e\d+)\]', s).group(1)
    abx("type", field, "draft")
    print("=== Enter submits the form (a key)")
    abx("press", "Enter")
    abx("snapshot")
    print("=== a click on the link")
    link = re.search(r'link "Go to page two" \[(e\d+)\]', abx("snapshot").stdout).group(1)
    abx("click", link)
    abx("snapshot")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
