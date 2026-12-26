"""#356 r1 verifier: the issue's own Done-when commands on autocomplete.html, plus paths the checks do not run.
Run with run_check.py (copied from r1-coder):
    ABX_IT_CDP_PORT=935x ABX_IT_WEB_PORT=88xx ABX_IT_BASE=<dir> [VERIFY_ABX=<abx project dir>] \
        uv run --project abx python run_check.py <worktree> <this file>:verify
VERIFY_ABX points t_abx's abx() at another abx project (main's copy, for the main-vs-branch run)."""
import json
import os
import re
import time
from pathlib import Path

SFO, SHOWS = "San Francisco, CA (SFO)", "SFO / San Francisco, CA"


def verify(t):
    if os.environ.get("VERIFY_ABX"):
        t.ABX = Path(os.environ["VERIFY_ABX"])
    print(f"abx project: {t.ABX}")
    base = t.BASE + "/autocomplete.html"
    rows = []

    def run(*a):
        r = t.abx(*a)
        print(f"$ abx {' '.join(a)}\n[exit {r.code}] [{r.t1 - r.t0:.2f}s]\n{r.out}{('stderr: ' + r.err) if r.err else ''}")
        return r

    def page(out):
        return dict(re.findall(r'\b(From|To|Stopover|Picks): ([^"\n]*)', out))

    def load(tag):
        o = run("open", f"{base}?tag={tag}")
        return o, run("snapshot")

    # A. Done-when 1, the issue's exact commands: type, wait --text, snapshot, click the option ref; 3 loads each.
    for field, role in (("From", "option"), ("To", "StaticText")):
        for i in range(3):
            tag = f"v{field.lower()}{i}"
            print(f"\n===== A {tag}: click journey on {field}")
            o, s = load(tag)
            ty = run("type", t.ref(s.out, "combobox", field) or "e0", "San F")
            w = run("wait", "--text", "San Francisco")
            a = run("snapshot")
            c = run("click", t.ref(a.out, role, SFO) or "e0")
            x = run("text")
            rows.append({"part": "A", "tag": tag, "exits": [r.code for r in (o, s, ty, w, a, c, x)],
                         "result": page(x.out).get(field), "picks": page(x.out).get("Picks"),
                         "picks_before_click": page(a.out).get("Picks"), "keys": list("San F")})
    # B. Done-when 2, the issue's exact commands: type, wait --text (the list shows), press ArrowDown, press Enter.
    for i in range(3):
        tag = f"vkeys{i}"
        print(f"\n===== B {tag}: keyboard on From, no snapshot between keys")
        o, s = load(tag)
        ty = run("type", t.ref(s.out, "combobox", "From") or "e0", "San F")
        w = run("wait", "--text", "San Francisco")
        d = run("press", "ArrowDown")
        e = run("press", "Enter")
        x = run("text")
        rows.append({"part": "B", "tag": tag, "exits": [r.code for r in (o, s, ty, w, d, e, x)],
                     "result": page(x.out).get("From"), "picks": page(x.out).get("Picks"),
                     "keys": [*"San F", "ArrowDown", "Enter"]})
    # C. SKILL.md claim: `abx select` on any non-<select> combobox fails `cannot select (not a <select>)` before any click.
    tag = "vselect"
    print(f"\n===== C {tag}: abx select on the three comboboxes")
    o, s = load(tag)
    sel = {f: run("select", t.ref(s.out, "combobox", f) or "e0", SFO) for f in ("From", "To", "Stopover")}
    x = run("text")
    rows.append({"part": "C", "tag": tag, "exits": {f: r.code for f, r in sel.items()},
                 "errors": {f: r.err.strip().splitlines()[-1:] for f, r in sel.items()},
                 "picks": page(x.out).get("Picks"), "keys": []})
    # D. SKILL.md's first step on To (no role options): type --settle, snapshot at once, click the StaticText line.
    tag = "vtosettle"
    print(f"\n===== D {tag}: type --settle then snapshot on To")
    o, s = load(tag)
    ty = run("type", t.ref(s.out, "combobox", "To") or "e0", "San F", "--settle")
    a = run("snapshot")
    c = run("click", t.ref(a.out, "StaticText", SFO) or "e0")
    x = run("text")
    rows.append({"part": "D", "tag": tag, "exits": [r.code for r in (o, s, ty, a, c, x)],
                 "listed": [n for ro, n, _, _ in t.refs(a.out) if n.startswith("San F") and "(" in n],
                 "result": page(x.out).get("To"), "picks": page(x.out).get("Picks"), "keys": list("San F")})
    # E. SKILL.md's recipe followed on the datalist field: type --settle, snapshot, then `wait --text` as it says.
    tag = "vvia"
    print(f"\n===== E {tag}: the recipe on Stopover (datalist)")
    o, s = load(tag)
    box = t.ref(s.out, "combobox", "Stopover") or "e0"
    ty = run("type", box, "San F", "--settle")
    a = run("snapshot")
    w = run("wait", "--text", "San Francisco", "--timeout", "5")
    rows.append({"part": "E", "tag": tag, "exits": [r.code for r in (o, s, ty, a, w)],
                 "field_lines": [ln.strip() for ln in a.out.splitlines() if "combobox" in ln],
                 "wait": (w.out + w.err).strip().splitlines()[-1:], "keys": list("San F")})
    # F. The read-back SKILL.md gives, when the full name is typed into From (the ARIA combobox) instead of picked.
    tag = "vfromtyped"
    print(f"\n===== F {tag}: full name typed into From, no pick")
    o, s = load(tag)
    ty = run("type", t.ref(s.out, "combobox", "From") or "e0", SFO, "--settle")
    a = run("snapshot")
    x = run("text")
    rows.append({"part": "F", "tag": tag, "exits": [r.code for r in (o, s, ty, a, x)],
                 "field_line": [ln.strip() for ln in a.out.splitlines() if 'combobox "From"' in ln],
                 "options": [n for ro, n, _, _ in t.refs(a.out) if ro == "option"],
                 "result": page(x.out).get("From"), "picks": page(x.out).get("Picks"), "keys": list(SFO)})
    # Probe log for every load: trusted input, and the keydowns the page saw.
    time.sleep(1.5)
    for r in rows:
        line = t.page_line("autocomplete.html", r["tag"]) or {}
        px = line.get("x") or {}
        r["untrustedInput"] = line.get("untrustedInput")
        r["all_trusted"] = all(c["tr"] for c in px.get("clicks", [])) and all(e["tr"] for e in px.get("inputEv", []))
        r["clicks"] = len(px.get("clicks", []))
        r["seen"] = [k["key"] for k in px.get("keys", []) if k["ty"] == "d" and k["key"] != "Shift"]
        r["keys_match"] = r["seen"] == r["keys"]
    print("\n===== ROWS")
    for r in rows:
        print(json.dumps(r))
