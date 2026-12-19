"""#280 verifier r2 (copy of r1-verifier/e2e_probe.py, ports 9347/8817, pages help/shop/cf1020lc/attn added) end to end: the real abx CLI from <abx project dir> drives a throwaway Chrome (CDP 9343, profile in
<scratch>) on local [::1] pages served with 200 (paced). Each page gets its own agent and ABX_HOME: `open`, `snapshot`,
then pacing.json's mult. Pages cover the issue's titles, a Cloudflare 1020 title, letter case, a <title> padded with
whitespace and newlines (document.title strips it), a title set by script after load, and a docs page whose title is
`Access Denied | <site>`. Usage: e2e_probe.py <abx project dir> <scratch dir>"""
import json
import os
import socket
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CDP_PORT, WEB_PORT = 9347, 8817
PAGES = {
    "so": "<title>mysql - Access denied for user 'root'@'localhost' (using password: YES) - Stack Overflow</title>",
    "gh": "<title>Git push: Access denied · Issue #42 · acme/tool</title>",
    "jury": "<title>Jury duty: Attention Required for all summoned residents</title>",
    "akamai": "<title>Access Denied</title>",
    "px": "<title>Access to this page has been denied.</title>",
    "cf": "<title>Just a moment...</title>",
    "cf1020": "<title>Access denied | www.shop.test used Cloudflare to restrict access</title>",
    "upper": "<title>ACCESS DENIED</title>",
    "padded": "<title>\n    Access   Denied\n  </title>",
    "scripted": "<title>Loading</title><script>document.title = 'Access to this page has been denied.'</script>",
    "docs": "<title>Access Denied | Example Docs</title>",
    "help": "<title>Access denied | Troubleshooting sign-in | Example Help Center</title>",
    "shop": "<title>Access denied | Example Shop</title>",
    "cf1020lc": "<title>access denied | shop.test used cloudflare to restrict access</title>",
    "attn": "<title>Attention Required! | Cloudflare</title>",
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        head = PAGES.get(self.path.strip("/"), "<title>Not found</title>")
        data = f"<!doctype html><meta charset=utf-8>{head}<p>local page</p>".encode()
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
        for name in PAGES:
            home = scratch / f"home-{name}"
            env = dict(base, ABX_HOME=str(home), ABX_AGENT=f"v{name}")
            row = [name]
            for argv in (["open", f"http://[::1]:{WEB_PORT}/{name}"], ["snapshot"]):
                r = subprocess.run(["uv", "run", "--project", str(project), "abx", *argv],
                                   capture_output=True, text=True, env=env, timeout=180)
                lines = r.stdout.strip().splitlines() or [""]
                row.append(f"{argv[0]} exit={r.returncode} line1={lines[0]!r} line2={(lines[1:2] or [''])[0][:110]!r}")
            pacing = home / "pacing.json"
            row.append(f"mult={json.loads(pacing.read_text()).get('mult', 1.0) if pacing.exists() else 1.0}")
            print("\n  ".join(row), flush=True)
    finally:
        srv.shutdown()
        subprocess.run(["pkill", "-f", f"user-data-dir={profile}"], capture_output=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
