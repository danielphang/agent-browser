"""Human-like input shapes: pointer paths, key events and timings, wheel steps. Pure (no I/O); ms and CSS px."""
import math
import unicodedata

_SHIFTED = dict(zip('~!@#$%^&*()_+{}|:"<>?', "`1234567890-=[]\\;',./"))
_PUNCT = {"`": ("Backquote", 192), "-": ("Minus", 189), "=": ("Equal", 187), "[": ("BracketLeft", 219),
          "]": ("BracketRight", 221), "\\": ("Backslash", 220), ";": ("Semicolon", 186), "'": ("Quote", 222),
          ",": ("Comma", 188), ".": ("Period", 190), "/": ("Slash", 191), " ": ("Space", 32)}
_NAMED = {"Enter": ("Enter", 13, "\r"), "Tab": ("Tab", 9, None), "Escape": ("Escape", 27, None),
          "Backspace": ("Backspace", 8, None), "ArrowUp": ("ArrowUp", 38, None), "ArrowDown": ("ArrowDown", 40, None),
          "ArrowLeft": ("ArrowLeft", 37, None), "ArrowRight": ("ArrowRight", 39, None),
          "PageUp": ("PageUp", 33, None), "PageDown": ("PageDown", 34, None), "Home": ("Home", 36, None),
          "End": ("End", 35, None), "Space": (" ", 32, " ")}
_MODS = {"Alt": ("AltLeft", 18, 1), "Control": ("ControlLeft", 17, 2), "Meta": ("MetaLeft", 91, 4),
         "Shift": ("ShiftLeft", 16, 8)}

_LEFT_MODIFIERS = {code for code, _, _ in _MODS.values()}


def initial_pointer(viewport_w, viewport_h, rng):
    return (viewport_w / 2 + rng.uniform(-0.25, 0.25) * viewport_w,
            viewport_h / 2 + rng.uniform(-0.25, 0.25) * viewport_h)


def click_point(box, rng):
    x, y, w, h = box
    return x + w * rng.uniform(0.2, 0.8), y + h * rng.uniform(0.2, 0.8)


def mouse_path(start, end, target_width, rng):
    """Cubic Bezier from start to end, bowed to one side, eased in/out, one point every 8-16 ms."""
    (x0, y0), (x3, y3) = start, end
    dx, dy = x3 - x0, y3 - y0
    dist = math.hypot(dx, dy)
    duration = (250 + 120 * math.log2(1 + dist / max(target_width, 1))) * rng.uniform(0.8, 1.2)
    side = rng.choice((-1, 1))
    nx, ny = -dy, dx  # normal (length == dist)
    a, b = rng.uniform(0.2, 0.4), rng.uniform(0.6, 0.8)
    o1, o2 = side * rng.uniform(0.05, 0.2), side * rng.uniform(0.02, 0.15)
    p1 = (x0 + a * dx + o1 * nx, y0 + a * dy + o1 * ny)
    p2 = (x0 + b * dx + o2 * nx, y0 + b * dy + o2 * ny)
    ts = [0.0]
    while ts[-1] < duration:
        ts.append(ts[-1] + rng.uniform(8, 16))
    pts = []
    for t in ts:
        u = t / ts[-1]
        s = u * u * (3 - 2 * u)  # ease-in-out
        c = [(1 - s) ** 3, 3 * (1 - s) ** 2 * s, 3 * (1 - s) * s * s, s ** 3]
        pts.append((c[0] * x0 + c[1] * p1[0] + c[2] * p2[0] + c[3] * x3,
                    c[0] * y0 + c[1] * p1[1] + c[2] * p2[1] + c[3] * y3, t))
    pts[0], pts[-1] = (x0, y0, 0.0), (x3, y3, ts[-1])
    return pts


def hold_ms(rng):
    return rng.uniform(40, 140)


_ZWJ, _CDP_TEXT_CAP = "\u200d", 3  # Chrome refuses a dispatchKeyEvent text over 3 UTF-16 units (#53 spike)
_NO_KEY = {"key": "Unidentified", "code": "", "windowsVirtualKeyCode": 0, "shift": False}


def _units(s):
    return len(s.encode("utf-16-le")) // 2


def _typable(ch):
    return ch.isprintable() or unicodedata.category(ch) == "Zs"


def _tag(s):
    return len(s) == 1 and 0xE0020 <= ord(s) <= 0xE007F  # emoji tag (subdivision flags such as England)


def _extends(prev, ch):
    """True if ch belongs to the grapheme cluster ending in prev (a simplified UAX #29): combining marks, variation
    selectors, skin-tone modifiers, emoji tags, a ZWJ, a symbol (emoji) after a ZWJ, and the second of a
    regional-indicator pair. A letter after a stray ZWJ starts a new cluster (GB11 joins only pictographs)."""
    cp, ri = ord(ch), lambda c: 0x1F1E6 <= ord(c) <= 0x1F1FF
    return (unicodedata.category(ch) in ("Mn", "Me", "Mc") or 0xFE00 <= cp <= 0xFE0F or 0xE0100 <= cp <= 0xE01EF
            or 0x1F3FB <= cp <= 0x1F3FF or _tag(ch) or ch == _ZWJ
            or (prev[-1] == _ZWJ and unicodedata.category(ch) == "So")
            or (len(prev) == 1 and ri(prev) and ri(ch)))


