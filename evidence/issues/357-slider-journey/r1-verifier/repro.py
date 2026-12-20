"""#357 verifier reproduction: drive slider.html with the abx CLI and check the issue's Done-when from raw observations.

    ABX_IT_CDP_PORT=9351 ABX_IT_WEB_PORT=8881 ABX_IT_BASE=<dir> uv run --project abx python repro.py <worktree> <abx-project>

<abx-project> is the abx folder whose CLI runs the commands (the branch's `abx`, or main's exported to a scratch
folder), so the same reproduction runs on main and on the branch. The page, probe server and Chrome launch come from
the worktree's stealth-check (t_abx.py's helpers), so both runs drive the branch's fixture.

Loads v0-v2 are the Done-when (price 200, min 100, max 400, each from Home). Load v3 sets goals off the 100 grid
(price 230, min 130, max 370 from End), so it presses ArrowRight, End, PageDown and ArrowLeft, which the gated
checks never press. Per key it records the command's exit code, the snapshot value, whether the line reads
(focused), and the page's scrollY from the probe posts made during the key. Exit 1 if any expectation fails."""
import importlib.util
import json
import re
import subprocess
import sys
import time
from pathlib import Path

root, abx_project = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.argv = ["t_abx.py"]
spec = importlib.util.spec_from_file_location("t_abx", root / "stealth-check" / "t_abx.py")
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)
t.ABX = abx_project
assert not t.port_open(t.CDP_PORT) and not t.port_open(t.WEB_PORT), "port in use"

LOADS = {
    "v0": [("Max price", "price", 200, "Home"), ("Minimum distance", "min", 100, "Home"),
           ("Maximum distance", "max", 400, "Home")],
    "v3": [("Max price", "price", 230, "Home"), ("Minimum distance", "min", 130, "Home"),
           ("Maximum distance", "max", 370, "End")],
}
LOADS["v1"] = LOADS["v2"] = LOADS["v0"]


def line_of(out, name):
    m = re.search(rf'^\s*- slider "{re.escape(name)}" = "(\d+)"(?: \(([a-z, ]+)\))? \[e\d+\]', out, re.M)
    return (int(m[1]), "focused" in (m[2] or "")) if m else (None, False)


def next_key(now, goal):
    if now < goal:
        return "PageUp" if goal - now >= 100 else "ArrowRight"
    return "PageDown" if now - goal >= 100 else "ArrowLeft"


def probe_scroll(tag, r):
    """scrollY of every probe post for this load made while the command ran (and 300 ms after)."""
    return [l["scrollY"] for l in t.lines() if l.get("tag") == tag and l.get("page", "").endswith("slider.html")
            and r.t0 * 1000 <= l.get("wall", 0) <= r.t1 * 1000 + 300]


def run_load(tag, plan):
    rec = {"tag": tag, "sliders": [], "failed": []}
    cmds = [t.abx("open", f"{t.BASE}/slider.html?tag={tag}"), t.abx("snapshot")]
    rec["initial"] = {name: line_of(cmds[1].out, name)[0] for name, _, _, _ in plan}
    for name, short, goal, first in plan:
        r = t.ref(cmds[-1].out, "slider", name)
        cmds += [t.abx("click", r or "e0"), t.abx("snapshot")]
        clicked, focused = line_of(cmds[-1].out, name)
        s = {"name": name, "goal": goal, "ref": r, "click_exit": cmds[-2].code, "after_click": clicked,
             "focused_after_click": focused, "keys": []}
        key = first
        for _ in range(15):
            p = t.abx("press", key)
            snap = t.abx("snapshot")
            cmds += [p, snap]
            now, foc = line_of(snap.out, name)
            s["keys"].append({"key": key, "exit": p.code, "out": p.out.strip().splitlines()[:1], "value": now,
                              "focused": foc, "scrollY": probe_scroll(tag, p)})
            if now is None or now == goal:
                break
            key = next_key(now, goal)
        s["final"] = now
        rec["sliders"].append(s)
    time.sleep(1.0)  # past the page's 300 ms #state debounce
    txt = t.abx("text")
    cmds.append(txt)
    rec["failed"] = [[c.argv[0], c.code] for c in cmds if c.code]
    st = re.search(r"State: price=(\d+) min=(\d+) max=(\d+)", txt.out)
    rec["state"] = st and dict(zip(("price", "min", "max"), map(int, st.groups())))
    rec["page_log"] = re.findall(r"^(?:\s*\d+\.\s*)?((?:price|min|max) \d+ -> \d+ by .*)$", txt.out, re.M)
    return rec


