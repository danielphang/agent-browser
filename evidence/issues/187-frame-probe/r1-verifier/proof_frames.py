"""Done-when proof for #187, recomputed from a t_abx run's raw files (not from its PASS lines):
the probe log has rows from both frame documents (same-origin and cross-site), they carry abx's clicks and keys,
and each probe-wide predicate of t_abx.py section 13 holds on the frame rows. Then the gating results of the same
run for those checks. Usage: python3 -I proof_frames.py <t_abx --out dir>"""
import json, re, sys
from pathlib import Path
d = Path(sys.argv[1])
L = [json.loads(x) for x in (d / "probe-abx.jsonl").read_text().splitlines() if x.startswith("{")]
best = {}
for l in L:
    if "pid" in l and (l["pid"] not in best or l["wall"] >= best[l["pid"]]["wall"]):
        best[l["pid"]] = l
F = [l for l in best.values() if l["page"] == "/frame.html"]
print(f"probe lines={len(L)} page loads={len(best)} frame.html loads={len(F)} frame.html lines={sum(l.get('page') == '/frame.html' for l in L)}")
ok = True
def pred(name, v):
    global ok
    ok &= bool(v)
    return f"{name}={'ok' if v else 'BAD'}"
def a4(l):
    h = l.get("hw") or {}; gl = h.get("gl") or ""; (ow, oh), (iw, ih) = l["outer"], l["inner"]
    return not (not gl or re.search(r"swiftshader|llvmpipe|software", gl, re.I) or h.get("screen") in (None, [800, 600])
                or ow < iw or oh <= ih or (h.get("notif"), h.get("notifQuery")) not in
                {("default", "prompt"), ("granted", "granted"), ("denied", "denied")})
for l in F:
    who = l["fields"].get("f") or "(no text typed)"
    keys = sum(1 for k in l["x"]["keys"] if k["ty"] == "d" and k["el"] == "f")
    lines = [x for x in L if x.get("pid") == l["pid"]]
    print(f"- pid={l['pid']} f={who!r} clicks={[(c['clicked'], c['moves'], c['buttons']) for c in l['x']['clicks']]} f-keydowns={keys} inputs={l['inputs']}")
    print("   ", ", ".join([
        pred("webdriver false (A1)", all(x.get("webdriver") is False for x in lines)),
        pred("no cdpNow/cdpEver (B1)", not any(x.get("cdpNow") or x.get("cdpEver") for x in lines)),
        pred("no untrusted (C1)", not any(x.get("untrustedInput") for x in lines)),
        pred("no globals (B2)", not any(x.get("globals") for x in lines)),
        pred("hidden/unfocused 0 (B5)", l["inputHidden"] == 0 and l["inputUnfocused"] == 0),
        pred("scrollNoWheel 0 (C7/C11)", l["x"]["scrollNoWheel"] == 0),
        pred("mousedown buttons==1", all(c["buttons"] == 1 for c in l["x"]["clicks"])),
        pred("zeroMoves 0 (C10)", l["x"]["zeroMoves"] == 0),
        pred("A4", a4(l)),
        pred("A11 ctx diff []", (l.get("ctx") or {}).get("worker") and l["ctx"]["diff"] == []),
        pred("B3 hooked>=10 foreign 0", (l.get("b3") or {}).get("hooked", 0) >= 10 and l["b3"]["foreign"] == 0)]))
docs = {l["fields"].get("f") for l in F}
both = {"sameTyped", "crossTyped"} <= docs and all(
    {"b", "f"} <= {c["clicked"] for c in l["x"]["clicks"]} for l in F if l["fields"].get("f") in ("sameTyped", "crossTyped"))
print(pred("rows from both frame documents with clicks on b and f", both))
R = json.loads((d / "results.json").read_text())
want = ("probe: ", "frames: the same-origin and the cross-site")
for r in R:
    if r[1].startswith(want) and r[0] != "INFO":
        print(f"  {r[0]:5} {r[1][:110]}  (lists /frame.html: {'/frame.html' in r[2]})")
        ok &= r[0] == "PASS"
print("RESULT:", "Done-when holds" if ok else "Done-when FAILS")
sys.exit(0 if ok else 1)
