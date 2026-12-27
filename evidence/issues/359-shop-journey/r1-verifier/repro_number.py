"""r1 verifier: reproduce `abx type <Maximum price ref> 150` on shop/index.html leaving a value other than 150.

    ABX_IT_CDP_PORT=9352 ABX_IT_WEB_PORT=8873 ABX_IT_BASE=$TMPDIR/abx-it-359v uv run --project abx python \
        evidence/issues/359-shop-journey/r1-coder/run_check.py <root> evidence/issues/359-shop-journey/r1-verifier/repro_number.py:repro

For each of N fresh loads: open, snapshot, type 150 into the Maximum price field (an <input type=number>), snapshot
again and read the field's value from the snapshot line `spinbutton "Maximum price" = "<value>"`. Then print, per
load, the probe's record of the type's click (offset from the field's centre as a fraction of its width) and the
change events the page saw, so a value that is not 150 can be traced to what the click hit."""
import json
import re

N = 12


def repro(t):
    got = []
    for i in range(N):
        o = t.abx("open", f"{t.BASE}/shop/index.html?tag=num{i}")
        s = t.abx("snapshot")
        r = t.ref(s.out, "spinbutton", "Maximum price")
        typed = t.abx("type", r or "e0", "150")
        after = t.abx("snapshot")
        m = re.search(r'spinbutton "Maximum price" = "([^"]*)"', after.out)
        got.append({"i": i, "ref": r, "type_exit": typed.code, "type_line1": typed.line1,
                    "value": m and m[1], "open_exit": o.code})
        print(f"trial {i}: open={o.code} type {r} 150 -> exit {typed.code} line1={typed.line1!r}; "
              f"snapshot value={m and m[1]!r}")
    t.wait_for(lambda: len([p for p in t.latest_per_page() if p.get("tag", "").startswith("num")]) >= N)
    for p in sorted(t.latest_per_page(), key=lambda p: p["wall"]):
        if not str(p.get("tag", "")).startswith("num"):
            continue
        clicks = [(c.get("el"), c.get("dx"), c.get("dy")) for c in p["x"].get("clicks", [])]
        changes = [c["value"] for c in p["x"].get("changes", []) if c["ty"] == "change"]
        early = [e for e in p["x"].get("inputEv", []) if e["ty"] == "input" and not e.get("it")]
        print(f"probe {p['tag']}: clicks={clicks} change values={changes} input events with no inputType={len(early)}")
    bad = [g for g in got if g["value"] != "150"]
    print(f"RESULT: {len(bad)} of {N} trials left a value other than 150, all with exit "
          f"{sorted({g['type_exit'] for g in bad})}: {[(g['i'], g['value']) for g in bad]}")
