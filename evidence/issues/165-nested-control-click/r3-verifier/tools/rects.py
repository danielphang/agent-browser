"""#165 r3 verifier: open r3hunt.html in a throwaway Chrome (9347, server 8797) and print the page's measured rects
and the snapshot. usage: rects.py <abx project> <www dir> <out file>"""
import os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
ABX, WWW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
RUN = Path(tempfile.mkdtemp(prefix="r3v165-"))
(RUN / "probe.jsonl").touch()
ENV = dict(os.environ, ABX_PORT="9347", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0", ABX_AGENT="r3v165")
abx = lambda *a: subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=ENV, capture_output=True, text=True, timeout=120)
srv = subprocess.Popen([sys.executable, str(WWW.parent / "server.py"), str(WWW), str(RUN / "probe.jsonl"), "8797"])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:8797/r3hunt.html", timeout=0.5); break
        except OSError:
            time.sleep(0.1)
    o = abx("open", "http://127.0.0.1:8797/r3hunt.html?tag=r3v")
    OUT.write_text("$ abx open\n" + o.stdout + o.stderr + "\n$ abx text\n" + abx("text").stdout + "\n$ abx snapshot\n" + abx("snapshot").stdout)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate(); time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