def graphemes(text):
    out = []
    for ch in text:
        if out and _extends(out[-1], ch):
            out[-1] += ch
        else:
            out.append(ch)
    return out


def keystrokes(text):
    """The text of each keystroke (#53): one grapheme cluster, so a variation selector or combining mark never gets a
    keydown of its own; a cluster over Chrome's text cap (👍🏽, flags, ZWJ sequences) is split at code points into as
    few keystrokes as fit. ValueError if a cluster does not start with a printable character."""
    out = []
    for cl in graphemes(text):
        if not _typable(cl[0]):
            raise ValueError(f"{cl!r} is not a printable character")
        out.append("")
        for ch in cl:
            if out[-1] and _units(out[-1] + ch) > _CDP_TEXT_CAP:
                out.append("")
            out[-1] += ch
    return out


def key_for_char(ch):
    """US-layout key for printable ASCII. Other printable chars and spaces (#10): an accented Latin letter is its base
    letter's key (as a layout with that letter on the key reports it); anything else, e.g. CJK, emoji, NBSP or the
    ideographic space U+3000, claims no physical key (code "", keyCode 0). A keystroke of several code points from one
    cluster (#53: ❤️, e + U+0301) takes its first printable code point's key, with the whole keystroke as text: Chrome
    reports an empty `key` for a longer one. A lone emoji tag (a split-off piece of a subdivision flag) claims no key."""
    if (len(ch) > 1 or _tag(ch)) and len(graphemes(ch)) == 1 and _units(ch) <= _CDP_TEXT_CAP:
        base = next((c for c in ch if c.isprintable()), None)
        return {**(key_for_char(base) if base else _NO_KEY), "text": ch}
    if len(ch) != 1 or not _typable(ch):
        raise ValueError(f"{ch!r} is not a single printable character")
    if not ch.isascii():
        base = unicodedata.normalize("NFD", ch)[0]
        if not (base.isascii() and base.isalpha()):
            return {"key": ch, "code": "", "windowsVirtualKeyCode": 0, "text": ch, "shift": False}
        return {**key_for_char(base.lower()), "key": ch, "text": ch, "shift": ch.isupper()}
    base = _SHIFTED.get(ch, ch.lower())
    if base.isalpha():
        code, kc = f"Key{base.upper()}", ord(base.upper())
    elif base.isdigit():
        code, kc = f"Digit{base}", ord(base)
    else:
        code, kc = _PUNCT[base]
    return {"key": ch, "code": code, "windowsVirtualKeyCode": kc, "text": ch, "shift": ch.isupper() or ch in _SHIFTED}


def _ev(type_, key, code, kc, modifiers=0, **extra):
    if code in _LEFT_MODIFIERS:
        extra["location"] = 1  # left-hand key, as a real keyboard reports it
    return {"type": type_, "key": key, "code": code, "windowsVirtualKeyCode": kc, "modifiers": modifiers, **extra}


def char_key_events(ch):
    k = key_for_char(ch)
    base = (k["key"], k["code"], k["windowsVirtualKeyCode"])
    if not k["shift"]:
        return [_ev("keyDown", *base, text=ch), _ev("keyUp", *base)]
    return [_ev("rawKeyDown", "Shift", "ShiftLeft", 16, 8), _ev("keyDown", *base, 8, text=ch),
            _ev("keyUp", *base, 8), _ev("keyUp", "Shift", "ShiftLeft", 16)]


def press_key_events(spec):
    *mods, name = spec.split("+")
    if name not in _NAMED or any(m not in _MODS for m in mods):
        raise ValueError(f"unknown key {spec!r}")
    out, bits = [], 0
    for m in mods:
        code, kc, bit = _MODS[m]
        bits |= bit
        out.append(_ev("rawKeyDown", m, code, kc, bits))
    key, kc, text = _NAMED[name]
    main = (key, name, kc, bits)
    out += [_ev("keyDown", *main, text=text) if text else _ev("rawKeyDown", *main), _ev("keyUp", *main)]
    for m in reversed(mods):
        code, kc, bit = _MODS[m]
        bits &= ~bit
        out.append(_ev("keyUp", m, code, kc, bits))
    return out


def clear_key_events():
    """Cmd+A (as an editing command, no text) then Backspace."""
    return [_ev("rawKeyDown", "Meta", "MetaLeft", 91, 4), _ev("rawKeyDown", "a", "KeyA", 65, 4, commands=["selectAll"]),
            _ev("keyUp", "a", "KeyA", 65, 4), _ev("keyUp", "Meta", "MetaLeft", 91),
            _ev("rawKeyDown", "Backspace", "Backspace", 8), _ev("keyUp", "Backspace", "Backspace", 8)]


def key_timings(n, rng):
    out = []
    for _ in range(n):
        flight = rng.uniform(300, 900) if rng.random() < 0.06 else min(rng.lognormvariate(math.log(140), 0.45), 2500)
        out.append((rng.uniform(50, 120), flight))
    return out


def scroll_steps(total_px, rng):
    sign, left, steps = (1 if total_px > 0 else -1), abs(total_px), []
    while left > 0:
        d = min(rng.uniform(80, 120), left)
        steps.append((sign * d, rng.uniform(30, 90)))
        left -= d
    return steps
