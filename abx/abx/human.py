"""Human-like input shapes: pointer paths, key events and timings, wheel steps. Pure (no I/O); ms and CSS px."""
import math
import re
import unicodedata

_SHIFTED = dict(zip('~!@#$%^&*()_+{}|:"<>?', "`1234567890-=[]\\;',./"))
_SHIFT_OF = {base: shifted for shifted, base in _SHIFTED.items()}
_PUNCT = {"`": ("Backquote", 192), "-": ("Minus", 189), "=": ("Equal", 187), "[": ("BracketLeft", 219),
          "]": ("BracketRight", 221), "\\": ("Backslash", 220), ";": ("Semicolon", 186), "'": ("Quote", 222),
          ",": ("Comma", 188), ".": ("Period", 190), "/": ("Slash", 191), " ": ("Space", 32)}
_NAMED = {"Enter": ("Enter", 13, "\r"), "Tab": ("Tab", 9, None), "Escape": ("Escape", 27, None),
          "Backspace": ("Backspace", 8, None), "ArrowUp": ("ArrowUp", 38, None), "ArrowDown": ("ArrowDown", 40, None),
          "ArrowLeft": ("ArrowLeft", 37, None), "ArrowRight": ("ArrowRight", 39, None),
          "PageUp": ("PageUp", 33, None), "PageDown": ("PageDown", 34, None), "Home": ("Home", 36, None),
          "End": ("End", 35, None), "Space": (" ", 32, " "), "Delete": ("Delete", 46, None)}
_MODS = {"Alt": ("AltLeft", 18, 1), "Control": ("ControlLeft", 17, 2), "Meta": ("MetaLeft", 91, 4),
         "Shift": ("ShiftLeft", 16, 8)}
# The editing commands Chrome on a Mac sends with a key's down: macOS's standard key bindings for the chord, as
# Playwright's macEditingCommands lists them (modifiers in this order), insert* commands dropped as Chrome drops them.
_MAC_ORDER = ("Shift", "Control", "Alt", "Meta")
_MAC_COMMANDS = {
    "Backspace": "deleteBackward", "ArrowUp": "moveUp", "ArrowDown": "moveDown", "ArrowLeft": "moveLeft",
    "ArrowRight": "moveRight", "Home": "scrollToBeginningOfDocument", "End": "scrollToEndOfDocument",
    "PageUp": "scrollPageUp", "PageDown": "scrollPageDown",
    "Shift+Backspace": "deleteBackward", "Shift+ArrowUp": "moveUpAndModifySelection",
    "Shift+ArrowDown": "moveDownAndModifySelection", "Shift+ArrowLeft": "moveLeftAndModifySelection",
    "Shift+ArrowRight": "moveRightAndModifySelection", "Shift+Home": "moveToBeginningOfDocumentAndModifySelection",
    "Shift+End": "moveToEndOfDocumentAndModifySelection", "Shift+PageUp": "pageUpAndModifySelection",
    "Shift+PageDown": "pageDownAndModifySelection",
    "Control+Backspace": "deleteBackwardByDecomposingPreviousCharacter", "Control+ArrowUp": "scrollPageUp",
    "Control+ArrowDown": "scrollPageDown", "Control+ArrowLeft": "moveToLeftEndOfLine",
    "Control+ArrowRight": "moveToRightEndOfLine",
    "Shift+Control+Backspace": "deleteBackwardByDecomposingPreviousCharacter", "Shift+Control+ArrowUp": "scrollPageUp",
    "Shift+Control+ArrowDown": "scrollPageDown", "Shift+Control+ArrowLeft": "moveToLeftEndOfLineAndModifySelection",
    "Shift+Control+ArrowRight": "moveToRightEndOfLineAndModifySelection",
    "Alt+Backspace": "deleteWordBackward", "Alt+ArrowUp": "moveBackward moveToBeginningOfParagraph",
    "Alt+ArrowDown": "moveForward moveToEndOfParagraph", "Alt+ArrowLeft": "moveWordLeft",
    "Alt+ArrowRight": "moveWordRight", "Alt+PageUp": "pageUp", "Alt+PageDown": "pageDown",
    "Shift+Alt+Backspace": "deleteWordBackward", "Shift+Alt+ArrowUp": "moveParagraphBackwardAndModifySelection",
    "Shift+Alt+ArrowDown": "moveParagraphForwardAndModifySelection",
    "Shift+Alt+ArrowLeft": "moveWordLeftAndModifySelection", "Shift+Alt+ArrowRight": "moveWordRightAndModifySelection",
    "Shift+Alt+PageUp": "pageUp", "Shift+Alt+PageDown": "pageDown",
    "Control+Alt+Backspace": "deleteWordBackward", "Shift+Control+Alt+Backspace": "deleteWordBackward",
    "Meta+Backspace": "deleteToBeginningOfLine", "Meta+ArrowUp": "moveToBeginningOfDocument",
    "Meta+ArrowDown": "moveToEndOfDocument", "Meta+ArrowLeft": "moveToLeftEndOfLine",
    "Meta+ArrowRight": "moveToRightEndOfLine",
    "Shift+Meta+Backspace": "deleteToBeginningOfLine",
    "Shift+Meta+ArrowUp": "moveToBeginningOfDocumentAndModifySelection",
    "Shift+Meta+ArrowDown": "moveToEndOfDocumentAndModifySelection",
    "Shift+Meta+ArrowLeft": "moveToLeftEndOfLineAndModifySelection",
    "Shift+Meta+ArrowRight": "moveToRightEndOfLineAndModifySelection",
    "Meta+KeyA": "selectAll",
}
# Chrome's own shortcuts on a Mac (new tab, close tab, address bar, new window, quit, reload, reopen closed tab,
# settings), which `press` refuses (#360).
_RESERVED = {"Meta+KeyT", "Meta+KeyW", "Meta+KeyL", "Meta+KeyN", "Meta+KeyQ", "Meta+KeyR", "Shift+Meta+KeyT",
             "Meta+Comma"}

