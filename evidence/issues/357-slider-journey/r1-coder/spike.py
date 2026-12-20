"""#357 spike: what `snapshot` prints for slider.html's three sliders, and what `click` and `press` do to each.
Run with run_check.py: <worktree>/evidence/issues/357-slider-journey/r1-coder/spike.py:spike"""
import json
import time


def spike(t):
    o = t.abx("open", f"{t.BASE}/slider.html?tag=spike")
    s = t.abx("snapshot")
    print(f"== open exit {o.code}\n{s.out}")
    for name, keys in (("Max price", ["Home", "PageUp", "PageUp", "ArrowRight", "End"]),
                       ("Minimum distance", ["Home", "PageUp", "ArrowRight", "End"]),
                       ("Maximum distance", ["Home", "PageUp", "PageDown", "End"])):
        c = t.abx("click", t.ref(s.out, "slider", name) or "e0")
        a = t.abx("snapshot", "--find", name)
        print(f"== click {name}: exit {c.code} {c.out.strip()!r}\n{a.out}")
        for k in keys:
            p = t.abx("press", k)
            a = t.abx("snapshot", "--find", name)
            print(f"-- press {k}: exit {p.code} {p.out.strip()!r} {p.secs:.2f}s\n{a.out}")
    time.sleep(1.5)
    x = t.abx("text")
    print(f"== text\n{x.out}")
    line = t.page_line("slider.html", "spike") or {}
    print("== probe: untrustedInput", line.get("untrustedInput"), "scrollY", line.get("scrollY"),
          "scrolls", line.get("x", {}).get("scrolls"), "scrollNoWheel", line.get("x", {}).get("scrollNoWheel"))
    print("keys", json.dumps([[k["ty"], k["key"], k["t"], k["rep"], k["el"]] for k in line.get("x", {}).get("keys", [])]))
    print("changes", json.dumps(line.get("x", {}).get("changes", [])))
    print("inner", line.get("inner"))
