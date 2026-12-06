"""#146 r1 verifier, S10: a tab that opens a new tab and closes itself in one click handler (a picker handing off to a
confirmation tab). Same harness as repro_v.py. usage: python repro_v2.py <abx-project-dir> <www-dir> <out-dir>"""
import json
import sys
from pathlib import Path

sys.argv = sys.argv[:4] + ["0"]
src = (Path(__file__).parent / "repro_v.py").read_text()
head = src.split("srv = subprocess.Popen")[0]
exec(compile(head, "repro_v.py", "exec"))
srv = subprocess.Popen([sys.executable, str(ABX.parent / "stealth-check" / "server.py"), str(WWW),
                        str(RUN / "probe.jsonl"), str(WEB)])
try:
    time.sleep(1)
    CH = f"{BASE}/chain.html"
    a = "s10"
    abx(a, "open", CH + "?d=60")
    s = abx(a, "snapshot")
    abx(a, "click", ref(s["out"], "button", "Open next"))
    s = abx(a, "snapshot")
    p0 = pages()
    c = abx(a, "click", ref(s["out"], "button", "Open next and close"))
    p1 = pages()
    n = abx(a, "snapshot")
    p2 = pages()
    note("S10", {"click": [c["code"], c["secs"]] + c["out"].splitlines(), "next_snap": [n["code"]] + lines(n, 3),
                 "pages": [len(p0), len(p1), len(p2)], "d62_open": any(u.endswith("d=62") for _, u in p2)})
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", str(RUN / "profile")])
    (OUT / "results.json").write_text(json.dumps(res, indent=1))
