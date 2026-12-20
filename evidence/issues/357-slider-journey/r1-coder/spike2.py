"""#357 spike 2: on slider.html, whose sliders sit below the first screen, End, PageDown, ArrowLeft and Home on each
focused slider: the value after each key, and whether any key scrolled the page (the probe's scrollY and its count of
scrolls with no wheel). Run with run_check.py: <worktree>/evidence/issues/357-slider-journey/r1-coder/spike2.py:spike"""
import json
import time


def spike(t):
    o = t.abx("open", f"{t.BASE}/slider.html?tag=spike2")
    s = t.abx("snapshot")
    print(f"== open exit {o.code}")
    for name in ("Max price", "Minimum distance", "Maximum distance"):
        c = t.abx("click", t.ref(s.out, "slider", name) or "e0")
        a = t.abx("snapshot", "--find", name)
        print(f"== click {name}: exit {c.code}\n{a.out}")
        for k in ("End", "PageDown", "ArrowLeft", "Home"):
            p = t.abx("press", k)
            a = t.abx("snapshot", "--find", name)
            print(f"-- press {k}: exit {p.code}\n{a.out}")
    time.sleep(1.5)
    x = t.abx("text")
    print(f"== text\n{x.out}")
    line = t.page_line("slider.html", "spike2") or {}
    xx = line.get("x", {})
    print("== probe: untrustedInput", line.get("untrustedInput"), "scrollY", line.get("scrollY"), "wheels",
          xx.get("wheels"), "scrolls", xx.get("scrolls"), "scrollNoWheel", xx.get("scrollNoWheel"), "noWheelLog",
          json.dumps(xx.get("noWheelLog")))
