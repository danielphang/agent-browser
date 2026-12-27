"""Evidence for #363's fixture (not a check): what `snapshot` prints for the three switches, and when the page's
"Saved" message shows and goes, read with `abx text` every 0.5 s after the click on Save returns."""
import time


def timing(t):
    o = t.abx("open", f"{t.BASE}/settings.html?tag=timing")
    s = t.abx("snapshot")
    print(f"open exit={o.code}\n--- snapshot before\n{s.out}")
    for name in ("Email me weekly", "Product news", "Security alerts"):
        c = t.abx("click", t.ref(s.out, "switch", name) or "e0")
        print(f"click {name!r}: exit={c.code} {c.secs:.2f}s")
    a = t.abx("snapshot")
    print(f"--- snapshot after the three clicks\n{a.out}")
    v = t.abx("click", t.ref(a.out, "button", "Save") or "e0")
    print(f"click Save: exit={v.code} {v.secs:.2f}s out={v.out.strip()!r}")
    for _ in range(10):
        x = t.abx("text")
        saved = "Saved" in x.out
        stored = next((ln for ln in x.out.splitlines() if ln.startswith("Stored settings")), None)
        print(f"text at +{x.t1 - v.t1:.2f}s after click returned: Saved={saved} {stored!r}")
        time.sleep(0.5)