def judge(rec, plan):
    time.sleep(1.5)  # the probe's last post
    line = t.page_line("slider.html", rec["tag"]) or {}
    x = line.get("x") or {}
    ks = x.get("keys", [])
    pressed = [(k["key"], sh) for s, (_, sh, _, _) in zip(rec["sliders"], plan) for k in s["keys"]]
    downs = [(k["key"], k["el"]) for k in ks if k["ty"] == "d"]
    pairs = list(zip(ks[::2], ks[1::2]))
    holds = [round(u["t"] - d["t"], 1) for d, u in pairs if d["ty"] == "d" and u["ty"] == "u" and d["key"] == u["key"]]
    want_log = [f"{sh} " for _, sh in pressed]
    rec["probe"] = {"untrustedInput": line.get("untrustedInput"), "keydowns": downs, "holds_ms": holds,
                    "repeat": any(k["rep"] for k in ks), "scrollNoWheel": x.get("scrollNoWheel"),
                    "wheels": x.get("wheels"), "scrollY_last": line.get("scrollY"),
                    "changes_untrusted": [c for c in x.get("changes", []) if not c["trusted"]],
                    "clicks_untrusted": [c for c in x.get("clicks", []) if not c["tr"]]}
    # each `click` wheels the page to its thumb, so scrollY may differ between sliders; the keys must not change it
    per_slider = [[v for k in s["keys"] for v in k["scrollY"]] for s in rec["sliders"]]
    exp = {
        "every command exits 0": not rec["failed"],
        "each slider's last snapshot reads its goal": all(s["final"] == s["goal"] for s in rec["sliders"]),
        "#state reads the goals": rec["state"] == {sh: g for _, sh, g, _ in plan},
        "click leaves the thumb focused in the next snapshot": all(s["focused_after_click"] for s in rec["sliders"]),
        "every key's snapshot still reads (focused)": all(k["focused"] for s in rec["sliders"] for k in s["keys"]),
        "probe: untrustedInput false, no untrusted change or click": line.get("untrustedInput") is False
        and not rec["probe"]["changes_untrusted"] and not rec["probe"]["clicks_untrusted"],
        "probe keydowns == keys pressed, in order, on the slider being set": downs == pressed,
        "one keyup per keydown, 30-250 ms later, no repeat": len(holds) == len(pressed) == len(ks) // 2
        and all(30 <= h <= 250 for h in holds) and not rec["probe"]["repeat"],
        "page log: one change per key, each by a trusted keydown of that key": len(rec["page_log"]) == len(pressed)
        and all(l.startswith(w) and l.endswith(f"by keydown {k}") for l, w, (k, _) in
                zip(rec["page_log"], want_log, pressed)),
        "no scroll without a wheel": x.get("scrollNoWheel") == 0,
        "page scrollY unchanged by each slider's keys (probe posts during each key)":
        all(len(set(v)) == 1 and v[0] > 0 for v in per_slider),
    }
    rec["expect"] = exp
    return all(exp.values())


srv = subprocess.Popen([sys.executable, str(t.SC / "server.py"), str(t.SC / "www"), str(t.LOG), str(t.WEB_PORT),
                        str(t.HDRLOG)])
ok = True
try:
    for _ in range(50):
        try:
            t.DIRECT.open(t.BASE + "/index.html", timeout=0.5)
            break
        except OSError:
            time.sleep(0.1)
    print(f"abx project: {abx_project}")
    for tag in ("v0", "v1", "v2", "v3"):
        rec = run_load(tag, LOADS[tag])
        good = judge(rec, LOADS[tag])
        ok &= good
        print(f"== load {tag}: {'PASS' if good else 'FAIL'}")
        for k, val in rec["expect"].items():
            print(f"   {'ok  ' if val else 'FAIL'} {k}")
        print(json.dumps(rec, indent=None, default=str))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
    srv.terminate()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={t.PROFILE}"], capture_output=True)
print(f"run dir: {t.RUN}\ntranscript: {t.TRANSCRIPT}\nRESULT: {'PASS' if ok else 'FAIL'}")
sys.exit(0 if ok else 1)
