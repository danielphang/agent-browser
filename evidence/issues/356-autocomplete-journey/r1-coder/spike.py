"""#356 spike: what `snapshot` lists for each airport field of autocomplete.html after `type "San F"`.
Run with run_check.py: <worktree>/evidence/issues/356-autocomplete-journey/r1-coder/spike.py:spike"""
import time


def spike(t):
    base = t.BASE + "/autocomplete.html"
    for field in ("From", "To", "Stopover"):
        o = t.abx("open", f"{base}?tag=spike-{field}")
        s = t.abx("snapshot")
        print(f"== {field}: open exit {o.code}\n{s.out}")
        ty = t.abx("type", t.ref(s.out, "combobox", field) or "e0", "San F")
        w = t.abx("wait", "--text", "San Francisco", "--timeout", "5")
        a = t.abx("snapshot")
        x = t.abx("text")
        print(f"type exit {ty.code} {ty.out.strip()!r} {ty.err.strip()[-200:]!r}\nwait exit {w.code} {w.line1!r} "
              f"{w.secs:.2f}s\n--- snapshot after\n{a.out}\n--- text after\n{x.out}")
        time.sleep(1.5)
        a2 = t.abx("snapshot")
        print(f"--- snapshot 1.5 s later\n{a2.out}")
