#!/usr/bin/env python3
"""#183 verifier r1, path the tests miss: a click where the pointer rests, on a document that loaded under the
resting pointer. `click 350,255` on topbar.html (tag r1), then `open topbar.html?tag=r2` (a new document; the pointer
stays at 350,255), then `click 350,255` again, three rounds. For each new document the probe shows: the mousemoves it
saw before its mousedown, its first mousemove (None = the page never saw one), and the mousedown. Same harness as
verify.py (imported). Run from the worktree root:

    uv run --project abx python evidence/issues/183-mouse-path-viewport/r1-verifier/rest_nav.py ABX_PROJECT_DIR
"""
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import verify as v  # noqa: E402


def main():
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", 9335)) == 0:
            sys.exit("port 9335 in use")
    srv = subprocess.Popen([sys.executable, str(v.ROOT / "stealth-check/server.py"),
                            str(v.ROOT / "stealth-check/www"), str(v.LOG), str(v.WEB)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(v.BASE + "/topbar.html", timeout=0.5)
                break
            except OSError:
                time.sleep(0.1)
        print(f"abx project: {v.PROJECT}")
        for i in range(4):
            tag = f"nav{i}"
            v.abx("open", f"{v.BASE}/topbar.html?tag={tag}")
            time.sleep(1.0)
            v.abx("click", "350,255")
            x = v.probe(tag)
            c = x.get("clicks", [])
            print(f"  [{tag}] {'first document: pointer moves in from elsewhere' if i == 0 else 'new document loaded under the resting pointer'}: "
                  f"moves before mousedown={[k['moves'] for k in c]} firstMove={x.get('firstMove')} "
                  f"mousemove events in document={x.get('mmEv')} mousedowns={[(k['el'], k['x'], k['y']) for k in c]}")
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={v.RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={v.RUN / 'profile'}"], capture_output=True)


if __name__ == "__main__":
    main()
