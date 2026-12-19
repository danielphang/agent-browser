"""#146 r1 verifier reproduction, run unchanged against main's and the branch's abx: real `abx` on local pages
(stealth-check/www plus www-extra/chain.html), throwaway Chrome on :9335 with a temp profile, ABX_PACE=0.
usage: python repro_v.py <abx-project-dir> <www-dir> <out-dir> [s1-reps]"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ABX, WWW, OUT = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
REPS = int(sys.argv[4]) if len(sys.argv) > 4 else 3
OUT.mkdir(parents=True, exist_ok=True)
PORT, WEB = 9335, 8773
BASE = f"http://127.0.0.1:{WEB}"
RUN = Path(tempfile.mkdtemp(prefix="v146-"))
T = (OUT / "transcript.txt").open("w")
res = {}


def env(agent):
    return dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"),
                ABX_PACE="0", ABX_AGENT=agent)


def abx(agent, *a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ABX), "abx", *a], env=env(agent), capture_output=True, text=True,
                       timeout=180)
    r = {"code": p.returncode, "out": p.stdout, "err": p.stderr, "secs": round(time.time() - t0, 2)}
    T.write(f"$ ABX_AGENT={agent} abx {' '.join(a)}\n[exit {r['code']}] [{r['secs']:.2f}s]\n--- stdout\n{p.stdout}"
            f"--- stderr\n{p.stderr}\n")
    T.flush()
    return r


def pages():
    ls = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=5).read())
    ps = [(t["id"], t["url"]) for t in ls if t["type"] == "page"]
    T.write(f"# /json/list pages ({len(ps)}): {ps}\n")
    T.flush()
    return ps


def close_target(url_suffix):
    """The harness plays the user closing a tab (Target.closeTarget via /json/close: no beforeunload, like 'Leave')."""
    tid = next(i for i, u in pages() if u.endswith(url_suffix))
    urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/close/{tid}", timeout=5).read()
    T.write(f"# harness closed {tid} ({url_suffix})\n")


def wait_gone(url_suffix, timeout=12):
    end = time.time() + timeout
    while time.time() < end:
        if not any(u.endswith(url_suffix) for _, u in pages()):
            return True
        time.sleep(0.5)
    return False


def ref(out, role, name):
    for ln in out.splitlines():
        m = re.match(r'^\s*- (\S+) "(.*?)".*\[(\w+)\]', ln)
        if m and m.group(1) == role and m.group(2) == name:
            return m.group(3)
    return "e0"


def lines(r, n=4):
    return r["out"].splitlines()[:n]


def note(k, v):
    res[k] = v
    T.write(f"# RESULT {k}: {json.dumps(v)}\n")
    T.flush()
    print(k, json.dumps(v), flush=True)


srv = subprocess.Popen([sys.executable, str(ABX.parent / "stealth-check" / "server.py"), str(WWW),
                        str(RUN / "probe.jsonl"), str(WEB)])
try:
    time.sleep(1)
    SC, POP, CH = f"{BASE}/selfclose.html", f"{BASE}/selfclose-popup.html", f"{BASE}/chain.html"

    # S1: the picker closes itself in its click handler (the issue's reproduction), REPS times
    for i in range(REPS):
        a = f"s1-{i}"
        abx(a, "open", SC)
        s = abx(a, "snapshot")
        abx(a, "type", ref(s["out"], "textbox", "Notes"), "aisle please")
        s = abx(a, "snapshot")
        abx(a, "click", ref(s["out"], "button", "Choose seat"))
        s = abx(a, "snapshot")
        before = pages()
        c = abx(a, "click", ref(s["out"], "button", "Seat 12A"))
        n = abx(a, "snapshot")
        after = pages()
        b = abx(a, "back")
        note(f"S1.{i}", {"click_exit": c["code"], "click_s": c["secs"], "click_out": c["out"].splitlines(),
                         "snap_exit": n["code"], "snap_head": lines(n, 2), "picked": "picked: 12A" in n["out"],
                         "notes": '"aisle please"' in n["out"], "pages": [len(before), len(after)],
                         "back_after": [b["code"]] + lines(b, 3)})

    # S2: the picker closes itself 6 s after the click; the next command, then an act in the opener
    a = "s2"
    abx(a, "open", SC)
    s = abx(a, "snapshot")
    abx(a, "click", ref(s["out"], "button", "Choose seat"))
    s = abx(a, "snapshot")
    c = abx(a, "click", ref(s["out"], "button", "Seat 14C"))
    gone = wait_gone("/selfclose-popup.html")
    before = pages()
    n = abx(a, "snapshot")
    after = pages()
    again = abx(a, "click", ref(n["out"], "button", "Choose seat"))
    note("S2", {"click_exit": c["code"], "click_s": c["secs"], "closed_in_click": "closed tab:" in c["out"],
                "popup_gone": gone, "snap_exit": n["code"], "snap_s": n["secs"], "snap_head": lines(n, 3),
                "picked": "picked: 14C" in n["out"], "pages": [len(before), len(after)],
                "click_in_opener": [again["code"]] + again["out"].splitlines()})

    # S3: a ref from the closed tab's snapshot, used after it closed late, must not act on the opener
    a = "s3"
    abx(a, "open", CH)
    s = abx(a, "snapshot")
    abx(a, "click", ref(s["out"], "button", "Open next"))
    sb = abx(a, "snapshot")
    abx(a, "click", ref(sb["out"], "button", "Close me later"))
    gone = wait_gone("chain.html?d=1")
    before = pages()
    r = abx(a, "click", ref(sb["out"], "button", "Open next"))
    after = pages()
    t = abx(a, "text")
    note("S3", {"popup_gone": gone, "stale_click": [r["code"]] + r["out"].splitlines(),
                "pages": [len(before), len(after)], "opener_clicks": re.findall(r"clicks: \d+", t["out"]),
                "text_head": lines(t, 3)})

    # S4: a chain A -> B -> C closes back one tab at a time (C closes itself, then B)
    a = "s4"
    abx(a, "open", CH)
    s = abx(a, "snapshot")
    abx(a, "click", ref(s["out"], "button", "Open next"))
    s = abx(a, "snapshot")
    abx(a, "click", ref(s["out"], "button", "Open next"))
    s = abx(a, "snapshot")
    p0 = pages()
    c1 = abx(a, "click", ref(s["out"], "button", "Close me"))
    s = abx(a, "snapshot")
    c2 = abx(a, "click", ref(s["out"], "button", "Close me"))
    s2 = abx(a, "snapshot")
    p1 = pages()
    note("S4", {"close_C": [c1["code"], c1["secs"]] + c1["out"].splitlines(), "snap_after_C": lines(s, 2),
                "close_B": [c2["code"], c2["secs"]] + c2["out"].splitlines(), "snap_after_B": lines(s2, 2),
                "pages": [len(p0), len(p1)]})

    # S5: the opener is gone too (the user closed it), then the tab closes itself during an act
    a = "s5"
    abx(a, "open", CH + "?d=10")
    s = abx(a, "snapshot")
    abx(a, "click", ref(s["out"], "button", "Open next"))
    s = abx(a, "snapshot")
    close_target("chain.html?d=10")
    c = abx(a, "click", ref(s["out"], "button", "Close me"))
    p0 = pages()
    n = abx(a, "snapshot")
    p1 = pages()
    note("S5", {"click": [c["code"], c["secs"]] + c["out"].splitlines(), "next_snap": [n["code"]] + lines(n, 3),
                "pages": [len(p0), len(p1)]})

    # S6: the user closes the adopted tab between commands (as after choosing "Leave")
    a = "s6"
    abx(a, "open", CH + "?d=20")
    s = abx(a, "snapshot")
    abx(a, "type", ref(s["out"], "textbox", "Note"), "kept")
    s = abx(a, "snapshot")
    abx(a, "click", ref(s["out"], "button", "Open next"))
    close_target("chain.html?d=21")
    p0 = pages()
    n = abx(a, "snapshot")
    p1 = pages()
    note("S6", {"snap": [n["code"]] + lines(n, 3), "note_kept": '"kept"' in n["out"], "pages": [len(p0), len(p1)]})

    # S7: typing into a tab whose input handler closes it after 2 characters
    a = "s7"
    abx(a, "open", CH + "?d=30")
    s = abx(a, "snapshot")
    abx(a, "click", ref(s["out"], "button", "Open next"))
    s = abx(a, "snapshot")
    ty = abx(a, "type", ref(s["out"], "textbox", "Code"), "hello")
    t = abx(a, "text")
    note("S7", {"type": [ty["code"], ty["secs"]] + ty["out"].splitlines(),
                "opener_got": re.findall(r"got: \w+", t["out"]), "text_head": lines(t, 2)})

    # S8: a non-act command (wait) during which the tab closes itself, then the next command
    a = "s8"
    abx(a, "open", CH + "?d=40")
    s = abx(a, "snapshot")
    abx(a, "click", ref(s["out"], "button", "Open next"))
    s = abx(a, "snapshot")
    abx(a, "click", ref(s["out"], "button", "Close me later"))
    w = abx(a, "wait", "--text", "never appears", "--timeout", "12")
    p0 = pages()
    n = abx(a, "snapshot")
    p1 = pages()
    note("S8", {"wait": [w["code"], w["secs"]] + w["out"].splitlines()[:3], "next_snap": [n["code"]] + lines(n, 3),
                "pages": [len(p0), len(p1)]})

    # S9: back regressions: history back in one tab (R106-1 path), and back closing an adopted tab (#106)
    a = "s9"
    abx(a, "open", CH + "?d=50")
    abx(a, "open", CH + "?d=51")
    b1 = abx(a, "back")
    s = abx(a, "snapshot")
    abx(a, "click", ref(s["out"], "button", "Open next"))
    b2 = abx(a, "back")
    note("S9", {"history_back": [b1["code"]] + b1["out"].splitlines(),
                "back_closes_adopted": [b2["code"]] + b2["out"].splitlines()})
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", str(RUN / "profile")])
    (OUT / "results.json").write_text(json.dumps(res, indent=1))
