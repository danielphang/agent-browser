"""Verifier r1 (#364): a path the coder's spike does not cover. `abx open <pdf url>` straight to the PDF (no click),
then snapshot, text, wait --text, tabs, eval-free reads only. Also the PDF behind a hash (#page=2) URL.
Run from a tree root: uv run --project abx python <this> <out dir>. Ports from SPIKE_CDP_PORT / SPIKE_WEB_PORT."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
ROOT, OUT = Path.cwd(), Path(sys.argv[1]).resolve()
CDP_PORT, WEB_PORT = int(os.environ["SPIKE_CDP_PORT"]), int(os.environ["SPIKE_WEB_PORT"])
assert 9350 <= CDP_PORT <= 9359 and 8871 <= WEB_PORT <= 8899
RUN = Path(tempfile.gettempdir()) / "abx-verify-364" / time.strftime("direct-%Y%m%d-%H%M%S")
PROFILE, HOME = RUN / "profile", RUN / "home"
(PROFILE / "Default").mkdir(parents=True); HOME.mkdir()
(PROFILE / "Default" / "Preferences").write_text(json.dumps(
    {"download": {"default_directory": str(RUN / "downloads"), "prompt_for_download": False}}))
ENV = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0",
           ABX_AGENT="verify")
BASE = f"http://127.0.0.1:{WEB_PORT}"
OUT.mkdir(parents=True, exist_ok=True)

def abx(*a):
    p = subprocess.run(["uv", "run", "--project", "abx", "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120, cwd=ROOT)
    with (OUT / "direct-transcript.txt").open("a") as f:
        f.write(f"$ abx {' '.join(repr(x) if ' ' in x else x for x in a)}\n[exit {p.returncode}]\n--- stdout\n"
                f"{p.stdout}--- stderr\n{p.stderr}\n")

server = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"),
                           str(ROOT / "stealth-check" / "www"), str(RUN / "posts.log"), str(WEB_PORT)])
try:
    time.sleep(0.5)
    for url in (f"{BASE}/doc.pdf", f"{BASE}/doc.pdf#page=2"):
        abx("open", url)
        time.sleep(2)
        abx("snapshot")
        abx("text")
        abx("wait", "--text", "The second page holds 4217 blue kiwis.", "--timeout", "8")
        abx("tabs")
    abx("screenshot", str(OUT / "direct-open.png"))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"])
    server.terminate()
print(f"scratch: {RUN}")
