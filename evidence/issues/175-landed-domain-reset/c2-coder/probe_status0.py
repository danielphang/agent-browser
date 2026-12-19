#!/usr/bin/env python3
"""What abx's status reads give on pages with no HTTP status, in a throwaway Chrome (local pages only).

Drives real `abx` (pacing off: this probes reads, not waits), then reads cli.DOC_JS, cli.TRANSFER_JS and the
navigation entry count through a second CDP connection after each landing:
  link-blank   open b's 429 page, click its link to about:blank
  history-back open b's 429 page (from the start tab's about:blank), click its history.back() button
  file         open a file:// page
Usage: uv run --project <abx dir> python probe_status0.py --abx <abx dir> --cdp <port> --pb <port> --scratch <dir>
"""
import argparse
import asyncio
import http.server
import json
import os
import re
import socket
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

from abx import cli
from abx.cdp import CDP

ap = argparse.ArgumentParser()
ap.add_argument("--abx", required=True)
ap.add_argument("--scratch", required=True)
ap.add_argument("--cdp", type=int, required=True)
ap.add_argument("--pb", type=int, required=True)
args = ap.parse_args()
assert args.cdp == 9335 or 9340 <= args.cdp <= 9349 and 8771 <= args.pb <= 8799, "lane ports only"

B = f"http://[::1]:{args.pb}"
PAGE = {"/link-blank": '<a href="about:blank">Leave</a>',
        "/history-back": '<button onclick="history.back()">Go back</button>'}


class V6(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


class Busy(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGE.get(self.path)
        self.send_response(429 if body else 404)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(f"<title>Too Many Requests</title>{body or ''}".encode())

    def log_message(self, *a):
        pass


server = V6(("::1", args.pb), Busy)
threading.Thread(target=server.serve_forever, daemon=True).start()
READS = {"DOC_JS": cli.DOC_JS, "TRANSFER_JS": cli.TRANSFER_JS,
         "nav entries": "performance.getEntriesByType('navigation').length", "href": "location.href"}


def abx(run, *argv):
    e = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}
    e.update(ABX_PORT=str(args.cdp), ABX_PROFILE=str(run / "profile"), ABX_HOME=str(run / "home"), ABX_PACE="0",
             ABX_AGENT="c2-175-probe")
    r = subprocess.run(["uv", "run", "--project", args.abx, "abx", *argv], env=e, capture_output=True, text=True)
    print(f"$ abx {' '.join(argv)}   exit={r.returncode}\n{r.stdout.rstrip()}\n{r.stderr.rstrip()}".rstrip(), flush=True)
    return r


async def read_page():
    ws = json.load(urllib.request.urlopen(f"http://127.0.0.1:{args.cdp}/json/version"))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(ws)
    page = next(t for t in (await cdp.send("Target.getTargets"))["targetInfos"] if t["type"] == "page")
    sid = (await cdp.send("Target.attachToTarget", {"targetId": page["targetId"], "flatten": True}))["sessionId"]
    for name, expr in READS.items():
        r = await cdp.send("Runtime.evaluate", {"expression": expr, "returnByValue": True}, session_id=sid)
        print(f"    {name:12} = {json.dumps(r['result'].get('value', r['result'].get('type')))}", flush=True)
    await cdp.ws.close()


def scenario(name):
    run = Path(args.scratch) / f"probe-{name}"
    (run / "home").mkdir(parents=True, exist_ok=True)
    print(f"=== {name}", flush=True)
    try:
        if name == "file":
            f = run / "x.html"
            f.write_text("<title>x</title><p>a file page</p>")
            abx(run, "open", f.as_uri())
        else:
            abx(run, "open", f"{B}/{name}")
            snap = abx(run, "snapshot").stdout
            ref = re.search(r"(?:link|button) \"(?:Leave|Go back)\" \[(e\d+)\]", snap).group(1)
            abx(run, "click", ref)
        time.sleep(1)
        asyncio.run(read_page())
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True)
        time.sleep(2)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True)


try:
    for n in ("link-blank", "history-back", "file"):
        scenario(n)
finally:
    server.shutdown()
