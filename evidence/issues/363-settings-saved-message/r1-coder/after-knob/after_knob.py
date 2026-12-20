"""Finding evidence for #363 (pre-existing bug #124), not a check: a click on a <div role=switch> whose knob is drawn
by ::after (after-knob/settings-after.html, served from stealth-check/www/ for this run only). The click point is
random inside the div, so only clicks whose point lands on the knob hit the pseudo-element."""


def after_knob(t):
    for i in range(6):
        o = t.abx("open", f"{t.BASE}/settings-after.html?tag=after{i}")
        s = t.abx("snapshot")
        c = t.abx("click", t.ref(s.out, "switch", "Security alerts") or "e0")
        a = t.abx("snapshot")
        line = next((ln.strip() for ln in a.out.splitlines() if 'switch "Security alerts"' in ln), None)
        print(f"load {i}: open={o.code} click exit={c.code} out={c.line1!r} after={line!r}")
