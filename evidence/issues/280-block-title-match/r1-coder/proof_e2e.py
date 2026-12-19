"""#280 end to end: the real abx CLI from <abx project dir> drives a throwaway Chrome (port 9341, profile in <scratch>)
on local [::1] pages served with 200 (pacing on). Per page, under its own agent and ABX_HOME: `open`, then `snapshot`,
then pacing.json's multiplier. Usage: proof_e2e.py <abx project dir> <scratch dir>"""
import json
import os
import socket
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CDP_PORT, WEB_PORT = 9341, 8799
PAGES = {
    "so": "mysql - Access denied for user 'root'@'localhost' (using password: YES) - Stack Overflow",
    "gh": "Git push: Access denied · Issue #42 · acme/tool",
    "jury": "Jury duty: Attention Required for all summoned residents",
    "akamai": "Access Denied",
    "px": "Access to this page has been denied.",
    "cf": "Just a moment...",
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        title = PAGES.get(self.path.strip("/"), "Not found")
        data = f"<!doctype html><meta charset=utf-8><title>{title}</title><p>local page</p>".encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *a):
        pass


class V6(ThreadingHTTPServer):
    address_family = socket.AF_INET6


def main(project, scratch):
    profile = scratch / "profile"
    base = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}
    base.update(ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(profile))
    assert CDP_PORT != 9222 and ".agent-chrome" not in str(profile)
    srv = V6(("::1", WEB_PORT), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        for name, title in PAGES.items():
            home = scratch / f"home-{name}"
            env = dict(base, ABX_HOME=str(home), ABX_AGENT=f"e2e{name}")
            for argv in (["open", f"http://[::1]:{WEB_PORT}/{name}"], ["snapshot"]):
                cmd = ["uv", "run", "--project", str(project), "abx", *argv]
                r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=180)
                pacing = home / "pacing.json"
                mult = json.loads(pacing.read_text()).get("mult", 1.0) if pacing.exists() else 1.0
                lines = r.stdout.strip().splitlines()
                print(f"[{name}] title={title!r}\n  $ abx {' '.join(argv)}\n  exit={r.returncode} "
                      f"stdout[:2]={lines[:2]!r} mult={mult}", flush=True)
    finally:
        srv.shutdown()
        subprocess.run(["pkill", "-f", f"user-data-dir={profile}"], capture_output=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
