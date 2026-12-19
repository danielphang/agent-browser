"""#8 `abx upload <ref> <file>...`: a trusted click on the ref opens the file chooser, which abx intercepts and answers
with DOM.setFileInputFiles on the input Chrome names (DECISIONS.md D-8, TELLS.md C18). Fakes stand in for Chrome; the
real-Chrome proof is stealth-check/t_abx.py "upload: ..." on www/upload.html and www/upframes.html (#188)."""
import asyncio

import pytest

from abx import cli
from abx.page import Tab

UPLOAD_CALLS = {"Page.enable", "Page.disable", "Page.setInterceptFileChooserDialog", "DOM.setFileInputFiles"}


class FakeCDP:
    """Records CDP calls; `event` answers Page.fileChooserOpened with `chooser` (None: no chooser opened)."""

    def __init__(self, chooser, folder=False):
        self.chooser, self.folder, self.sent, self.waited = chooser, folder, [], []

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        self.sent.append((method, params or {}))
        return {"Page.createIsolatedWorld": {"executionContextId": 1}, "DOM.resolveNode": {"object": {"objectId": "o"}},
                "Runtime.callFunctionOn": {"result": {"value": self.folder}}}.get(method, {})

    async def event(self, method, *, session_id=None, timeout=None):
        self.waited.append((method, session_id, timeout))
        self.sent.append(("<wait " + method + ">", {}))
        return self.chooser


def make_run(tmp_path, monkeypatch, files, chooser, ref="e5"):
    run = cli.Run(cli.parser().parse_args(["upload", ref, *map(str, files)]), {"ABX_HOME": str(tmp_path)})
    run.cdp = FakeCDP(chooser)
    run.tab = Tab(run.cdp, "T", "S")

    async def act(kind, fn, domain=None):  # pacing/focus/status are act()'s job, tested elsewhere
        await fn()
    clicked = []

    async def click_ref(ref, **kw):
        clicked.append(ref)
        run.cdp.sent.append(("<click>", {"ref": ref, **kw}))

    async def check_ref():
        pass

    async def no_sleep(s):
        pass
    monkeypatch.setattr(run, "act", act)
    monkeypatch.setattr(run, "click_ref", click_ref)
    monkeypatch.setattr(run, "check_ref", check_ref)
    monkeypatch.setattr(run, "settle", lambda *a, **k: no_sleep(0))
    monkeypatch.setattr(cli.asyncio, "sleep", no_sleep)
    return run, clicked


@pytest.fixture
def two_files(tmp_path):
    a, b = tmp_path / "cv.pdf", tmp_path / "photo one.png"
    a.write_text("pdf")
    b.write_text("png")
    return a, b


def order(run):
    return [m for m, _ in run.cdp.sent if m in UPLOAD_CALLS or m.startswith("<")]


def test_parser_upload_resolves_paths(tmp_path, two_files, monkeypatch):
    monkeypatch.chdir(tmp_path)
    a = cli.parser().parse_args(["upload", "e12", "cv.pdf", str(two_files[1])])
    assert a.command == "upload" and a.ref == 12
    assert a.files == [str(two_files[0].resolve()), str(two_files[1].resolve())]


@pytest.mark.parametrize("argv", [["upload", "e12"], ["upload", "e12", "/no/such/file.pdf"],
                                  ["upload", "300,200", "FILE"], ["upload", "e12", "DIR"]])
def test_parser_upload_usage_errors(tmp_path, two_files, argv, capsys):
    argv = [str(two_files[0]) if x == "FILE" else str(tmp_path) if x == "DIR" else x for x in argv]
    with pytest.raises(SystemExit) as e:
        cli.parser().parse_args(argv)
    assert e.value.code == 2


def test_upload_clicks_then_sets_the_files_on_the_input_chrome_names(tmp_path, monkeypatch, two_files):
    chooser = {"frameId": "T", "mode": "selectMultiple", "backendNodeId": 72}
    run, clicked = make_run(tmp_path, monkeypatch, two_files, chooser)
    asyncio.run(run.cmd_upload())
    assert clicked == [5]
    # Page is enabled by act() (#11) and stays on, so a JS dialog the upload opens is still answered (c2 rebase)
    assert order(run) == ["Page.setInterceptFileChooserDialog", "<click>",
                          "<wait Page.fileChooserOpened>", "DOM.setFileInputFiles",
                          "Page.setInterceptFileChooserDialog"]
    sets = [p for m, p in run.cdp.sent if m == "DOM.setFileInputFiles"][0]
    assert sets == {"files": [str(p.resolve()) for p in two_files], "backendNodeId": 72}
    intercepts = [p for m, p in run.cdp.sent if m == "Page.setInterceptFileChooserDialog"]
    assert intercepts == [{"enabled": True}, {"enabled": False}]
    assert run.cdp.waited[0][1] == "S"  # waits on this tab's session
    assert any(l == "uploaded: cv.pdf, photo one.png" for l in run.lines), run.lines


def test_upload_without_a_chooser_fails_and_undoes_the_interception(tmp_path, monkeypatch, two_files):
    run, _ = make_run(tmp_path, monkeypatch, two_files[:1], None)
    with pytest.raises(cli.Fail) as e:
        asyncio.run(run.cmd_upload())
    assert "no file chooser" in str(e.value)
    assert "DOM.setFileInputFiles" not in order(run)
    assert order(run)[-1] == "Page.setInterceptFileChooserDialog" and "Page.disable" not in order(run)