_LEFT_MODIFIERS = {code for code, _, _ in _MODS.values()}


def initial_pointer(viewport_w, viewport_h, rng):
    return (viewport_w / 2 + rng.uniform(-0.25, 0.25) * viewport_w,
            viewport_h / 2 + rng.uniform(-0.25, 0.25) * viewport_h)


def approach_start(point, viewport, rng):
    """Where a pointer resting at `point` comes from on a page that has not seen it there (#183): 20-40 px away, inside
    the viewport (mirrored across `point` where it would fall outside)."""
    a, d = rng.uniform(0, 2 * math.pi), rng.uniform(20, 40)
    return tuple(c + o if 0 <= c + o < size else c - o
                 for c, o, size in zip(point, (d * math.cos(a), d * math.sin(a)), viewport))


def click_point(box, rng):
    x, y, w, h = box
    return x + w * rng.uniform(0.2, 0.8), y + h * rng.uniform(0.2, 0.8)


def _room(point, offset, viewport):
    """Largest k in [0, 1] that keeps point + k * offset inside [0, w] x [0, h]."""
    k = 1.0
    for c, d, size in zip(point, offset, viewport):
        if d:
            k = min(k, ((size if d > 0 else 0) - c) / d)
    return max(k, 0.0)


def mouse_path(start, end, target_width, rng, viewport=None):
    """Cubic Bezier from start to end, bowed to one side, eased in/out, one point every 8-16 ms. With `viewport`
    (w, h) the bow keeps both control points inside it, on the other side or flatter if it must, so a path between two
    points inside stays inside (a Bezier stays in the hull of its control points). start == end: that one point."""
    (x0, y0), (x3, y3) = start, end
    dx, dy = x3 - x0, y3 - y0
    dist = math.hypot(dx, dy)
    if not dist:
        return [(x3, y3, 0.0)]
    duration = (250 + 120 * math.log2(1 + dist / max(target_width, 1))) * rng.uniform(0.8, 1.2)
    side = rng.choice((-1, 1))
    nx, ny = -dy, dx  # normal (length == dist)
    a, b = rng.uniform(0.2, 0.4), rng.uniform(0.6, 0.8)
    o1, o2 = side * rng.uniform(0.05, 0.2), side * rng.uniform(0.02, 0.15)
    if viewport:
        chord = [(x0 + f * dx, y0 + f * dy) for f in (a, b)]
        room = {s: min(_room(q, (s * o * nx, s * o * ny), viewport) for q, o in zip(chord, (o1, o2))) for s in (1, -1)}
        s = max(room, key=room.get)
        o1, o2 = s * room[s] * o1, s * room[s] * o2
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


