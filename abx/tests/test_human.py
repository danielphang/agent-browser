"""human.py: mouse path, click point, key table/events, key timing, scroll steps.
DESIGN-abx.md v2.1 `abx click` / `abx type` / `abx press` / `abx scroll`; TELLS C2-C4, C6, C9, C10."""
import math
import random
import statistics

import pytest

from abx import human

SEEDS = range(60)


def rngs():
    return [random.Random(s) for s in SEEDS]


def nominal_ms(dist, width):
    return 250 + 120 * math.log2(1 + dist / width)


def perp_dev(p, a, b):
    (x, y), (ax, ay), (bx, by) = p, a, b
    L = math.hypot(bx - ax, by - ay)
    return abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / L


def proj(p, a, b):
    (x, y), (ax, ay), (bx, by) = p, a, b
    L = math.hypot(bx - ax, by - ay)
    return ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L


CASES = [((100, 100), (700, 500), 120), ((640, 400), (660, 410), 40), ((50, 600), (1200, 80), 20), ((300, 300), (300, 700), 300)]


# ---- origin (C10) ----------------------------------------------------------
def test_initial_pointer_near_centre_never_origin():
    pts = set()
    for r in rngs():
        x, y = human.initial_pointer(1280, 800, r)
        assert (x, y) != (0, 0)
        assert abs(x - 640) <= 320 and abs(y - 400) <= 200, (x, y)
        pts.add((round(x, 3), round(y, 3)))
    assert len(pts) > 30, "origin must be random, not a fixed point"


# ---- click point (C3) ------------------------------------------------------
def test_click_point_inside_inner_60_percent_and_not_fixed():
    box = (200, 300, 150, 40)
    pts = []
    for r in rngs():
        x, y = human.click_point(box, r)
        assert 200 + 0.2 * 150 - 1e-9 <= x <= 200 + 0.8 * 150 + 1e-9
        assert 300 + 0.2 * 40 - 1e-9 <= y <= 300 + 0.8 * 40 + 1e-9
        pts.append((x, y))
    assert len({(round(x, 2), round(y, 2)) for x, y in pts}) > 30
    assert sum(1 for x, y in pts if (round(x, 1), round(y, 1)) == (275.0, 320.0)) < 3, "not always the exact centre"


# ---- mouse path (C2, C9) ---------------------------------------------------
@pytest.mark.parametrize("start,end,width", CASES)
def test_path_starts_at_origin_ends_at_target(start, end, width):
    for r in rngs():
        p = human.mouse_path(start, end, width, r)
        assert p[0][0] == pytest.approx(start[0]) and p[0][1] == pytest.approx(start[1]) and p[0][2] == 0
        assert math.hypot(p[-1][0] - end[0], p[-1][1] - end[1]) <= 0.5


def test_path_ends_inside_target_box_when_aimed_at_click_point():
    box = (900, 500, 60, 30)
    for r in rngs():
        end = human.click_point(box, r)
        p = human.mouse_path(human.initial_pointer(1280, 800, r), end, box[2], r)
        x, y, _ = p[-1]
        assert box[0] <= x <= box[0] + box[2] and box[1] <= y <= box[1] + box[3]


@pytest.mark.parametrize("start,end,width", CASES)
def test_path_intervals_8_to_16_ms_and_at_least_10_moves(start, end, width):
    for r in rngs():
        p = human.mouse_path(start, end, width, r)
        ts = [t for _, _, t in p]
        gaps = [b - a for a, b in zip(ts, ts[1:])]
        assert all(8 - 1e-6 <= g <= 16 + 1e-6 for g in gaps), gaps
        assert len(p) - 1 >= 10, "need >= 10 mouseMoved events per path"


@pytest.mark.parametrize("start,end,width", CASES)
def test_path_duration_within_formula_25pct(start, end, width):
    d = math.dist(start, end)
    nom = nominal_ms(d, width)
    durs = []
    for r in rngs():
        total = human.mouse_path(start, end, width, r)[-1][2]
        assert 0.75 * nom - 16 <= total <= 1.25 * nom + 16, (total, nom)
        durs.append(total)
    assert statistics.pstdev(durs) > 1, "duration must be jittered"


