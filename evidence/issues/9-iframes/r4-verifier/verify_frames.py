#!/usr/bin/env python3
"""#9 verifier driver (r4-verifier copy of r2-verifier/verify_frames.py, REF regex widened for value/state suffixes; r2 was a copy of rf1-coder/verify_frames.py; adds s_tx_* transform variants) (local pages only). Usage: verify_frames.py <abx project dir> <label> <out dir> <scenarios,...>
Serves a scratch copy of stealth-check/www plus r1-verifier/pages/ on 127.0.0.1:8772 (cross-site = localhost:8772),
throwaway Chrome on CDP 9336 with a scratch profile (never 9222 / ~/.agent-chrome). Acts with the given abx; observes
with the branch abx (OBS) so both variants are read the same way. Every command + exit + stdout/stderr -> transcript."""
import json, os, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

ABX, LABEL, OUT, SCEN = sys.argv[1], sys.argv[2], Path(sys.argv[3]), sys.argv[4].split(",")
OBS = os.environ["OBS_ABX"]
HERE = Path(__file__).resolve().parent
WT = HERE.parents[3]
S = Path(os.environ["VSCRATCH"]) / LABEL
shutil.rmtree(S, ignore_errors=True)
WWW = S / "www"; shutil.copytree(WT / "stealth-check/www", WWW); [shutil.copy(p, WWW) for p in (HERE / "pages").iterdir()]
PROFILE, HOME = S / "profile", S / "home"; PROFILE.mkdir(parents=True); HOME.mkdir()
PORT, CDP = 8772, 9336
BASE = f"http://127.0.0.1:{PORT}"
ENV = dict(os.environ, ABX_PORT=str(CDP), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0", ABX_AGENT="vf")
OUT.mkdir(parents=True, exist_ok=True)
T = open(OUT / "transcript.txt", "w")
RES = []


def abx(*a, who=None):
    argv = ["uv", "run", "--project", who or ABX, "abx", *a]
    p = subprocess.run(argv, env=ENV, capture_output=True, text=True, timeout=120)
    T.write(f"$ [{'obs' if who else LABEL}] abx {' '.join(a)}\nexit={p.returncode}\n--stdout--\n{p.stdout}--stderr--\n{p.stderr}\n\n"); T.flush()
    return p


def obs():
    return abx("snapshot", who=OBS).stdout


REF = re.compile(r'^\s*- (\w+) "([^"]*)"[^\[]*\[(\w+)\]')  # r4: tolerate main's  = "value" (focused) suffix


def ref(out, role, name):
    return next((m[3] for m in map(REF.match, out.splitlines()) if m and m[1] == role and m[2] == name), None)


def snap_until(*names):
    for _ in range(12):
        p = abx("snapshot")
        if p.returncode != 0 or all(ref(p.stdout, "button", n) for n in names):
            return p
        time.sleep(0.5)
    return p


def rec(name, ok, detail):
    RES.append({"scenario": name, "ok": ok, "detail": detail})
    print(("OK  " if ok else "BAD ") + name + " — " + detail[:400], flush=True)


def s_proof():
    abx("open", BASE + "/frames.html?v=proof"); time.sleep(1)
    p = snap_until("same frame button", "cross frame button")
    r = {(k, role): ref(p.stdout, role, f"{k} frame {x}") for k in ("same", "cross") for role, x in (("button", "button"), ("textbox", "field"))}
    rec("proof.snapshot_lists_frames", all(r.values()), f"exit={p.returncode} refs={r}")
    cl = {k: abx("click", r[k, "button"]) if r[k, "button"] else None for k in ("same", "cross")}
    ty = {k: abx("type", r[k, "textbox"], f"{k}Typed") if r[k, "textbox"] else None for k in ("same", "cross")}
    o = obs()
    for k in ("same", "cross"):
        rec(f"proof.click_{k}", bool(cl[k]) and cl[k].returncode == 0 and f"{k} clicked trusted=true" in o,
            f"exit={cl[k] and cl[k].returncode} observed={'yes' if f'{k} clicked trusted=true' in o else 'no'}")
        rec(f"proof.type_{k}", bool(ty[k]) and ty[k].returncode == 0 and f"{k} typed {k}Typed" in o,
            f"exit={ty[k] and ty[k].returncode} observed={'yes' if f'{k} typed {k}Typed' in o else 'no'}")
    # main-frame ref still works on the same page
    t = ref(p.stdout, "button", "Top button"); c = abx("click", t) if t else None
    rec("proof.top_ref_still_clicks", bool(c) and c.returncode == 0, f"ref={t} exit={c and c.returncode}")
    abx("open", BASE + "/frames.html?v=cap&captcha=1"); time.sleep(1)
    for _ in range(10):
        cap = abx("snapshot")
        if cap.returncode != 0: break
        time.sleep(0.5)
    rec("proof.captcha_exit3", cap.returncode == 3 and "captcha frame" not in cap.stdout, f"exit={cap.returncode}")


def frames_page(page, names=("same button", "cross button")):
    abx("open", f"{BASE}/{page}"); time.sleep(1)
    return snap_until(*names)


def s_cover():
    p = frames_page("v-cover.html")
    for k in ("same", "cross"):
        r = ref(p.stdout, "button", f"{k} button"); c = abx("click", r) if r else None
        o = obs()
        rec(f"cover.{k}_refused", bool(c) and c.returncode != 0 and "not clickable" in (c.stdout + c.stderr) and f"{k} clicked" not in o,
            f"ref={r} exit={c and c.returncode} out={(c.stdout + c.stderr).strip()[:160] if c else None} clicked_in_frame={f'{k} clicked' in o}")


def s_fold():
    p = frames_page("v-fold.html")
    for k in ("same", "cross"):
        r = ref(p.stdout, "button", f"{k} button"); c = abx("click", r) if r else None
        f = ref(p.stdout, "textbox", f"{k} field"); t = abx("type", f, f"{k}Typed") if f else None
        o = obs(); m = re.search(rf"{k} clicked (\w+) trusted=(\w+) moves_before=(\d+)", o)
        rec(f"fold.{k}_click", bool(c) and c.returncode == 0 and bool(m) and m[1] == "main" and m[2] == "true",
            f"exit={c and c.returncode} observed={m and m[0]}")
        rec(f"fold.{k}_type", bool(t) and t.returncode == 0 and f"{k} typed {k}Typed" in o, f"exit={t and t.returncode}")


def s_long():
    p = frames_page("v-long.html")
    for k in ("same", "cross"):
        r = ref(p.stdout, "button", f"{k} button"); c = abx("click", r) if r else None
        o = obs(); m = re.search(rf"{k} clicked (\w+) trusted=(\w+) moves_before=(\d+)", o)
        rec(f"long.{k}_click_after_wheel_in_frame", bool(c) and c.returncode == 0 and bool(m) and m[1] == "main",
            f"exit={c and c.returncode} out={(c.stdout + c.stderr).strip()[:160] if c else None} observed={m and m[0]}")


def s_nested():
    p = frames_page("v-nested.html", ("mid button", "deep button"))
    for k in ("deep", "mid"):
        r = ref(p.stdout, "button", f"{k} button"); c = abx("click", r) if r else None
        o = obs(); m = re.search(rf"{k} clicked (\w+) trusted=(\w+) moves_before=(\d+)", o)
        rec(f"nested.{k}_click", bool(c) and c.returncode == 0 and bool(m) and m[1] == "main" and m[2] == "true",
            f"ref={r} exit={c and c.returncode} out={(c.stdout + c.stderr).strip()[:160] if c else None} observed={m and m[0]}")
    f = ref(p.stdout, "textbox", "deep field"); t = abx("type", f, "deepTyped") if f else None
    rec("nested.deep_type", bool(t) and t.returncode == 0 and "deep typed deepTyped" in obs(), f"ref={f} exit={t and t.returncode}")


def s_scaled():
    p = frames_page("v-scaled.html")
    for k in ("same", "cross"):
        r = ref(p.stdout, "button", f"{k} button"); c = abx("click", r) if r else None
        o = obs(); m = re.search(rf"{k} clicked (\w+) trusted=(\w+)", o)
        wrong = bool(m) and m[1] != "main"
        rec(f"scaled.{k}_no_wrong_element", not (c and c.returncode == 0 and (wrong or not m)),
            f"exit={c and c.returncode} out={(c.stdout + c.stderr).strip()[:160] if c else None} observed={m and m[0]}")


def s_hidden():
    p = frames_page("v-hidden.html")
    for k in ("same", "cross"):
        r = ref(p.stdout, "button", f"{k} button"); c = abx("click", r) if r else None
        o = obs()
        rec(f"hidden.{k}_not_clicked", f"{k} clicked" not in o,
            f"listed={r} exit={c and c.returncode} out={(c.stdout + c.stderr).strip()[:160] if c else None}")


def s_nav():
    for btn, k, nk in (("renavigate cross same site", "cross", "cross2"), ("move cross to page site", "cross", "moved"),
                       ("move same to other site", "same", "same2")):
        p = frames_page("v-nav.html")
        old = ref(p.stdout, "button", f"{k} button"); n = ref(p.stdout, "button", btn)
        abx("click", n); time.sleep(1.5)
        c = abx("click", old)
        o = obs()
        rec(f"nav.{nk}_old_ref_stale", c.returncode != 0 and "stale ref" in (c.stdout + c.stderr) and f"{nk} clicked" not in o,
            f"old={old} exit={c.returncode} out={(c.stdout + c.stderr).strip()[:160]} new_frame_clicked={f'{nk} clicked' in o}")
    # same URL re-opened: frames are new documents
    p = frames_page("v-nav.html"); old = ref(p.stdout, "button", "cross button")
    abx("open", f"{BASE}/v-nav.html"); time.sleep(1.5)
    c = abx("click", old); o = obs()
    rec("nav.reopen_same_url_old_ref_stale", c.returncode != 0 and "cross clicked" not in o,
        f"old={old} exit={c.returncode} out={(c.stdout + c.stderr).strip()[:160]}")


def s_tells():
    abx("open", f"{BASE}/v-nested.html?v=tells"); time.sleep(3)
    for _ in range(5):
        abx("snapshot"); time.sleep(0.3)
    time.sleep(1)
    o = obs()
    stats = re.findall(r'"((?:mid|deep) stats [^"]*)"', o)
    rec("tells.frame_stats_after_5_snapshots", True, json.dumps(stats))



def s_translated():
    """rf1-coder: a translate-only transform (and translateZ(0) on a wrapper) must still click the right element."""
    p = frames_page("v-translated.html")
    for k in ("same", "cross"):
        r = ref(p.stdout, "button", f"{k} button"); c = abx("click", r) if r else None
        o = obs(); m = re.search(rf"{k} clicked (\w+) trusted=(\w+)", o)
        rec(f"translated.{k}_click", bool(c) and c.returncode == 0 and bool(m) and m[1] == "main",
            f"exit={c and c.returncode} out={(c.stdout + c.stderr).strip()[:160] if c else None} observed={m and m[0]}")


def s_rotated():
    """rf1-coder: rotate(180deg) keeps the bounding box size; must be refused, not land elsewhere."""
    p = frames_page("v-rotated.html")
    for k in ("same", "cross"):
        r = ref(p.stdout, "button", f"{k} button"); c = abx("click", r) if r else None
        o = obs(); m = re.search(rf"{k} clicked (\w+) trusted=(\w+)", o)
        rec(f"rotated.{k}_refused_or_right", not (c and c.returncode == 0 and (not m or m[1] != "main")),
            f"exit={c and c.returncode} out={(c.stdout + c.stderr).strip()[:160] if c else None} observed={m and m[0]}")



def _tx(page, keys, names=None):
    """r2-verifier: content in a transformed/zoomed iframe must be refused or land on the right element, never 'ok'
    on another element (or ok with no click at all)."""
    p = frames_page(page, names or tuple(f"{k} button" for k in keys))
    for k in keys:
        r = ref(p.stdout, "button", f"{k} button"); c = abx("click", r) if r else None
        o = obs(); m = re.search(rf"{k} clicked (\w+) trusted=(\w+)", o)
        rec(f"{page[:-5]}.{k}", bool(r) and not (c and c.returncode == 0 and (not m or m[1] != "main")),
            f"ref={r} exit={c and c.returncode} out={(c.stdout + c.stderr).strip()[:160] if c else None} observed={m and m[0]}")


def s_zoom(): _tx("v-zoom.html", ("same", "cross"))
def s_zoomwrap(): _tx("v-zoomwrap.html", ("same", "cross"))
def s_persp(): _tx("v-persp.html", ("same", "cross"))
def s_scaleprop(): _tx("v-scaleprop.html", ("same", "cross"))
def s_nestscale_outer(): _tx("v-nestscale-outer.html", ("mid", "deep"))
def s_nestscale_inner(): _tx("v-nestscale-inner.html", ("mid", "deep"))


srv = subprocess.Popen([sys.executable, str(WT / "stealth-check/server.py"), str(WWW), str(S / "probe.jsonl"), str(PORT)])
try:
    for _ in range(50):
        try: urllib.request.urlopen(BASE + "/frames.html", timeout=0.5); break
        except OSError: time.sleep(0.1)
    for s in SCEN:
        try: globals()["s_" + s]()
        except Exception as e: rec(s + ".error", False, repr(e))
finally:
    srv.terminate()
    subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"])
    (OUT / "results.json").write_text(json.dumps(RES, indent=1))
    T.close()