def test_upload_two_files_into_a_single_file_input_is_refused(tmp_path, monkeypatch, two_files):
    run, _ = make_run(tmp_path, monkeypatch, two_files, {"frameId": "T", "mode": "selectSingle", "backendNodeId": 7})
    with pytest.raises(cli.Fail) as e:
        asyncio.run(run.cmd_upload())
    assert "one file" in str(e.value)
    assert "DOM.setFileInputFiles" not in order(run)
    assert order(run)[-1] == "Page.setInterceptFileChooserDialog"


def test_upload_one_file_into_a_single_file_input(tmp_path, monkeypatch, two_files):
    run, _ = make_run(tmp_path, monkeypatch, two_files[:1], {"frameId": "T", "mode": "selectSingle",
                                                             "backendNodeId": 7})
    asyncio.run(run.cmd_upload())
    assert run.lines[-1] == "uploaded: cv.pdf"


def test_upload_into_a_folder_input_is_refused(tmp_path, monkeypatch, two_files):
    """webkitdirectory: Chrome drops the files and fires `cancel` (r1-verifier V-1), so refuse instead of a false ok."""
    run, _ = make_run(tmp_path, monkeypatch, two_files[:1], {"frameId": "T", "mode": "selectMultiple",
                                                             "backendNodeId": 9})
    run.cdp.folder = True
    with pytest.raises(cli.Fail) as e:
        asyncio.run(run.cmd_upload())
    assert "folder" in str(e.value)
    assert "DOM.setFileInputFiles" not in order(run)
    assert order(run)[-1] == "Page.setInterceptFileChooserDialog" and "Page.disable" not in order(run)


# ---- c2 (rebase onto #9 iframes, #11 dialogs) -------------------------------
def test_upload_clicks_with_the_see_through_file_input_guard(tmp_path, monkeypatch, two_files):
    """Only `upload` relaxes the click guard for transparent file inputs (STYLE_JS/COVER_JS `fileOk`)."""
    run, _ = make_run(tmp_path, monkeypatch, two_files[:1], {"frameId": "T", "mode": "selectSingle",
                                                             "backendNodeId": 7})
    asyncio.run(run.cmd_upload())
    assert [p for m, p in run.cdp.sent if m == "<click>"] == [{"ref": 5, "file_ok": True}]


def test_upload_never_disables_the_page_domain(tmp_path, monkeypatch, two_files):
    """act() enables Page for JS dialogs (#11); turning it off would leave a dialog the upload opens unanswered."""
    run, _ = make_run(tmp_path, monkeypatch, two_files[:1], {"frameId": "T", "mode": "selectSingle",
                                                             "backendNodeId": 7})
    asyncio.run(run.cmd_upload())
    assert not [m for m, _ in run.cdp.sent if m in ("Page.enable", "Page.disable")]


def test_upload_in_a_cross_site_iframe_is_refused_before_any_click(tmp_path, monkeypatch, two_files):
    """An out-of-process frame has its own session without Page enabled: no chooser event would come (#9)."""
    run, clicked = make_run(tmp_path, monkeypatch, two_files[:1], None, ref="f1e5")
    run.frame_tabs[1] = Tab(run.cdp, "F1", "S-OOPIF", parent=run.tab, owner=3, oopif=True, key=1)
    with pytest.raises(cli.Fail) as e:
        asyncio.run(run.cmd_upload())
    assert "cross-site iframe" in str(e.value)
    assert clicked == [] and not order(run)


def test_upload_in_a_frame_nested_in_a_cross_site_iframe_is_refused_before_any_click(tmp_path, monkeypatch,
                                                                                      two_files):
    """A same-site frame inside an out-of-process one shares that frame's session, where Page is not enabled (R2-1)."""
    run, clicked = make_run(tmp_path, monkeypatch, two_files[:1], None, ref="f2e5")
    run.frame_tabs[1] = Tab(run.cdp, "F1", "S-OOPIF", parent=run.tab, owner=3, oopif=True, key=1)
    run.frame_tabs[2] = Tab(run.cdp, "F2", "S-OOPIF", parent=run.frame_tabs[1], owner=4, key=2)
    with pytest.raises(cli.Fail) as e:
        asyncio.run(run.cmd_upload())
    assert "cross-site iframe" in str(e.value)
    assert clicked == [] and not order(run)


def test_upload_in_a_same_site_iframe_uses_the_frame_world(tmp_path, monkeypatch, two_files):
    """An in-process frame shares the page's session: intercept, wait and set there (#9)."""
    run, clicked = make_run(tmp_path, monkeypatch, two_files[:1], {"frameId": "F1", "mode": "selectSingle",
                                                                   "backendNodeId": 7}, ref="f1e5")
    run.frame_tabs[1] = Tab(run.cdp, "F1", "S", parent=run.tab, owner=3, key=1)
    asyncio.run(run.cmd_upload())
    assert [str(r) for r in clicked] == ["f1e5"] and run.cdp.waited[0][1] == "S"
    assert [p for m, p in run.cdp.sent if m == "DOM.setFileInputFiles"] == [{"files": [str(two_files[0].resolve())],
                                                                             "backendNodeId": 7}]
    assert run.lines[-1] == "uploaded: cv.pdf"
