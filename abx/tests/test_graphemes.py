"""Issue #53: `abx type` sends one keystroke per grapheme cluster, not per code point.

A variation selector (U+FE0F in ❤️), a combining mark (e + U+0301) or a keycap (1️⃣) never gets a keydown of its own.
Chrome refuses an `Input.dispatchKeyEvent` text longer than 3 UTF-16 units ("Invalid 'text' parameter", spike
evidence/issues/53-grapheme-type/r1-coder/spike.txt), so a longer cluster (👍🏽, flags, ZWJ sequences) is split into
as few keystrokes as fit, at code point boundaries. Chrome drops a `key` longer than one code point (reports key ''),
so a cluster's key is its first printable code point's key.
"""
import asyncio

import pytest

from abx import human
from abx.page import Tab

FAMILY = "\U0001F468‍\U0001F469‍\U0001F467"  # 👨‍👩‍👧
RAINBOW = "\U0001F3F3️‍\U0001F308"  # 🏳️‍🌈
THUMB = "\U0001F44D\U0001F3FD"  # 👍🏽
FLAG = "\U0001F1EF\U0001F1F5"  # 🇯🇵
HEART = "❤️"  # ❤️
KEYCAP = "1️⃣"  # 1️⃣


def units(s):
    return len(s.encode("utf-16-le")) // 2


@pytest.mark.parametrize("text, strokes", [
    ("a" + HEART + "b", ["a", HEART, "b"]),
    ("é", ["é"]),
    ("José!", ["J", "o", "s", "é", "!"]),
    (KEYCAP, [KEYCAP]),
    ("\U0001F600\U00020000", ["\U0001F600", "\U00020000"]),
    ("José Ñoño 東京", list("José Ñoño 東京")),
    ("　x", ["　", "x"]),
])
def test_one_keystroke_per_cluster(text, strokes):
    assert human.keystrokes(text) == strokes


@pytest.mark.parametrize("text", [FAMILY, RAINBOW, THUMB, FLAG, "x" + FAMILY + HEART])
def test_long_cluster_split_to_fit_cdp_text_cap(text):
    strokes = human.keystrokes(text)
    assert "".join(strokes) == text
    assert all(1 <= units(s) <= 3 for s in strokes)
    assert not any(s in ("‍", "️") for s in strokes)


def test_zwj_family_is_three_keystrokes_not_five():
    assert human.keystrokes(FAMILY) == ["\U0001F468‍", "\U0001F469‍", "\U0001F467"]


def test_heart_vs16_is_one_keydown_with_whole_cluster_as_text():
    ev = human.char_key_events(HEART)
    assert [e["type"] for e in ev] == ["keyDown", "keyUp"]
    assert ev[0]["text"] == HEART and "text" not in ev[1]
    assert all((e["key"], e["code"], e["windowsVirtualKeyCode"], e["modifiers"]) == ("❤", "", 0, 0) for e in ev)


def test_decomposed_accent_is_its_base_letters_key():
    ev = human.char_key_events("é")
    assert [e["type"] for e in ev] == ["keyDown", "keyUp"]
    assert (ev[0]["key"], ev[0]["code"], ev[0]["windowsVirtualKeyCode"], ev[0]["text"]) == ("e", "KeyE", 69, "é")
    ev = human.char_key_events("É")
    assert [e["code"] for e in ev] == ["ShiftLeft", "KeyE", "KeyE", "ShiftLeft"]
    assert ev[1]["text"] == "É" and ev[1]["modifiers"] == 8


def test_zwj_chunk_key_is_its_first_printable_code_point():
    assert human.key_for_char("‍\U0001F308")["key"] == "\U0001F308"
    assert human.key_for_char("\U0001F468‍")["key"] == "\U0001F468"


@pytest.mark.parametrize("s", ["ab", "éx", FAMILY, THUMB])
def test_key_for_char_still_takes_one_keystroke_only(s):
    # two clusters, or a cluster over Chrome's 3-unit text cap, must come through keystrokes()
    with pytest.raises(ValueError):
        human.key_for_char(s)


@pytest.mark.parametrize("text", ["a\tb", "a\nb", "‍", "\x00"])
def test_keystrokes_refuses_unprintable(text):
    with pytest.raises(ValueError):
        human.keystrokes(text)


def test_cli_accepts_zwj_and_variation_selectors():
    from abx import cli
    text = "hi " + FAMILY + HEART + "é"
    assert cli.parser().parse_args(["type", "e3", text]).text == text


def test_type_text_sends_one_text_keydown_per_keystroke(monkeypatch):
    sent = []

    class FakeCDP:
        async def send(self, method, params=None, **kw):
            sent.append((method, params))

    async def no_sleep(_):
        pass

    text = "a" + HEART + FAMILY + "é"
    monkeypatch.setattr(asyncio, "sleep", no_sleep)
    asyncio.run(Tab(FakeCDP(), "t", "s").type_text(text))
    downs = [p["text"] for m, p in sent if m == "Input.dispatchKeyEvent" and p.get("text")]
    assert downs == human.keystrokes(text) == ["a", HEART, "\U0001F468‍", "\U0001F469‍", "\U0001F467",
                                               "é"]


# Review fix wave 1 (R1): a ZWJ joins only a following pictograph (UAX #29 GB11); a stray ZWJ between letters stays on
# the letter before it, so the next letter is its own keystroke with its own key.
def test_stray_zwj_between_letters_does_not_join_the_next_letter():
    strokes = human.keystrokes("foo‍bar")
    assert strokes == ["f", "o", "o‍", "b", "a", "r"]
    assert [human.key_for_char(s)["key"] for s in strokes] == list("foobar")


# Review fix wave 1 (R2): a tag-sequence flag (England) is split at Chrome's text cap into the black flag plus one
# keystroke per emoji tag; a tag piece claims no key instead of being refused.
ENGLAND = "\U0001F3F4\U000E0067\U000E0062\U000E0065\U000E006E\U000E0067\U000E007F"


def test_tag_sequence_flag_is_typable():
    strokes = human.keystrokes(ENGLAND)
    assert "".join(strokes) == ENGLAND and all(1 <= units(s) <= 3 for s in strokes)
    keys = [human.key_for_char(s) for s in strokes]
    assert keys[0]["key"] == "\U0001F3F4"
    assert all((k["key"], k["code"], k["windowsVirtualKeyCode"]) == ("Unidentified", "", 0) for k in keys[1:])
    assert [k["text"] for k in keys] == strokes
    from abx import cli
    assert cli.parser().parse_args(["type", "e3", "go " + ENGLAND]).text == "go " + ENGLAND


def test_lone_emoji_tag_text_is_still_refused():
    with pytest.raises(ValueError):
        human.keystrokes("\U000E0067")
