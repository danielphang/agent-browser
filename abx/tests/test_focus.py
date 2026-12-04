"""Frontmost-app parsing and the focus-restore decision (round-2 defect 1), left-modifier location (defect 6).
Fixtures are real `lsappinfo` output: evidence/02-tests-r1/probe-validate.txt (unlocked, Ghostty frontmost) and
this machine with the screen locked (`lsappinfo info -only pid -only bundleid <front ASN>`)."""
from abx import chrome, human

GHOSTTY = '''[ NULL ]  ASN:0x0-0x159159: (in front)
    bundleID="com.mitchellh.ghostty"
    bundle path=[ NULL ]
    executable path=[ NULL ]
 !cgsConnection !signalled type=[ NULL ]  flavor=[ NULL ]  Version=[ NULL ]  Arch=!!none
'''  # from `-only bundleid` (no pid field)
LOGINWINDOW = '''[ NULL ]  ASN:0x0-0x1001: (in front)
    bundleID="com.apple.loginwindow"
    bundle path=[ NULL ]
    executable path=[ NULL ]
    pid = 633 !cgsConnection !signalled type=[ NULL ]  flavor=[ NULL ]  Version=[ NULL ]  Arch=!!none
'''
NO_BUNDLE = '''[ NULL ]  [ NULL ]
    bundleID=[ NULL ]
    bundle path=[ NULL ]
    executable path=[ NULL ]
    pid = 633 !cgsConnection !signalled type=[ NULL ]  flavor=[ NULL ]  Version=[ NULL ]  Arch=!!none
'''


def test_parse_front_real_output():
    assert chrome.parse_front(GHOSTTY) == (None, "com.mitchellh.ghostty")
    assert chrome.parse_front(LOGINWINDOW) == (633, "com.apple.loginwindow")
    assert chrome.parse_front(NO_BUNDLE) == (633, None)
    assert chrome.parse_front("") == (None, None)


def test_should_restore_only_when_agent_chrome_took_front():
    assert chrome.should_restore(69992, 48433, 48433)          # Ghostty -> our Chrome: restore
    assert not chrome.should_restore(69992, 69992, 48433)      # nothing changed
    assert not chrome.should_restore(48433, 48433, 48433)      # our Chrome was already in front
    assert not chrome.should_restore(69992, 500, 48433)        # user's daily Chrome (other pid) in front: not ours
    assert not chrome.should_restore(None, 48433, 48433)       # unknown previous app
    assert not chrome.should_restore(69992, 48433, None)       # agent Chrome pid unknown


def test_activate_cmd_by_bundle_unless_chrome():
    assert chrome.activate_cmd(69992, "com.mitchellh.ghostty") == ["open", "-b", "com.mitchellh.ghostty"]
    cmd = chrome.activate_cmd(500, "com.google.Chrome")  # the user's daily Chrome: same bundle id, so by PID
    assert cmd[:3] == ["osascript", "-l", "JavaScript"] and "runningApplicationWithProcessIdentifier(500)" in cmd[-1]
    assert chrome.activate_cmd(500, None)[0] == "osascript"


def test_left_modifiers_carry_location_1():
    evs = human.char_key_events("A") + human.press_key_events("Control+Alt+Meta+Shift+Tab") + human.clear_key_events()
    for e in evs:
        if e["code"] in ("ShiftLeft", "MetaLeft", "AltLeft", "ControlLeft"):
            assert e["location"] == 1, e
        else:
            assert e.get("location", 0) == 0, e


def test_late_popup_front_is_given_back_on_next_command(monkeypatch, tmp_path):
    """#4 S4: a page opens a tab after `abx click` returned and Chrome takes the front. The next command adopts that
    tab and gives the front back to the app that was frontmost when the previous command ended."""
    import asyncio
    import json
    from abx import cli

    class FakeCDP:
        def __init__(self, pages):
            self.pages = pages

        async def send(self, method, params=None, **kw):
            assert method == "Target.getTargets"
            return {"targetInfos": self.pages}

        async def attach(self, tid):
            return "S-" + tid

    class FakeTab:
        def __init__(self, cdp, tid, sid, mouse=None):
            self.target_id, self.mouse = tid, mouse

        async def location(self):
            return "http://x/b.html", "b"

    restored = []
    monkeypatch.setattr(cli, "Tab", FakeTab)
    monkeypatch.setattr(chrome, "restore_front", lambda before, port: restored.append(before))
    monkeypatch.setattr(chrome, "frontmost", lambda: (69992, "com.mitchellh.ghostty"))
    page = lambda tid, opener=None: {"targetId": tid, "type": "page", "url": "http://x/", "openerId": opener}

    # previous command: ends with the user's terminal frontmost -> recorded in the agent state
    first = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": str(tmp_path)})
    first.cdp, first.state = FakeCDP([page("A")]), {"targetId": "A"}
    first.state_path.parent.mkdir(parents=True)
    asyncio.run(first.close())

    # next command: the page opened B in between -> adopt it and give the front back
    nxt = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": str(tmp_path)})
    nxt.state = json.loads(nxt.state_path.read_text())
    nxt.cdp = FakeCDP([page("A"), page("B", opener="A")])
    asyncio.run(nxt.attach())
    assert nxt.tab.target_id == "B"
    assert restored == [(69992, "com.mitchellh.ghostty")]

    # no late tab -> no restore (the user may have switched to the agent window on purpose)
    restored.clear()
    again = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": str(tmp_path)})
    again.state, again.cdp = {"targetId": "B", "seen": ["A", "B"], "front": [1, "x"]}, FakeCDP([page("A"), page("B")])
    asyncio.run(again.attach())
    assert restored == []
