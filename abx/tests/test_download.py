"""#290: an act that makes Chrome download a file says so. A click on a link to an attachment, or `open` of its URL,
leaves the page as it was while Chrome saves the file; abx prints `download: <suggested name> (<state>)` before the url
line and exits 0, where main printed a bare `ok` (click) or `error: navigation failed: net::ERR_ABORTED` (open).
Drives cli.main through abx's own CDP class over a fake websocket that sends what Chrome 158 sends
(evidence/issues/290-download-report/r1-coder/repro/spike_download.txt). No Chrome needed."""
import asyncio
import json

import pytest

from abx import chrome, cli
from abx.cdp import CDP

PAGE, FILE = "http://127.0.0.1:8771/dl.html", "http://127.0.0.1:8771/statement.csv"
GUID = "7ac247b0-07f9-4d4d-93de-85d230e9d51c"


class Browser:
    """The browser end of abx's websocket: answers every call. With `download`, a click and `Page.navigate` start a
    download of FILE on the agent tab's session as Chrome 158 does: downloadWillBegin and a first progress before the
    call's answer, and the file completes 0.3 s later. Without it, `Page.navigate` gets Chrome's answer for a response
    that is neither a page nor a file (HTTP 204): net::ERR_ABORTED, isDownload false."""

    def __init__(self, download):
        self.download, self.inbox = download, asyncio.Queue()

    def put(self, **msg):
        self.inbox.put_nowait(json.dumps(msg))

    def progress(self, received, state):
        self.put(method="Page.downloadProgress", sessionId="S",
                 params={"guid": GUID, "totalBytes": 26, "receivedBytes": received, "state": state})

    async def send(self, raw):
        msg = json.loads(raw)
        method, result, starts = msg["method"], {}, False
        if method == "Target.getTargets":
            result = {"targetInfos": [{"targetId": "T", "type": "page", "url": PAGE}]}
        elif method == "Target.attachToTarget":
            result = {"sessionId": "S"}
        elif method == "Page.navigate":
            result = {"frameId": "F", "loaderId": "L", "errorText": "net::ERR_ABORTED", "isDownload": self.download}
            starts = self.download
        elif method == "Input.dispatchMouseEvent":
            starts = self.download and msg["params"]["type"] == "mouseReleased"
        if starts:
            self.put(method="Page.downloadWillBegin", sessionId="S",
                     params={"frameId": "F", "guid": GUID, "url": FILE, "suggestedFilename": "statement.csv"})
            self.progress(0, "inProgress")
        self.put(id=msg["id"], result=result, **({"sessionId": msg["sessionId"]} if "sessionId" in msg else {}))
        if starts:
            self.progress(26, "inProgress")
            asyncio.get_running_loop().call_later(0.3, self.progress, 26, "completed")

    async def recv(self):
        return await self.inbox.get()

    async def close(self):
        pass


class Tab:
    """The agent's tab, showing PAGE, which no act changes; a click is one press and release sent to the browser."""

    def __init__(self, cdp, target_id, session_id, mouse=None):
        self.cdp, self.target_id, self.sid, self.mouse = cdp, target_id, session_id, mouse

    async def send(self, method, params=None, **kw):
        return await self.cdp.send(method, params, session_id=self.sid, **kw)

    async def read(self, expr, default, wait=5.0):
        return default

    async def location(self):
        return [PAGE, "Downloads"]

    async def settle(self, max_s=10.0, nav_s=0.0):
        return True

    async def challenge(self):
        return None

    async def screenshot(self, path):
        return str(path)

    async def viewport(self):
        return 1200, 800, 0, 0

    async def click_at(self, x, y):
        for kind in ("mousePressed", "mouseReleased"):
            await self.send("Input.dispatchMouseEvent", {"type": kind, "x": x, "y": y, "button": "left",
                                                         "clickCount": 1})


def browser_for(monkeypatch, tmp_path, download):
    browser = Browser(download)

    async def connect(url, **kw):
        return CDP(browser, 5)

    monkeypatch.setattr(cli.CDP, "connect", staticmethod(connect))
    monkeypatch.setattr(cli, "Tab", Tab)
    monkeypatch.setattr(chrome, "ensure", lambda *a: "ws://127.0.0.1:1/devtools/browser/fake")
    monkeypatch.setattr(chrome, "user_data_dir", lambda port: None)
    monkeypatch.setattr(chrome, "frontmost", lambda: (1, "com.example.terminal"))
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: None)
    monkeypatch.setattr(cli.sys, "platform", "darwin")
    for name in ("ABX_PROFILE",):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("ABX_HOME", str(tmp_path))
    monkeypatch.setenv("ABX_PORT", "9")
    monkeypatch.setenv("ABX_PACE", "0")
    monkeypatch.setenv("ABX_AGENT", "saver")
    (tmp_path / "agents").mkdir()
    (tmp_path / "agents" / "saver.json").write_text(json.dumps({"targetId": "T"}))
    return browser


def run_abx(argv, capsys):
    with pytest.raises(SystemExit) as e:
        cli.main(argv)
    return e.value.code, capsys.readouterr().out.splitlines()


@pytest.mark.parametrize("argv", [["click", "300,200"], ["open", FILE]], ids=["click", "open"])
def test_an_act_that_downloads_a_file_says_so_and_exits_0(monkeypatch, tmp_path, capsys, argv):
    browser_for(monkeypatch, tmp_path, download=True)

    code, out = run_abx(argv, capsys)

    assert code == 0, out
    assert out == ["ok", "download: statement.csv (completed)", f"url={PAGE} title=Downloads"]


def test_a_click_that_downloads_nothing_prints_no_download_line(monkeypatch, tmp_path, capsys):
    browser_for(monkeypatch, tmp_path, download=False)

    code, out = run_abx(["click", "300,200"], capsys)

    assert code == 0 and out == ["ok", f"url={PAGE} title=Downloads"], out


def test_open_aborted_without_a_download_still_fails(monkeypatch, tmp_path, capsys):
    browser_for(monkeypatch, tmp_path, download=False)

    code, out = run_abx(["open", FILE], capsys)

    assert code == 1, out
    assert out[0] == "error: navigation failed: net::ERR_ABORTED"
    assert not any(line.startswith("download:") for line in out)
