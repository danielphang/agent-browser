"""Verifier r1 (#349): the issue's Done-when on waitstate.html, independent of t_abx.py, run with one abx project.
usage: proof.py <abx project dir> <out dir> <label>. Env: ABX_PORT, ABX_PROFILE, ABX_HOME, V_BASE, V_PROBE (probe log).
For each of 3 fresh loads: the three waits, each wait's start and end against the page's own logged change time, and
the probe's input counts [inputs, mousemoves, wheels, keys, clicks] read before and after the waits. Then a timeout's
message, and wait --ref / click on a ref from before a reload. Every probe row of the run is also read for the
page-visible CDP flags (cdpEver, cdpNow, webdriver, untrustedInput, globals)."""
import json, os, re, subprocess, sys, time

ABX, OUT, LABEL = sys.argv[1], sys.argv[2], sys.argv[3]
BASE, PROBE = os.environ["V_BASE"], os.environ["V_PROBE"]
ENV = dict(os.environ, ABX_PACE="0", ABX_AGENT="v349")
os.makedirs(OUT, exist_ok=True)
T = os.path.join(OUT, "transcript.txt")


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", ABX, "abx", *a], env=ENV, capture_output=True, text=True, timeout=90)
    t1 = time.time()
    with open(T, "a") as f:
        f.write(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{t1 - t0:.2f}s] [t0={t0:.3f}]\n--- stdout\n{p.stdout}"
                f"--- stderr\n{p.stderr}\n")
    line1 = (p.stdout or p.stderr).strip().splitlines()
    return {"code": p.returncode, "out": p.stdout, "line1": line1[0] if line1 else "", "t0": t0, "t1": t1}


def ref(snap, role, name):
    m = re.search(rf'- {role} "{name}"[^\n]*\[(e\d+)\]', snap)
    return m[1] if m else "e0"


def rows(tag=None):
    out = []
    for ln in open(PROBE):
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get("page", "").endswith("/waitstate.html") and r.get("tag", "").startswith(LABEL) and (
                tag is None or r["tag"] == tag):
            out.append(r)
    return out


def counts(tag):
    rs = rows(tag)
    if not rs:
        return None
    r = max(rs, key=lambda r: r["wall"])
    return [r["inputs"], r["x"].get("mmRaw"), r["x"].get("wheels"), len(r["x"].get("keys", [])),
            len(r["x"].get("clicks", []))]


def at(text, what):
    m = re.search(rf"{what} at (\d+)", text)
    return int(m[1]) if m else None


res = {"abx": ABX, "loads": []}
for i in range(3):
    tag = f"{LABEL}{i}"
    o = abx("open", f"{BASE}/waitstate.html?tag={tag}")
    s = abx("snapshot")
    field, go, det = ref(s["out"], "textbox", "From"), ref(s["out"], "button", "Continue"), ref(
        s["out"], "button", "Fare details")
    time.sleep(0.2)
    c0 = counts(tag)
    f = abx("wait", "--ref", field, "--value", "SFO")
    c = abx("wait", "--ref", go, "--state", "enabled")
    time.sleep(1.5)
    c1 = counts(tag)
    k = abx("click", det)
    time.sleep(0.2)
    c2 = counts(tag)
    d = abx("wait", "--ref", det, "--state", "expanded")
    t = abx("text")
    time.sleep(1.5)
    c3 = counts(tag)
    waits = []
    for w, what in ((f, "from filled"), (c, "continue enabled"), (d, "details expanded")):
        a = at(t["out"], what)
        waits.append({"wait": what, "exit": w["code"], "line1": w["line1"],
                      "start_ms_after_change": a and round(w["t0"] * 1000 - a),
                      "end_ms_after_change": a and round(w["t1"] * 1000 - a)})
    res["loads"].append({"tag": tag, "exits": [x["code"] for x in (o, s, f, c, k, d, t)], "waits": waits,
                         "probe_counts [inputs, mmRaw, wheels, keys, clicks]": {
                             "before waits": c0, "after From+Continue waits": c1, "after click": c2,
                             "after Fare details wait": c3}})
tag = f"{LABEL}2"
late = abx("wait", "--ref", det, "--state", "collapsed", "--timeout", "2")
full = abx("wait", "--ref", field, "--value", "LAX", "--timeout", "2")
res["timeouts"] = [{"exit": x["code"], "line1": x["line1"], "secs": round(x["t1"] - x["t0"], 2)} for x in (late, full)]
o2 = abx("open", f"{BASE}/waitstate.html?tag={LABEL}reload")
w2 = abx("wait", "--ref", go, "--state", "enabled")
k2 = abx("click", go)
res["after reload"] = {"open": o2["code"], "wait": [w2["code"], w2["line1"]], "click": [k2["code"], k2["line1"]]}
time.sleep(1.5)
flags = {}
for r in rows():
    for k_ in ("cdpEver", "cdpNow", "webdriver", "untrustedInput", "legacyEver"):
        if r.get(k_):
            flags.setdefault(k_, []).append(r["tag"])
    if r.get("globals"):
        flags.setdefault("globals", []).append([r["tag"], r["globals"]])
res["probe rows read"] = len(rows())
res["page-visible flags set (tag list)"] = flags
json.dump(res, open(os.path.join(OUT, "result.json"), "w"), indent=1)
print(json.dumps(res, indent=1))
