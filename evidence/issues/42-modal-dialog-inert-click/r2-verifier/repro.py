#!/usr/bin/env python3
"""r2-verifier reproduction (r1 driver + cases 12-16) for #42: run the same abx command sequence against one abx checkout.
usage: python3 repro.py <abx-project-dir> <label> <cdp-port> <web-port> <scratch-dir>
Serves ./pages on 127.0.0.1:<web-port>, launches a throwaway Chrome via `abx open` (ABX_PORT=<cdp-port>, fresh profile),
prints every command with exit code and output, and kills that Chrome (matched by profile path) at the end."""
import os, re, subprocess, sys, time, urllib.request
from pathlib import Path

proj, label, cdp, web, scratch = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], Path(sys.argv[5])
assert cdp not in ("9222", "9333", "9334", "9335")
HERE = Path(__file__).resolve().parent
run = scratch / f"{label}-{time.strftime('%H%M%S')}"
(run / "profile").mkdir(parents=True); (run / "home").mkdir()
ENV = dict(os.environ, ABX_PORT=cdp, ABX_PROFILE=str(run / "profile"), ABX_HOME=str(run / "home"), ABX_PACE="0",
           ABX_AGENT="v42")
BASE = f"http://127.0.0.1:{web}"
REF = re.compile(r'^\s*- (\S+) "(.*)" \[(e\d+)\]')


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", proj, "abx", *a], env=ENV, capture_output=True, text=True, timeout=120)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout.rstrip()}" + (f"\n[stderr] {p.stderr.rstrip()}" if p.stderr.strip() else ""), flush=True)
    return p


def ref(out, role, name):
    for l in out.splitlines():
        m = REF.match(l)
        if m and m[1] == role and m[2] == name:
            return m[3]
    return "e0"


def url():
    h = subprocess.run(["uv", "run", "--project", proj, "abx", "snapshot"], env=ENV, capture_output=True, text=True).stdout.splitlines()
    u = h[1].split(" · ")[0] if len(h) > 1 else "?"
    print(f"  -> url now: {u}", flush=True)
    return u


def text():
    t = subprocess.run(["uv", "run", "--project", proj, "abx", "text"], env=ENV, capture_output=True, text=True).stdout
    print(f"  -> page text: {' | '.join(t.split(chr(10)))[:300]}", flush=True)
    return t


def case(name):
    print(f"\n=== {label}: {name}", flush=True)


srv = subprocess.Popen([sys.executable, str(HERE.parents[3] / "stealth-check" / "server.py"), str(HERE / "pages"),
                        str(run / "probe.jsonl"), web])
try:
    for _ in range(50):
        try:
            urllib.request.urlopen(BASE + "/showmodal.html", timeout=0.5); break
        except OSError:
            time.sleep(0.1)

    case("1 showmodal.html: link behind a showModal() dialog (issue repro)")
    abx("open", BASE + "/showmodal.html"); s = abx("snapshot").stdout
    abx("click", ref(s, "button", "Open dialog")); s2 = abx("snapshot").stdout
    abx("click", ref(s, "link", "Behind link")); url()
    case("2 showmodal.html: button inside the dialog")
    abx("click", ref(s2, "button", "Inside button")); url()
    case("3 showmodal.html: link in the inert section after closing")
    abx("snapshot"); abx("click", ref(s2, "button", "Close")); abx("click", ref(s, "link", "Side link")); url()

    case("4 sibling.html: button in the TOPMOST of two sibling modals")
    abx("open", BASE + "/sibling.html"); s = abx("snapshot").stdout
    abx("click", ref(s, "button", "Open A")); sa = abx("snapshot").stdout
    abx("click", ref(sa, "button", "Open B")); sb = abx("snapshot").stdout
    abx("click", ref(sb, "button", "B button")); url()
    case("5 sibling.html: button in the LOWER modal (inert under B), ref from the earlier snapshot")
    abx("snapshot"); abx("click", ref(sa, "button", "A button")); url()

    case("6 nested.html: button in the inner (topmost) modal nested inside the outer one")
    abx("open", BASE + "/nested.html"); s = abx("snapshot").stdout
    abx("click", ref(s, "button", "Open A")); sa = abx("snapshot").stdout
    abx("click", ref(sa, "button", "Open B")); sb = abx("snapshot").stdout
    abx("click", ref(sb, "button", "B button")); url()
    case("7 nested.html: outer-modal button while the inner is open")
    abx("snapshot"); abx("click", ref(sa, "button", "A button")); url()

    case("8 shadow.html: link behind a showModal() dialog that lives in a shadow root")
    abx("open", BASE + "/shadow.html"); s = abx("snapshot").stdout
    abx("click", ref(s, "button", "Open dialog")); abx("snapshot")
    abx("click", ref(s, "link", "Behind link")); url()

    case("9 typing.html: type into a field behind a modal whose own field has focus")
    abx("open", BASE + "/typing.html"); s = abx("snapshot").stdout
    abx("click", ref(s, "button", "Open dialog")); abx("snapshot")
    abx("type", ref(s, "textbox", "Behind field"), "hello"); text()
    case("10 typing.html: StaticText ref behind the modal")
    abx("snapshot"); abx("click", ref(s, "StaticText", "Behind words here")); url()
    case("11 typing.html: non-modal dialog (show()) open; link behind it must still click")
    abx("open", BASE + "/typing.html"); s = abx("snapshot").stdout
    abx("click", ref(s, "button", "Open nonmodal")); abx("snapshot")
    abx("click", ref(s, "link", "Behind link")); url()

    case("12 stackedmodal.html: button in the topmost of two stacked modals (top modal in a corner)")
    abx("open", BASE + "/stackedmodal.html"); s = abx("snapshot").stdout
    abx("click", ref(s, "button", "Open settings")); sa = abx("snapshot").stdout
    abx("click", ref(sa, "button", "Open confirm")); sb = abx("snapshot").stdout
    abx("click", ref(sb, "button", "Confirm button")); url()
    case("13 stackedmodal.html: lower-modal button (not covered by the top modal's box), ref from earlier snapshot")
    abx("snapshot"); abx("click", ref(sa, "button", "Settings button")); url()

    case("14 closeb.html: lower modal usable again after the top modal is closed")
    abx("open", BASE + "/closeb.html"); s = abx("snapshot").stdout
    abx("click", ref(s, "button", "Open A")); sa = abx("snapshot").stdout
    abx("click", ref(sa, "button", "Open B")); sb = abx("snapshot").stdout
    abx("click", ref(sb, "button", "Close B")); abx("snapshot")
    abx("click", ref(sa, "button", "A button")); url()

    case("15 shadowcentre.html: link behind a modal whose centre is a shadow host")
    abx("open", BASE + "/shadowcentre.html"); s = abx("snapshot").stdout
    abx("click", ref(s, "button", "Open dialog")); s2 = abx("snapshot").stdout
    abx("click", ref(s, "link", "Behind link")); url()
    case("16 shadowcentre.html: button inside that modal")
    abx("click", ref(s2, "button", "Inside button")); url()
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True)
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True)
