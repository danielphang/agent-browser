"""#290 spike: what a Page-enabled session gets when an act turns into a download, on a throwaway Chrome.

Run from the worktree root: uv run --project abx python evidence/issues/290-download-report/r1-coder/repro/spike_download.py
Own server (attachment + pages), own Chrome on 9346 launched by abx with a scratch profile whose Preferences send
downloads to <run>/downloads. Never 9222, never ~/Downloads (counted before and after).
"""
import asyncio
import http.server
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from abx.cdp import CDP

ROOT = Path(__file__).resolve().parents[5]
PORT, WEB = 9346, 8862
BASE = f"http://127.0.0.1:{WEB}"
RUN = Path(tempfile.gettempdir()) / "abx-290-spike" / time.strftime("run-%Y%m%d-%H%M%S")
PROFILE, HOME, DL = RUN / "profile", RUN / "home", RUN / "downloads"
for d in (PROFILE / "Default", HOME, DL):
    d.mkdir(parents=True, exist_ok=True)
(PROFILE / "Default" / "Preferences").write_text(json.dumps(
    {"download": {"default_directory": str(DL), "prompt_for_download": False}}))
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0",
           ABX_AGENT="spike")
PAGES = {
    "/dl.html": b"<!doctype html><title>Downloads</title><h1>Downloads</h1>"
                b"<p><a href=statement.csv>Download statement</a></p>"
                b"<p><a href=statement.csv target=_blank>Statement in a new tab</a></p>"
                b"<p><a href=empty.txt>No content</a></p>",
}
HITS = []


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append(self.path)
        if self.path.startswith("/statement.csv"):
            body = b"date,amount\n2026-12-01,42\n"
            self.send_response(200)
            self.send_header("Content-Type", "text/csv")
            self.send_header("Content-Disposition", "attachment")
        elif self.path.startswith("/empty.txt"):
            self.send_response(204)
            self.end_headers()
            return
        else:
            body = PAGES.get(self.path.split("?")[0], b"<title>404</title>")
            self.send_response(200 if self.path.split("?")[0] in PAGES else 404)
            self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, cwd=ROOT, timeout=120)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def ref(out, name):
    line = next(ln for ln in out.splitlines() if f'"{name}"' in ln)
    return re.search(r"\[(e\d+)\]", line).group(1)


def files():
    return sorted(p.name for p in DL.iterdir())


def user_downloads():
    return sorted(p.name for p in Path("~/Downloads").expanduser().iterdir() if "statement" in p.name)


async def raw(url_path):
    """Page.navigate on the agent's tab over abx's own CDP class: the navigate result and every download event."""
    ws = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(ws)
    tid = json.loads((HOME / "agents" / "spike.json").read_text())["targetId"]
    sid = await cdp.attach(tid)
    await cdp.send("Page.enable", session_id=sid)
    r = await cdp.send("Page.navigate", {"url": BASE + url_path, "transitionType": "typed"}, session_id=sid)
    print(f"raw Page.navigate {url_path} -> {json.dumps(r)}")
    t = time.monotonic()
    begun = await cdp.event("Page.downloadWillBegin", session_id=sid, timeout=3)
    print(f"  downloadWillBegin after the answer: {begun is not None} ({time.monotonic() - t:.3f}s)")
    try:
        await cdp._read_until(lambda m: False, 1.5)
    except TimeoutError:
        pass
    for e in cdp.events:
        if "ownload" in e["method"]:
            print(f"  {e['method']} session={'agent' if e.get('sessionId') == sid else e.get('sessionId')} "
                  f"{json.dumps(e['params'])}")
    print(f"  all event methods: {sorted({e['method'] for e in cdp.events})}")
    await cdp.close()


async def protocol():
    proto = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/protocol"))
    page = next(d for d in proto["domains"] if d["domain"] == "Page")
    nav = next(c for c in page["commands"] if c["name"] == "navigate")
    print("Page.navigate returns:", json.dumps(nav.get("returns"), indent=None))
    for name in ("downloadWillBegin", "downloadProgress"):
        ev = next(e for e in page["events"] if e["name"] == name)
        print(f"Page.{name}: deprecated={ev.get('deprecated', False)} experimental={ev.get('experimental', False)} "
              f"params={json.dumps(ev['parameters'])}")
    browser = next(d for d in proto["domains"] if d["domain"] == "Browser")
    print("Browser events:", [e["name"] for e in browser.get("events", [])])


def main():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    before = user_downloads()
    print(f"run dir {RUN}\n~/Downloads statement* before: {before}")
    try:
        abx("open", BASE + "/dl.html")
        print("downloads:", files())
        s = abx("snapshot")
        abx("click", ref(s.stdout, "Download statement"))
        print("downloads after click:", files())
        abx("open", BASE + "/statement.csv")
        print("downloads after open:", files())
        s = abx("snapshot")
        abx("click", ref(s.stdout, "Statement in a new tab"))
        print("downloads after new-tab click:", files())
        abx("snapshot")
        abx("open", BASE + "/dl.html")
        s = abx("snapshot")
        abx("click", ref(s.stdout, "No content"))
        abx("open", BASE + "/empty.txt")
        asyncio.run(protocol())
        asyncio.run(raw("/statement.csv"))
        print("downloads after raw navigate:", files())
        asyncio.run(raw("/empty.txt"))
        print("server hits:", HITS)
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        print(f"~/Downloads statement* after: {user_downloads()} (unchanged: {user_downloads() == before})")
        print("downloads final:", files(), [p.stat().st_size for p in sorted(DL.iterdir())])


if __name__ == "__main__":
    sys.exit(main())
