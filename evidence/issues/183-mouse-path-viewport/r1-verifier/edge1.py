#!/usr/bin/env python3
"""#183 verifier r1, edge hunt: `click x,y` alternating between two points ONE pixel in from the bottom edge (y = H-1)
and from the right edge (x = W-1), ten clicks each, on the branch. The path's control points may sit on the edge
itself (`_room` bounds them to [0, w] x [0, h]), so a curve point can land in (H-1, H); this shows whether Chrome
reports such a point as outside the document. Same harness as verify.py (imported). Run from the worktree root:

    uv run --project abx python evidence/issues/183-mouse-path-viewport/r1-verifier/edge1.py ABX_PROJECT_DIR
"""
import re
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
        v.abx("open", f"{v.BASE}/topbar.html?tag=size")
        p, _, _ = v.abx("click", "99999,99999")
        m = re.search(r"\((\d+)x(\d+)\)", p.stdout + p.stderr)
        W, H = int(m[1]), int(m[2])
        print(f"viewport: {W}x{H}")
        v.block("bottom edge, y = H-1, ten clicks", "e1-bottom",
                [("click", f"{60 if i % 2 == 0 else W - 60},{H - 1}") for i in range(10)])
        v.block("right edge, x = W-1, ten clicks", "e1-right",
                [("click", f"{W - 1},{120 if i % 2 == 0 else H - 120}") for i in range(10)])
        print(f"\nTOTAL document leaves: {v.TOTAL['leaves']}; non-zero exits: {v.TOTAL['fails']}")
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={v.RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={v.RUN / 'profile'}"], capture_output=True)


if __name__ == "__main__":
    main()