def test_long_path_is_not_a_straight_line():
    a, b = (100, 700), (1100, 150)
    d = math.dist(a, b)
    devs = []
    for r in rngs():
        p = human.mouse_path(a, b, 80, r)
        dev = max(perp_dev((x, y), a, b) for x, y, _ in p)
        assert dev >= 2, "a long move must curve"
        devs.append(dev)
    assert statistics.median(devs) >= 0.02 * d
    assert len({round(v, 1) for v in devs}) > 30, "control points must be jittered per call"


def test_path_progress_monotone_ish():
    a, b = (200, 200), (900, 600)
    d = math.dist(a, b)
    for r in rngs():
        pr = [proj((x, y), a, b) for x, y, _ in human.mouse_path(a, b, 60, r)]
        assert all(-0.05 * d <= v <= 1.05 * d for v in pr)
        assert all(q - p >= -0.05 * d for p, q in zip(pr, pr[1:])), "no big backtracking"


def test_path_eases_in_and_out():
    a, b = (100, 400), (1000, 420)
    ok = 0
    for r in rngs():
        p = human.mouse_path(a, b, 60, r)
        steps = [math.dist(p[i][:2], p[i + 1][:2]) for i in range(len(p) - 1)]
        n = len(steps)
        k = max(1, int(n * 0.15))
        mid = statistics.mean(steps[n // 3: 2 * n // 3])
        if mid > 1.3 * statistics.mean(steps[:k]) and mid > 1.3 * statistics.mean(steps[-k:]):
            ok += 1
    assert ok >= 0.9 * len(SEEDS)


def test_zero_length_move_does_not_crash():
    p = human.mouse_path((400, 300), (400, 300), 50, random.Random(1))
    assert p[0][2] == 0 and math.hypot(p[-1][0] - 400, p[-1][1] - 300) <= 0.5


# ---- viewport (#183) -------------------------------------------------------
VIEW = (1280, 800)


def near_edge(edge, r):
    """A random point 1-45 px in from one edge of VIEW (0 top, 1 right, 2 bottom, 3 left), anywhere along it."""
    w, h = VIEW
    d = r.uniform(1, 45)
    return [(r.uniform(1, w - 1), d), (w - d, r.uniform(1, h - 1)), (r.uniform(1, w - 1), h - d),
            (d, r.uniform(1, h - 1))][edge]


def test_paths_between_edge_points_stay_inside_viewport():
    r = random.Random(183)
    for i in range(2000):
        edge = i % 4
        a, b = near_edge(edge, r), near_edge(edge if r.random() < 0.75 else r.randrange(4), r)
        for x, y, _ in human.mouse_path(a, b, r.uniform(20, 200), r, viewport=VIEW):
            assert 0 <= x < VIEW[0] and 0 <= y < VIEW[1], (i, a, b, (x, y))


def test_top_bar_path_still_curves_inside_viewport():
    a, b = (180, 30), (1080, 30)
    devs = []
    for r in rngs():
        p = human.mouse_path(a, b, 60, r, viewport=VIEW)
        assert all(0 <= y < VIEW[1] for _, y, _ in p)
        devs.append(max(perp_dev((x, y), a, b) for x, y, _ in p))
    assert min(devs) >= 2 and statistics.median(devs) >= 0.02 * math.dist(a, b), "the bow flips, it is not dropped"
    assert len({round(v, 1) for v in devs}) > 30


def test_zero_length_move_is_one_point():
    for r in rngs():
        assert human.mouse_path((400, 300), (400, 300), 50, r) == [(400, 300, 0.0)]
        assert human.mouse_path((400, 300), (400, 300), 50, r, viewport=VIEW) == [(400, 300, 0.0)]


def test_top_bar_bow_as_large_as_mid_screen():
    def median_bow(row):
        a, b = (180, row), (1080, row)
        return statistics.median(max(perp_dev((x, y), a, b) for x, y, _ in human.mouse_path(a, b, 60, r, viewport=VIEW))
                                 for r in rngs())
    assert median_bow(30) >= 0.9 * median_bow(400), "near an edge the bow changes side, not size"


def test_path_in_a_short_viewport_flattens_to_stay_inside():
    short = (1400, 200)
    for r in rngs():
        for x, y, _ in human.mouse_path((50, 100), (1350, 100), 60, r, viewport=short):
            assert 0 <= x < short[0] and 0 <= y < short[1], (x, y)


def test_hold_40_to_140_ms():
    hs = [human.hold_ms(r) for r in rngs()]
    assert all(40 <= h <= 140 for h in hs)
    assert statistics.pstdev(hs) > 5


# ---- key table -------------------------------------------------------------
def us_table():
    t = {}
    for i, c in enumerate("abcdefghijklmnopqrstuvwxyz"):
        t[c] = (f"Key{c.upper()}", 65 + i, False)
        t[c.upper()] = (f"Key{c.upper()}", 65 + i, True)
    for i, c in enumerate("0123456789"):
        t[c] = (f"Digit{c}", 48 + i, False)
    for c, d in zip(")!@#$%^&*(", "0123456789"):
        t[c] = (f"Digit{d}", 48 + int(d), True)
    t[" "] = ("Space", 32, False)
    for plain, shifted, code, kc in [("`", "~", "Backquote", 192), ("-", "_", "Minus", 189), ("=", "+", "Equal", 187),
                                     ("[", "{", "BracketLeft", 219), ("]", "}", "BracketRight", 221),
                                     ("\\", "|", "Backslash", 220), (";", ":", "Semicolon", 186),
                                     ("'", '"', "Quote", 222), (",", "<", "Comma", 188), (".", ">", "Period", 190),
                                     ("/", "?", "Slash", 191)]:
        t[plain] = (code, kc, False)
        t[shifted] = (code, kc, True)
    return t


def test_us_table_covers_all_printable_ascii():
    t = us_table()
    assert set(t) == {chr(i) for i in range(0x20, 0x7F)}
    for ch, (code, kc, shift) in t.items():
        k = human.key_for_char(ch)
        assert k["key"] == ch and k["text"] == ch, ch
        assert k["code"] == code, (ch, k)
        assert k["windowsVirtualKeyCode"] == kc, (ch, k)
        assert k["shift"] is shift, ch


@pytest.mark.parametrize("ch", ["\t", "\n", "\x00", "\u200d", "ab", ""])
def test_unprintable_chars_raise(ch):
    with pytest.raises(ValueError):
        human.key_for_char(ch)
    with pytest.raises(ValueError):
        human.char_key_events(ch)


# Issue #10: non-ASCII. An accented Latin letter is the key of its base letter (a layout with that letter on the key);
# anything else claims no physical key (code "", keyCode 0). One keyDown with text, then keyUp; no IME "Process" key.
@pytest.mark.parametrize("ch, code, kc", [("é", "KeyE", 69), ("ñ", "KeyN", 78), ("ü", "KeyU", 85), ("ç", "KeyC", 67)])
def test_accented_lowercase_on_base_key(ch, code, kc):
    k = human.key_for_char(ch)
    assert (k["key"], k["code"], k["windowsVirtualKeyCode"], k["text"], k["shift"]) == (ch, code, kc, ch, False)
    ev = human.char_key_events(ch)
    assert [e["type"] for e in ev] == ["keyDown", "keyUp"]
    assert all((e["key"], e["code"], e["windowsVirtualKeyCode"], e["modifiers"]) == (ch, code, kc, 0) for e in ev)
    assert ev[0]["text"] == ch and "text" not in ev[1]


@pytest.mark.parametrize("ch, code, kc", [("Ñ", "KeyN", 78), ("É", "KeyE", 69)])
def test_accented_capital_wrapped_in_shift(ch, code, kc):
    assert human.key_for_char(ch)["shift"] is True
    ev = human.char_key_events(ch)
    assert [e["code"] for e in ev] == ["ShiftLeft", code, code, "ShiftLeft"]
    assert ev[1]["text"] == ch and ev[1]["key"] == ch and ev[1]["windowsVirtualKeyCode"] == kc
    assert ev[1]["modifiers"] == 8


@pytest.mark.parametrize("ch", ["東", "京", "😀", "€", "ß", "Ø"])
def test_char_without_base_key_claims_no_key(ch):
    k = human.key_for_char(ch)
    assert (k["key"], k["code"], k["windowsVirtualKeyCode"], k["text"], k["shift"]) == (ch, "", 0, ch, False)
    ev = human.char_key_events(ch)
    assert [e["type"] for e in ev] == ["keyDown", "keyUp"]
    assert ev[0]["text"] == ch and "text" not in ev[1]
    assert all(e["key"] == ch and e["key"] != "Process" and e["windowsVirtualKeyCode"] != 229 for e in ev)


@pytest.mark.parametrize("ch", ["\u3000", "\u00a0", "\u202f"])
def test_unicode_spaces_claim_no_key(ch):
    # Space separators other than " " are not isprintable(), but a full-width IME space (山田　太郎) or NBSP is text.
    k = human.key_for_char(ch)
    assert (k["key"], k["code"], k["windowsVirtualKeyCode"], k["text"], k["shift"]) == (ch, "", 0, ch, False)
    assert [e["type"] for e in human.char_key_events(ch)] == ["keyDown", "keyUp"]


# Issue #279: emoji and symbols newer than the running Python's Unicode tables (U+1FAE9, U+1FADF, U+1FAEA: Unicode 16-17;
# U+20C1 Saudi riyal sign: Unicode 17) are text Chrome inserts, so they type as a character with no key.
@pytest.mark.parametrize("ch", ["\U0001fae9", "\U0001fadf", "\U0001faea", "⃁"])
def test_char_newer_than_python_unicode_claims_no_key(ch):
    k = human.key_for_char(ch)
    assert (k["key"], k["code"], k["windowsVirtualKeyCode"], k["text"], k["shift"]) == (ch, "", 0, ch, False)
    ev = human.char_key_events(ch)
    assert [e["type"] for e in ev] == ["keyDown", "keyUp"]
    assert ev[0]["text"] == ch and "text" not in ev[1]


@pytest.mark.parametrize("ch", ["\u2028", "\u2029", "\ud83d", "\ue000"])
def test_separators_surrogates_and_private_use_raise(ch):
    with pytest.raises(ValueError):
        human.key_for_char(ch)


def test_cli_accepts_emoji_newer_than_python():
    from abx import cli
    assert cli.parser().parse_args(["type", "e30", "so tired \U0001fae9"]).text == "so tired \U0001fae9"


@pytest.mark.parametrize("ch", ["\uffff", "\U0010ffff"])
def test_noncharacter_claims_no_key_on_every_python(ch):
    from abx import cli
    k = human.key_for_char(ch)
    assert (k["key"], k["code"], k["windowsVirtualKeyCode"], k["text"], k["shift"]) == (ch, "", 0, ch, False)
    assert cli.parser().parse_args(["type", "e30", f"a{ch}b"]).text == f"a{ch}b"


def test_cli_accepts_non_ascii_text():
    from abx import cli
    a = cli.parser().parse_args(["type", "e3", "José Ñoño 東京"])
    assert a.text == "José Ñoño 東京"


def test_cli_still_refuses_unprintable_text(capsys):
    from abx import cli
    with pytest.raises(SystemExit) as e:
        cli.parser().parse_args(["type", "e3", "a\tb"])
    assert e.value.code == 2 and "cannot type" in capsys.readouterr().err


def test_char_events_unshifted():
    ev = human.char_key_events("h")
    assert [e["type"] for e in ev] == ["keyDown", "keyUp"]
    for e in ev:
        assert (e["key"], e["code"], e["windowsVirtualKeyCode"]) == ("h", "KeyH", 72)
        assert e.get("modifiers", 0) == 0
    assert ev[0]["text"] == "h" and "text" not in ev[1]


def test_char_events_capital_wrapped_in_shift():
    ev = human.char_key_events("H")
    assert len(ev) == 4
    sd, kd, ku, su = ev
    assert sd["type"] in ("keyDown", "rawKeyDown") and sd["code"] == "ShiftLeft" and sd["key"] == "Shift"
    assert sd["windowsVirtualKeyCode"] == 16 and sd.get("modifiers") == 8 and "text" not in sd
    assert kd["type"] == "keyDown" and kd["text"] == "H" and kd["key"] == "H" and kd["code"] == "KeyH"
    assert kd["windowsVirtualKeyCode"] == 72 and kd["modifiers"] == 8
    assert ku["type"] == "keyUp" and ku["code"] == "KeyH" and ku["modifiers"] == 8 and "text" not in ku
    assert su["type"] == "keyUp" and su["code"] == "ShiftLeft" and su.get("modifiers", 0) == 0


def test_char_events_shifted_symbol():
    ev = human.char_key_events("!")
    assert [e["code"] for e in ev] == ["ShiftLeft", "Digit1", "Digit1", "ShiftLeft"]
    assert ev[1]["text"] == "!" and ev[1]["windowsVirtualKeyCode"] == 49


# ---- press -----------------------------------------------------------------
PRESS = {"Enter": ("Enter", "Enter", 13), "Tab": ("Tab", "Tab", 9), "Escape": ("Escape", "Escape", 27),
         "Backspace": ("Backspace", "Backspace", 8), "ArrowUp": ("ArrowUp", "ArrowUp", 38),
         "ArrowDown": ("ArrowDown", "ArrowDown", 40), "ArrowLeft": ("ArrowLeft", "ArrowLeft", 37),
         "ArrowRight": ("ArrowRight", "ArrowRight", 39), "PageUp": ("PageUp", "PageUp", 33),
         "PageDown": ("PageDown", "PageDown", 34), "Home": ("Home", "Home", 36), "End": ("End", "End", 35),
         "Space": (" ", "Space", 32)}


@pytest.mark.parametrize("name", list(PRESS))
def test_press_named_keys(name):
    key, code, kc = PRESS[name]
    ev = human.press_key_events(name)
    downs = [e for e in ev if e["type"] in ("keyDown", "rawKeyDown")]
    ups = [e for e in ev if e["type"] == "keyUp"]
    assert len(downs) == 1 and len(ups) == 1 and ev[0] is downs[0] and ev[-1] is ups[0]
    for e in ev:
        assert (e["key"], e["code"], e["windowsVirtualKeyCode"]) == (key, code, kc)


def test_press_enter_exact_fields():
    d = human.press_key_events("Enter")[0]
    assert d["type"] == "keyDown" and d["text"] == "\r" and d["key"] == "Enter" and d["code"] == "Enter"
    assert d["windowsVirtualKeyCode"] == 13


def test_press_space_has_text():
    assert human.press_key_events("Space")[0]["text"] == " "


def test_press_with_modifiers():
    ev = human.press_key_events("Shift+Tab")
    assert [(e["type"] == "keyUp", e["code"]) for e in ev] == [(False, "ShiftLeft"), (False, "Tab"), (True, "Tab"),
                                                              (True, "ShiftLeft")]
    assert ev[1]["modifiers"] == 8 and ev[2]["modifiers"] == 8
    ev = human.press_key_events("Control+Alt+ArrowLeft")
    main = [e for e in ev if e["code"] == "ArrowLeft"]
    assert len(main) == 2 and all(e["modifiers"] == 3 for e in main)
    assert ev[0]["code"] in ("ControlLeft", "AltLeft") and ev[-1]["code"] in ("ControlLeft", "AltLeft")
    codes = {e["code"]: e["windowsVirtualKeyCode"] for e in ev}
    assert codes["ControlLeft"] == 17 and codes["AltLeft"] == 18
    ev = human.press_key_events("Meta+ArrowUp")
    assert ev[0]["code"] == "MetaLeft" and ev[0]["windowsVirtualKeyCode"] == 91 and ev[1]["modifiers"] == 4


@pytest.mark.parametrize("bad", ["F13", "Hyper+Enter", "", "Enterr"])
def test_press_unknown_raises(bad):
    with pytest.raises(ValueError):
        human.press_key_events(bad)


# #169: Chrome on a Mac sends, with a key's down, the editing commands macOS binds to the chord (Cocoa's standard key
# bindings, as Playwright's macEditingCommands lists them); Blink scrolls and moves the caret by them, so a Cmd chord
# sent without them does nothing.
def _main_down(spec):
    code = PRESS[spec.split("+")[-1]][1]
    return next(e for e in human.press_key_events(spec) if e["code"] == code and e["type"] != "keyUp")


@pytest.mark.parametrize("spec, commands", [
    ("Meta+ArrowUp", ["moveToBeginningOfDocument"]), ("Meta+ArrowDown", ["moveToEndOfDocument"]),
    ("Meta+ArrowLeft", ["moveToLeftEndOfLine"]), ("Meta+ArrowRight", ["moveToRightEndOfLine"]),
    ("Meta+Backspace", ["deleteToBeginningOfLine"]),
    ("Shift+Meta+ArrowUp", ["moveToBeginningOfDocumentAndModifySelection"]),
    ("Meta+Shift+ArrowUp", ["moveToBeginningOfDocumentAndModifySelection"]),
    ("Alt+ArrowLeft", ["moveWordLeft"]), ("Alt+Backspace", ["deleteWordBackward"]),
    ("Alt+ArrowUp", ["moveBackward", "moveToBeginningOfParagraph"]),
    ("Alt+Shift+ArrowRight", ["moveWordRightAndModifySelection"]),
    ("Control+ArrowLeft", ["moveToLeftEndOfLine"]), ("Alt+Control+Backspace", ["deleteWordBackward"]),
    ("ArrowUp", ["moveUp"]), ("Backspace", ["deleteBackward"]), ("Home", ["scrollToBeginningOfDocument"]),
    ("End", ["scrollToEndOfDocument"]), ("PageDown", ["scrollPageDown"]),
    ("Shift+Home", ["moveToBeginningOfDocumentAndModifySelection"]),
])
def test_press_sends_the_mac_editing_commands_with_the_main_down(spec, commands):
    down = _main_down(spec)
    assert down["commands"] == commands
    assert [e for e in human.press_key_events(spec) if e.get("commands")] == [down]


@pytest.mark.parametrize("spec", ["Enter", "Shift+Enter", "Meta+Enter", "Control+Enter", "Alt+Enter", "Space",
                                  "Meta+Space", "Tab", "Shift+Tab", "Control+Alt+ArrowLeft"])
def test_press_chord_with_no_editing_command_sends_none(spec):
    assert not any(e.get("commands") for e in human.press_key_events(spec))


@pytest.mark.parametrize("spec, bits", [("Meta+Enter", 4), ("Control+Enter", 2), ("Alt+Enter", 1), ("Meta+Space", 4),
                                        ("Control+Space", 2), ("Alt+Space", 1), ("Shift+Meta+Enter", 12)])
def test_press_with_alt_control_or_meta_sends_no_text(spec, bits):
    assert not any("text" in e for e in human.press_key_events(spec))
    down = _main_down(spec)
    assert down["type"] == "rawKeyDown" and down["modifiers"] == bits


@pytest.mark.parametrize("spec, text", [("Shift+Enter", "\r"), ("Shift+Space", " ")])
def test_press_with_shift_alone_keeps_the_text(spec, text):
    down = _main_down(spec)
    assert down["type"] == "keyDown" and down["text"] == text and down["modifiers"] == 8


# #360: one printable character, alone or after modifiers, goes on its US-keyboard key with Shift held when the
# character needs it. With Shift in the chord a key reports its shifted character, as on a real keyboard; after Meta,
# Control or Alt a letter names its key (Meta+K is Cmd+K). Delete is a named key. Eight chords Chrome keeps for itself
# are refused before anything is sent.
def _sent(spec):
    return [(e["type"], e["key"], e["code"], e["windowsVirtualKeyCode"], e["modifiers"], e.get("text"))
            for e in human.press_key_events(spec)]


SHIFT_DOWN, SHIFT_UP = ("rawKeyDown", "Shift", "ShiftLeft", 16, 8, None), ("keyUp", "Shift", "ShiftLeft", 16, 0, None)


@pytest.mark.parametrize("spec, sent", [
    ("/", [("keyDown", "/", "Slash", 191, 0, "/"), ("keyUp", "/", "Slash", 191, 0, None)]),
    ("k", [("keyDown", "k", "KeyK", 75, 0, "k"), ("keyUp", "k", "KeyK", 75, 0, None)]),
    ("?", [SHIFT_DOWN, ("keyDown", "?", "Slash", 191, 8, "?"), ("keyUp", "?", "Slash", 191, 8, None), SHIFT_UP]),
    ("K", [SHIFT_DOWN, ("keyDown", "K", "KeyK", 75, 8, "K"), ("keyUp", "K", "KeyK", 75, 8, None), SHIFT_UP]),
    ("+", [SHIFT_DOWN, ("keyDown", "+", "Equal", 187, 8, "+"), ("keyUp", "+", "Equal", 187, 8, None), SHIFT_UP]),
    ("Delete", [("rawKeyDown", "Delete", "Delete", 46, 0, None), ("keyUp", "Delete", "Delete", 46, 0, None)]),
    ("Meta+k", [("rawKeyDown", "Meta", "MetaLeft", 91, 4, None), ("rawKeyDown", "k", "KeyK", 75, 4, None),
                ("keyUp", "k", "KeyK", 75, 4, None), ("keyUp", "Meta", "MetaLeft", 91, 0, None)]),
    ("Control+Shift+T", [("rawKeyDown", "Control", "ControlLeft", 17, 2, None),
                         ("rawKeyDown", "Shift", "ShiftLeft", 16, 10, None), ("rawKeyDown", "T", "KeyT", 84, 10, None),
                         ("keyUp", "T", "KeyT", 84, 10, None), ("keyUp", "Shift", "ShiftLeft", 16, 2, None),
                         ("keyUp", "Control", "ControlLeft", 17, 0, None)]),
    ("Meta++", [("rawKeyDown", "Meta", "MetaLeft", 91, 4, None), ("rawKeyDown", "Shift", "ShiftLeft", 16, 12, None),
                ("rawKeyDown", "+", "Equal", 187, 12, None), ("keyUp", "+", "Equal", 187, 12, None),
                ("keyUp", "Shift", "ShiftLeft", 16, 4, None), ("keyUp", "Meta", "MetaLeft", 91, 0, None)]),
])
def test_press_printable_characters_and_delete(spec, sent):
    assert _sent(spec) == sent


@pytest.mark.parametrize("spec, same", [("Meta+K", "Meta+k"), ("Alt+B", "Alt+b"), ("Meta+Shift+k", "Meta+Shift+K"),
                                        ("Control+Shift+t", "Control+Shift+T"), ("Shift+k", "K"), ("Shift+/", "?"),
                                        ("Shift+1", "!"), ("Shift+?", "?")])
def test_press_letter_case_and_shift_follow_the_keyboard(spec, same):
    assert _sent(spec) == _sent(same)


@pytest.mark.parametrize("spec", ["Meta+k", "Meta+K", "Control+Shift+T", "Alt+a", "Meta+?", "Control+/", "Meta+Delete"])
def test_press_character_chord_with_meta_control_or_alt_sends_no_text(spec):
    ev = human.press_key_events(spec)
    assert not any("text" in e for e in ev)
    assert {e["type"] for e in ev} == {"rawKeyDown", "keyUp"}


@pytest.mark.parametrize("spec", ["/", "?", "k", "Delete", "Meta+k", "Meta+b", "Meta+i", "Control+Shift+T",
                                  "Shift+Delete", "Alt+Delete", "Meta+Delete"])
def test_press_new_keys_send_no_editing_command(spec):
    assert not any("commands" in e for e in human.press_key_events(spec))


def test_press_meta_a_sends_the_select_all_that_type_clear_sends():
    assert human.press_key_events("Meta+a")[1] == human.clear_key_events()[1]


RESERVED = ["Meta+T", "Meta+W", "Meta+L", "Meta+N", "Meta+Q", "Meta+R", "Meta+Shift+T", "Meta+,"]


@pytest.mark.parametrize("spec", RESERVED + ["Meta+t", "Meta+w", "Meta+l", "Meta+n", "Meta+q", "Meta+r",
                                             "Meta+Shift+t", "Shift+Meta+T"])
def test_press_refuses_browser_shortcuts_as_a_usage_error(spec, capsys):
    from abx import cli
    with pytest.raises(ValueError):
        human.press_key_events(spec)
    with pytest.raises(SystemExit) as e:
        cli.parser().parse_args(["press", spec])
    assert e.value.code == 2 and "browser shortcut" in capsys.readouterr().err


@pytest.mark.parametrize("spec", ["Meta+k", "Meta+b", "Meta+i", "Control+t", "Control+w", "Alt+t", "Meta+Shift+k", "/",
                                  "Delete"])
def test_cli_accepts_page_shortcuts(spec):
    from abx import cli
    assert cli.parser().parse_args(["press", spec]).key == spec


@pytest.mark.parametrize("bad", ["Foo", "Meta+Foo", "Meta+", "comma", "ab", "Hyper+k", "F1"])
def test_cli_refuses_unknown_keys(bad, capsys):
    from abx import cli
    with pytest.raises(SystemExit) as e:
        cli.parser().parse_args(["press", bad])
    assert e.value.code == 2 and "unknown key" in capsys.readouterr().err


@pytest.mark.parametrize("spec", ["Meta+Meta+T", "Meta+Meta+,", "Shift+Meta+Shift+T", "Shift+Shift+k",
                                  "Meta+Meta+ArrowUp"])
def test_cli_refuses_a_repeated_modifier(spec, capsys):
    from abx import cli
    with pytest.raises(SystemExit) as e:
        cli.parser().parse_args(["press", spec])
    assert e.value.code == 2 and "unknown key" in capsys.readouterr().err


@pytest.mark.parametrize("spec", ["Meta+漢", "Shift+漢", "Control+😀", "Alt+\xa0"])
def test_cli_refuses_a_modifier_on_a_character_no_key_types(spec, capsys):
    from abx import cli
    with pytest.raises(SystemExit) as e:
        cli.parser().parse_args(["press", spec])
    assert e.value.code == 2 and "unknown key" in capsys.readouterr().err


@pytest.mark.parametrize("ch", ["漢", "😀", "\xa0"])
def test_press_sends_a_lone_character_no_key_types_as_type_does(ch):
    assert human.press_key_events(ch) == human.char_key_events(ch)


def test_clear_sequence_select_all_without_text():
    ev = human.clear_key_events()
    assert ev[0]["code"] == "MetaLeft" and ev[0]["type"] in ("keyDown", "rawKeyDown") and ev[0].get("modifiers") == 4
    a_down = ev[1]
    assert a_down["type"] in ("keyDown", "rawKeyDown")
    assert (a_down["key"], a_down["code"], a_down["windowsVirtualKeyCode"]) == ("a", "KeyA", 65)
    assert a_down["modifiers"] == 4 and a_down["commands"] == ["selectAll"] and "text" not in a_down
    assert ev[2]["type"] == "keyUp" and ev[2]["code"] == "KeyA"
    assert ev[3]["type"] == "keyUp" and ev[3]["code"] == "MetaLeft"
    assert [e["code"] for e in ev[4:]] == ["Backspace", "Backspace"]
    assert ev[4]["windowsVirtualKeyCode"] == 8 and ev[5]["type"] == "keyUp"
    assert all("text" not in e for e in ev)


# ---- key timing (C6) -------------------------------------------------------
def test_key_timings_shape_and_variance():
    r = random.Random(7)
    t = human.key_timings(400, r)
    assert len(t) == 400
    dwell = [d for d, _ in t]
    flight = [f for _, f in t]
    assert all(50 <= d <= 120 for d in dwell)
    assert all(f > 0 for f in flight)
    assert statistics.pstdev(dwell) > 5, "uniform dwell is a tell (beh.key.uniform)"
    assert statistics.pstdev(flight) > 5, "uniform flight is a tell (beh.key.uniform)"
    assert max(flight) < 3000


def test_key_timings_flight_distribution():
    t = human.key_timings(4000, random.Random(11))
    flight = [f for _, f in t]
    med = statistics.median(flight)
    assert 115 <= med <= 170, med
    slow = sum(1 for f in flight if f >= 300) / len(flight)
    assert 0.02 <= slow <= 0.25, slow


def test_key_timings_short_and_seeded_variation():
    assert human.key_timings(0, random.Random(1)) == []
    assert human.key_timings(5, random.Random(1)) != human.key_timings(5, random.Random(2))
    # even a 5-char word must not be uniform
    for s in range(20):
        t = human.key_timings(5, random.Random(s))
        assert len({round(d, 1) for d, _ in t}) > 1


# ---- scroll steps (C7) -----------------------------------------------------
@pytest.mark.parametrize("total", [600, -600, 100, 1234, -95])
def test_scroll_steps(total):
    for r in rngs():
        steps = human.scroll_steps(total, r)
        assert sum(d for d, _ in steps) == pytest.approx(total, abs=0.5)
        assert all((d > 0) == (total > 0) for d, _ in steps)
        assert all(80 <= abs(d) <= 120 for d, _ in steps[:-1])
        assert 0 < abs(steps[-1][0]) <= 120
        assert all(30 <= ms <= 90 for _, ms in steps)
