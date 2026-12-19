"""#146 r2 verifier: probes of the rf1 fix wave's line between "still sending" (error) and "sent" (ok), run unchanged
against main's and the branch's abx. Same harness as r1-verifier/repro_v.py (throwaway Chrome :9335, temp profile,
ABX_PACE=0, local pages only). usage: python repro_fw.py <repro_v.py> <abx-project-dir> <www-dir> <out-dir> [reps]
F1: press Enter in a field whose keydown Enter writes to the opener and closes the tab (the whole press is one key).
F2: click a button whose mousedown writes to the opener and closes the tab (mouseup never reaches a page).
F3: type "hello" into a field that closes the tab once it holds 5 characters (every key arrived)."""
import json
import sys
from pathlib import Path

REPRO_V = Path(sys.argv.pop(1))
reps = int(sys.argv[4]) if len(sys.argv) > 4 else 3
sys.argv = sys.argv[:4] + ["0"]
exec(compile(REPRO_V.read_text().split("srv = subprocess.Popen")[0], "repro_v.py", "exec"))
srv = subprocess.Popen([sys.executable, str(ABX.parent / "stealth-check" / "server.py"), str(WWW),
                        str(RUN / "probe.jsonl"), str(WEB)])


def popup(a):
    abx(a, "open", f"{BASE}/fw-opener.html")
    s = abx(a, "snapshot")
    abx(a, "click", ref(s["out"], "button", "Open picker"))
    return abx(a, "snapshot")


def after(a, r, p0):
    t = abx(a, "text")
    p1 = pages()
    return {"act": [r["code"], r["secs"]] + r["out"].splitlines()[:4], "opener_got": re.findall(r"got: [\w ]+", t["out"]),
            "next_text": [t["code"]] + lines(t, 2), "pages": [len(p0), len(p1)]}


try:
    time.sleep(1)
    for i in range(reps):
        a = f"f1-{i}"
        s = popup(a)
        abx(a, "type", ref(s["out"], "textbox", "Enter code"), "ab")
        p0 = pages()
        note(f"F1.{i}", after(a, abx(a, "press", "Enter"), p0))
    for i in range(reps):
        a = f"f2-{i}"
        s = popup(a)
        p0 = pages()
        note(f"F2.{i}", after(a, abx(a, "click", ref(s["out"], "button", "Close on mousedown")), p0))
    for i in range(reps):
        a = f"f3-{i}"
        s = popup(a)
        p0 = pages()
        note(f"F3.{i}", after(a, abx(a, "type", ref(s["out"], "textbox", "Five"), "hello"), p0))
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", str(RUN / "profile")])
    (OUT / "results.json").write_text(json.dumps(res, indent=1))
