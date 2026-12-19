"""#276 proof on a fake Chrome: `abx open` through cli.main lands on a new document with HTTP `status` and `title`.
Prints exit code, stdout, pacing.json and the actions.jsonl row. Run with PYTHONPATH at the abx source to test."""
import json
import os
import sys
import tempfile
from pathlib import Path

from abx import chrome, cli, page


class FakeChrome:
    def __init__(self, href, title, status):
        self.href, self.title, self.status, self.doc, self.handlers = href, title, status, 1.0, {}

    async def send(self, method, params=None, **kw):
        if method == "Target.getTargets":
            return {"targetInfos": [{"targetId": "T", "type": "page", "url": self.href}]}
        if method == "Target.createTarget":
            return {"targetId": "T"}
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 7}
        if method == "Page.navigate":
            self.doc = 2.0
            return {}
        if method != "Runtime.evaluate":
            return {}
        values = {cli.DOC_JS: [self.doc, self.status], "[location.href, document.title]": [self.href, self.title],
                  f"[document.title, {page.FRAMES_JS}]": [self.title, []], page.SETTLE_JS: [self.href, 9, "complete", 0]}
        return {"result": {"value": values.get(params["expression"])}}

    async def attach(self, target_id):
        return "S"

    async def close(self):
        pass


def run(title, status):
    home = Path(tempfile.mkdtemp())
    fake = FakeChrome("https://shop.test/", title, status)

    async def connect(url, **kw):
        return fake
    chrome.ensure = lambda port, profile: "ws://fake"
    chrome.frontmost = lambda: (1, "com.example.terminal")
    chrome.restore_front = lambda before, port: None
    cli.CDP.connect = connect
    for k in ("ABX_PROFILE", "ABX_PROFILE_NAME", "ABX_AGENT", "ABX_PACE", "ABX_MAX_WAIT"):
        os.environ.pop(k, None)
    os.environ.update(ABX_HOME=str(home), ABX_PORT="9399")
    real_stdout, sys.stdout = sys.stdout, open(home / "stdout.txt", "w")
    try:
        cli.main(["open", fake.href])
    except SystemExit as e:
        code = e.code
    finally:
        sys.stdout.close()
        sys.stdout = real_stdout
    st = json.loads((home / "pacing.json").read_text())
    rows = [json.loads(l) for f in home.glob("runs/*/actions.jsonl") for l in f.read_text().splitlines()]
    held = st["next"]["shop.test"] - rows[0]["ts"] - rows[0]["duration_s"]
    print(f"--- HTTP {status}, title {title!r}\nexit={code}")
    print("stdout:\n  " + "\n  ".join((home / "stdout.txt").read_text().splitlines()))
    print(f"pacing.json backoff={st.get('backoff')} mult={st.get('mult')} next slot on shop.test {held:.0f}s after exit")
    print(f"actions.jsonl status={[r['status'] for r in rows]}\n")


print(f"abx source: {Path(cli.__file__).resolve()}\n")
run("Too Many Requests", 429)
run("Just a moment...", 429)
run("Access denied | shop.test used Cloudflare to restrict access", 429)
run("Just a moment...", 503)
run("Just a moment...", 403)
