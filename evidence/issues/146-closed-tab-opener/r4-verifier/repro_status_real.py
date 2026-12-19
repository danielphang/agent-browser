"""#146 r4 verifier: R2-1 on a real Chrome. The opener came with HTTP 404; the picker it opened closes itself on the
click. That click loaded no page, so it must print no `HTTP` line and log no status (R2-1). Controls in the same run:
`abx open` of the 404 opener prints `HTTP 404` (the act's own tab), and a click that opens a picker served with 404
prints `HTTP 404` (a tab the act opened). Same harness as r1-verifier/repro_v.py (temp profile, ABX_PACE=0, local
pages only), on CDP 9341 and web 8781.
usage: python repro_status_real.py <repro_v.py> <abx-project-dir> <www-dir> <out-dir> [reps]"""
import json
import sys
from pathlib import Path

REPRO_V = Path(sys.argv.pop(1))
reps = int(sys.argv[4]) if len(sys.argv) > 4 else 3
sys.argv = sys.argv[:4] + ["0"]
exec(compile(REPRO_V.read_text().split("srv = subprocess.Popen")[0], "repro_v.py", "exec"))
PORT, WEB = 9341, 8781
BASE = f"http://127.0.0.1:{WEB}"
HERE = Path(__file__).resolve().parent
srv = subprocess.Popen([sys.executable, str(HERE / "status_server.py"), str(WEB), str(WWW), str(HERE / "www-extra")])


def status_rows(agent, command):
    rows = [json.loads(x) for p in (RUN / "home" / "runs").rglob("actions.jsonl") for x in p.read_text().splitlines()]
    return [r["status"] for r in rows if r["agent"] == agent and r["command"] == command]


try:
    time.sleep(1)
    for i in range(reps):
        a = f"st-{i}"
        o = abx(a, "open", f"{BASE}/selfclose.html?status=404&r={i}")
        s = abx(a, "snapshot")
        abx(a, "click", ref(s["out"], "button", "Choose seat"))
        s = abx(a, "snapshot")
        c = abx(a, "click", ref(s["out"], "button", "Seat 12A"))
        n = abx(a, "snapshot")
        note(f"R.{i}", {"open_404": [o["code"]] + o["out"].splitlines(),
                        "closing_click": [c["code"], c["secs"]] + c["out"].splitlines(),
                        "closing_click_http_line": any("HTTP" in x for x in c["out"].splitlines()),
                        "click_status_logged": status_rows(a, "click")[-1:],
                        "next_snap": [n["code"]] + lines(n, 2), "picked": "picked: 12A" in n["out"]})
    a = "adopt"
    abx(a, "open", f"{BASE}/adopt404.html")
    s = abx(a, "snapshot")
    c = abx(a, "click", ref(s["out"], "button", "Open picker"))
    note("A", {"adopting_click": [c["code"], c["secs"]] + c["out"].splitlines(),
               "click_status_logged": status_rows(a, "click")[-1:]})
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", str(RUN / "profile")])
    (OUT / "results.json").write_text(json.dumps(res, indent=1))