def dialog_ms(chars, rng):
    """Pause before answering a JS dialog: reaction time plus ~30 ms per character read (capped at 100)."""
    return rng.uniform(700, 1300) + 30 * min(chars, 100)


def key_for_char(ch):
    """US-layout key for printable ASCII. Other text (#10): an accented Latin letter is its base letter's key (as a
    layout with that letter on the key reports it); anything else, e.g. CJK, emoji, NBSP, the ideographic space U+3000
    or a character newer than this Python's Unicode tables (category Cn, #279), claims no physical key (code "",
    keyCode 0). Control, format, surrogate, private-use and line or paragraph separator characters are not text."""
    if len(ch) != 1 or unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Co", "Zl", "Zp"):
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
    base = (ch, k["code"], k["windowsVirtualKeyCode"])
    if not k["shift"]:
        return [_ev("keyDown", *base, text=ch), _ev("keyUp", *base)]
    return [_ev("rawKeyDown", "Shift", "ShiftLeft", 16, 8), _ev("keyDown", *base, 8, text=ch),
            _ev("keyUp", *base, 8), _ev("keyUp", "Shift", "ShiftLeft", 16)]


def press_key_events(spec):
    """Key events for `abx press`: modifiers, then a named key (_NAMED) or one printable character on the key
    key_for_char gives it, with Shift held when the character needs it. With Shift in the chord a key reports its
    shifted character; after Meta, Control or Alt a letter names its key (Meta+K is Cmd+K). ValueError for an unknown
    key, a repeated modifier, a modifier on a character no key types (code ""), or a chord in _RESERVED."""
    *mods, name = re.split(r"\+(?=.)", spec)
    if len(set(mods)) < len(mods) or any(m not in _MODS for m in mods):
        raise ValueError(f"unknown key {spec!r}")
    if name in _NAMED:
        key, kc, text = _NAMED[name]
        code = name
    else:
        if name.isascii() and name.isalpha() and set(mods) - {"Shift"}:
            name = name.lower()
        if "Shift" in mods:
            name = _SHIFT_OF.get(name, name.upper())
        try:
            k = key_for_char(name)
        except ValueError:
            raise ValueError(f"unknown key {spec!r}") from None
        if mods and not k["code"]:
            raise ValueError(f"unknown key {spec!r}")
        key, code, kc, text = name, k["code"], k["windowsVirtualKeyCode"], name
        if k["shift"] and "Shift" not in mods:
            mods.append("Shift")
    chord = "+".join(sorted(mods, key=_MAC_ORDER.index) + [code])
    if chord in _RESERVED:
        raise ValueError(f"{spec} is a browser shortcut; abx does not send it")
    out, bits = [], 0
    for m in mods:
        mcode, mkc, bit = _MODS[m]
        bits |= bit
        out.append(_ev("rawKeyDown", m, mcode, mkc, bits))
    main = (key, code, kc, bits)
    down = {"commands": _MAC_COMMANDS[chord].split()} if chord in _MAC_COMMANDS else {}
    if text and set(mods) <= {"Shift"}:  # no keypress for a Cmd, Ctrl or Option chord (TELLS C19)
        down["text"] = text
    out += [_ev("keyDown" if "text" in down else "rawKeyDown", *main, **down), _ev("keyUp", *main)]
    for m in reversed(mods):
        mcode, mkc, bit = _MODS[m]
        bits &= ~bit
        out.append(_ev("keyUp", m, mcode, mkc, bits))
    return out


def clear_key_events():
    """Cmd+A (as an editing command, no text) then Backspace."""
    return [_ev("rawKeyDown", "Meta", "MetaLeft", 91, 4),
            _ev("rawKeyDown", "a", "KeyA", 65, 4, commands=_MAC_COMMANDS["Meta+KeyA"].split()),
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
