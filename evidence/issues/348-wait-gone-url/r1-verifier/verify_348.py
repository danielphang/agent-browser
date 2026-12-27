"""#348 verifier r1: the issue's Done-when on stealth-check/www/spinner.html, plus paths check_spinner does not cover
(frames, a PDF tab, a full navigation), run with one abx (`--project`) on its own throwaway Chrome and probe server.

usage: verify_348.py <abx project dir> <www dir> <server.py> <out dir> <cdp port> <web port>
Writes transcript.jsonl (every abx command: argv, wall start/end, exit, stdout, stderr) and results.json to <out dir>.
Never touches 9222 or a real profile: ABX_PROFILE/ABX_HOME live under <out dir>/run (deleted Chrome profile at the end).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

project, www, server, out, cdp, web = sys.argv[1:7]
assert int(cdp) not in (9222, 9333, 9334)
out = Path(out)
run = Path(os.environ["TMPDIR"]) / f"abx-348v-{cdp}"
shutil.rmtree(run, ignore_errors=True)
(run / "profile").mkdir(parents=True)
(run / "home").mkdir()
probe, hdr = run / "probe.jsonl", run / "headers.jsonl"
probe.touch()
BASE = f"http://127.0.0.1:{web}"
ENV = dict(os.environ, ABX_PORT=cdp, ABX_PROFILE=str(run / "profile"), ABX_HOME=str(run / "home"), ABX_PACE="0",
           ABX_AGENT="v")
trans = (out / "transcript.jsonl").open("w")
srv = subprocess.Popen([sys.executable, server, www, str(probe), web, str(hdr)])
time.sleep(0.5)


class R:
    pass


def abx(*a, timeout=120):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", project, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=timeout)
    r = R()
    r.t0, r.t1, r.code, r.out, r.err = t0, time.time(), p.returncode, p.stdout, p.stderr
    r.line1 = (p.stdout.splitlines() or [""])[0]
    trans.write(json.dumps({"argv": list(a), "t0": t0, "t1": r.t1, "exit": p.returncode, "stdout": p.stdout,
                            "stderr": p.stderr[-600:]}) + "\n")
    trans.flush()
    return r


def ref(snap, role, name):
    m = re.search(rf"- {role} \"{re.escape(name)}\"(?: \([a-z, ]+\))? \[(e\d+)\]", snap)
    return m[1] if m else "e0"


def logged(text, what):
    m = re.search(rf"{what} at (\d+)", text)
    return int(m[1]) if m else None


def counts(tag):
    """[inputs, mousemoves, wheels, keys] of the latest probe post from spinner.html?tag=<tag>."""
    best = None
    for ln in probe.read_text().splitlines():
        try:
            l = json.loads(ln)
        except ValueError:
            continue
        if l.get("page", "").endswith("/spinner.html") and l.get("tag") == tag and (not best or l["wall"] >= best["wall"]):
            best = l
    return best and [best["inputs"], best["x"].get("mmRaw"), best["x"].get("wheels"), len(best["x"].get("keys", []))]


res = {"project": project, "loads": [], "extra": {}}
try:
    # ---- Done-when: 3 fresh loads ------------------------------------------------------------------------------------
    for i in range(3):
        tag = f"v{i}"
        o = abx("open", f"{BASE}/spinner.html?tag={tag}")
        s = abx("snapshot")
        c = abx("click", ref(s.out, "button", "Search"))
        b_g = counts(tag)
        g = abx("wait", "--gone", "Searching…")
        t = abx("text")
        time.sleep(1.5)
        a_g = counts(tag)
        s2 = abx("snapshot")
        k = abx("click", ref(s2.out, "link", "Sort by price"))
        b_u = counts(tag)
        u = abx("wait", "--url", "sort=price")
        t2 = abx("text")
        time.sleep(1.5)
        a_u = counts(tag)
        removed, clicked, pushed = logged(t.out, "overlay removed"), logged(t2.out, "sort clicked"), \
            logged(t2.out, "url changed")
        res["loads"].append({
            "tag": tag, "exits": {"open": o.code, "snapshot": s.code, "click": c.code, "wait_gone": g.code,
                                  "text": t.code, "snapshot2": s2.code, "click_sort": k.code, "wait_url": u.code,
                                  "text2": t2.code},
            "wait_gone": {"stdout": g.out, "start_ms_after_removal": removed and round(g.t0 * 1000 - removed),
                          "end_ms_after_removal": removed and round(g.t1 * 1000 - removed)},
            "wait_url": {"stdout": u.out, "start_ms_after_push": pushed and round(u.t0 * 1000 - pushed),
                         "end_ms_after_push": pushed and round(u.t1 * 1000 - pushed),
                         "end_ms_after_click": clicked and round(u.t1 * 1000 - clicked),
                         "push_ms_after_click": pushed and clicked and pushed - clicked},
            "probe_counts": {"before_gone": b_g, "after_gone": a_g, "before_url": b_u, "after_url": a_u}})
    # ---- timeouts and usage ------------------------------------------------------------------------------------------
    stay = abx("wait", "--gone", "Flights from SFO", "--timeout", "2")
    never = abx("wait", "--url", "sort=nothing", "--timeout", "2")
    none, two = abx("wait"), abx("wait", "--gone", "Searching…", "--url", "sort=price")
    notext = abx("wait", "--text", "zzz absent", "--timeout", "2")
    res["extra"]["timeouts_usage"] = {k: [r.code, r.line1, r.err.strip()[-160:]] for k, r in
                                      (("gone_stays", stay), ("url_never", never), ("none", none), ("two", two),
                                       ("text_absent", notext))}
    # ---- --text regression on spinner.html: the same reproduction main can run ----------------------------------------
    rt = []
    for i in range(3):
        tag = f"vt{i}"
        abx("open", f"{BASE}/spinner.html?tag={tag}")
        s = abx("snapshot")
        abx("click", ref(s.out, "button", "Search"))
        w = abx("wait", "--text", "SFO to JFK, 11:40 AM")
        t = abx("text")
        removed = logged(t.out, "overlay removed")
        rt.append([w.code, w.line1, removed and round(w.t0 * 1000 - removed), removed and round(w.t1 * 1000 - removed)])
    res["extra"]["wait_text_spinner"] = rt
    # ---- frames: the page and listed frames ----------------------------------------------------------------------------
    abx("open", f"{BASE}/frames.html?tag=vfr")
    time.sleep(1)
    fr = {}
    for name, argv in (("text_cross", ("wait", "--text", "cross frame button", "--timeout", "5")),
                       ("gone_cross_stays", ("wait", "--gone", "cross frame button", "--timeout", "3")),
                       ("gone_same_stays", ("wait", "--gone", "same frame button", "--timeout", "3")),
                       ("gone_absent", ("wait", "--gone", "zzz absent", "--timeout", "5")),
                       ("url_frames", ("wait", "--url", "frames.html", "--timeout", "5"))):
        r = abx(*argv)
        fr[name] = [r.code, r.line1, round(r.t1 - r.t0, 2)]
    res["extra"]["frames_html"] = fr
    abx("open", f"{BASE}/roleframes.html?tag=vrf")
    time.sleep(1)
    r = abx("wait", "--gone", "zzz absent", "--timeout", "5")
    res["extra"]["roleframes_gone_absent"] = [r.code, r.line1, round(r.t1 - r.t0, 2)]
    abx("open", f"{BASE}/doc.pdf")
    time.sleep(3)
    r = abx("wait", "--gone", "zzz absent", "--timeout", "6")
    r2 = abx("wait", "--url", "doc.pdf", "--timeout", "3")
    res["extra"]["pdf"] = {"gone_absent": [r.code, r.line1, round(r.t1 - r.t0, 2)],
                           "url_doc": [r2.code, r2.line1, round(r2.t1 - r2.t0, 2)]}
    # ---- a full navigation (not pushState): page2.html's same-tab link -------------------------------------------------
    abx("open", f"{BASE}/page2.html?tag=vnav")
    s = abx("snapshot")
    c = abx("click", ref(s.out, "link", "Probe home"))
    u = abx("wait", "--url", "tag=p2link", "--timeout", "5")
    g = abx("wait", "--gone", "same-tab link, for the B8 header check", "--timeout", "5")
    res["extra"]["full_navigation"] = {"click": [c.code, c.line1], "url": [u.code, u.out.strip()],
                                       "gone": [g.code, g.out.strip()]}
finally:
    trans.close()
    (out / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    shutil.copy(probe, out / "probe.jsonl")
    srv.kill()
    subprocess.run(["pkill", "-f", f"user-data-dir={run / 'profile'}"])
print(json.dumps(res, indent=1, ensure_ascii=False))
