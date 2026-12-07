#!/usr/bin/env python3
"""#182 verifier r2: explain v2r2-branch.txt's `wheel dx=0` after P's Dec 1. Same setup as v2r2.py (imports it): opens
v2-pane.html, clicks Dec 18 then Dec 1, and after each prints `abx text` in full and the frame probe's wheel log tail.

    uv run --project abx python <this file> <abx project dir> <label>"""
import json, shutil, subprocess, sys, time, urllib.request
import v2r2 as v

def main():
    shutil.copytree(v.ROOT / "stealth-check/www", v.WWW)
    for f in (v.HERE / "pages").iterdir():
        shutil.copy(f, v.WWW)
    v.LOG.touch()
    srv = subprocess.Popen([sys.executable, str(v.ROOT / "stealth-check/server.py"), str(v.WWW), str(v.LOG), str(v.WEB)])
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(v.BASE + "/index.html", timeout=0.5); break
            except OSError:
                time.sleep(0.1)
        v.abx("open", f"{v.BASE}/v2-pane.html")
        for name in ("Dec 18", "Dec 1"):
            s = v.abx("snapshot")[0].stdout
            ref = next((m[3] for m in map(v.REF.match, s.splitlines()) if m and m[1] == "button" and m[2] == name), "e0")
            p, dt = v.abx("click", ref)
            print(f"== click {name} {ref} exit={p.returncode} ({dt:.1f} s) {p.stdout.strip()[:80]!r}")
            print("-- abx text:\n" + v.abx("text")[0].stdout)
            time.sleep(1.5)
            rows = [json.loads(l) for l in v.LOG.read_text().splitlines() if l.strip().startswith("{")]
            x = max((r for r in rows if r.get("tag") == "vp"), key=lambda r: r["wall"])["x"]
            print(f"-- probe[vp]: wheels={x['wheels']} lastWheel={x.get('lastWheel')}", flush=True)
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={v.RUN / 'profile'}"], capture_output=True)
        srv.terminate(); time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={v.RUN / 'profile'}"], capture_output=True)

if __name__ == "__main__":
    main()
