"""Reviewer r2 probe (#309): a page ref of `upload` whose page loads anew during the pacing wait."""
from test_stale_ref import *  # noqa: F401,F403
from test_stale_ref import FakeChrome, Document, LIST, rows, ROWS, Process, snapshot, ref_to, paced


def test_upload_page_ref_refused_when_the_page_loads_during_the_wait(monkeypatch, tmp_path):
    fake = FakeChrome()
    fake.page = Document(LIST, rows(ROWS), Process())
    out, state = snapshot(monkeypatch, tmp_path, fake)
    old = ref_to(out, "button", "Cancel 9:20 AM")
    err = paced(monkeypatch, tmp_path, fake, state, ["upload", str(old), "/etc/hosts"],
                lambda: setattr(fake, "page", Document(LIST, rows(["7:00 AM"] + ROWS), Process())))
    print("upload result:", repr(str(err)), "inputs:", fake.inputs, "pressed:", fake.pressed)
    assert (str(err), fake.inputs, fake.pressed) == ("stale ref, run snapshot", 0, [])
