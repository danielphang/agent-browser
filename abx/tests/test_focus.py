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
