#!/usr/bin/env python3
"""Verifier r1 driver for #279: type the issue's text and Cn edge cases into local pages on a throwaway Chrome (9335),
then read back what the page got. Same driver runs against main's tree and the branch's tree.

    python3 hunt.py <repo-root> <out.jsonl>

For each case: `abx type <ref> <text> --clear` (argv, exit, stdout, stderr), the field's value from the probe log
(index.html) or the snapshot (fields.html textarea), and the keydown/input events the probe saw for that command.
"""
import json, os, re, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
RUN = Path(tempfile.mkdtemp(prefix="abx-279-verify-"))
LOG, HDR = RUN / "probe.jsonl", RUN / "headers.jsonl"
LOG.touch(); HDR.touch()
(RUN / "profile").mkdir(); (RUN / "home").mkdir()
ENV = dict(os.environ, ABX_PORT="9335", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="it")
BASE = "http://127.0.0.1:8771"
REF = re.compile(r'^\s*- (\S+) "(.*?)"(?: = "(.*?)")?(?: \([a-z, ]+\))? \[(e\d+)\]')

CASES = [
    ("issue text: so tired U+1FAE9", "so tired \U0001fae9"),
    ("U+1FAE9 + U+20C1", "so tired \U0001fae9 ⃁"),
    ("U+1FADF splatter", "a\U0001fadfb"),
    ("U+1FAEA distorted face", "a\U0001faeab"),
    ("U+1F600 control (always accepted)", "a\U0001f600b"),
    ("U+0378 unassigned BMP", "a͸b"),
    ("U+FDD0 noncharacter", "a﷐b"),
    ("U+FFFE noncharacter", "a￾b"),
    ("U+FFFF noncharacter", "a￿b"),
    ("U+1FFFF noncharacter", "a\U0001ffffb"),
    ("U+10FFFF noncharacter", "a\U0010ffffb"),
    ("U+E0080 unassigned plane 14", "a\U000e0080b"),
    ("U+2028 line separator (must refuse)", "a b"),
    ("U+200D ZWJ (must refuse)", "a‍b"),
]


def abx(*a):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, timeout=120, cwd=ROOT)
    return {"argv": list(a), "exit": p.returncode, "stdout": p.stdout, "stderr": p.stderr, "t0": t0, "t1": time.time()}


def probe_lines():
    res = []
    for ln in LOG.read_text().splitlines():
        try:
            res.append(json.loads(ln))
        except ValueError:
            pass
    return res


def latest(page):
    ls = [l for l in probe_lines() if l.get("page", "").endswith(page) and "pid" in l]
    return max(ls, key=lambda l: l["wall"]) if ls else None


def window(items, r, pad=300):
    return [i for i in items if r["t0"] * 1000 - pad <= i.get("wall", 0) <= r["t1"] * 1000 + pad]


def main():
    assert not subprocess.run(["lsof", "-nP", "-iTCP:9335", "-iTCP:8771", "-sTCP:LISTEN"], capture_output=True).stdout
    srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(ROOT / "stealth-check" / "www"),
                            str(LOG), "8771", str(HDR)])
    rows = []
    try:
        for _ in range(50):
            try:
                urllib.request.urlopen(BASE + "/index.html", timeout=0.5); break
            except OSError:
                time.sleep(0.1)
        rows.append({"step": "open", **abx("open", BASE + "/index.html?tag=v279")})
        snap = abx("snapshot"); rows.append({"step": "snapshot", **snap})
        tb = next(m.group(4) for m in map(REF.match, snap["stdout"].splitlines()) if m and m.group(1) == "textbox" and m.group(2) == "Name field")
        for name, text in CASES:
            r = abx("type", tb, text, "--clear")
            time.sleep(1.5)
            l = latest("index.html") or {}
            x = l.get("x", {})
            keys = [k for k in window(x.get("keys", []), r) if k.get("el") == "typebox" and k["ty"] == "d"]
            iev = [e for e in window(x.get("inputEv", []), r) if e.get("el") == "typebox"]
            value = l.get("fields", {}).get("typebox")
            rows.append({"step": "type", "case": name, "text": text, "text_cps": [f"U+{ord(c):04X}" for c in text],
                         **r, "field_value": value, "field_cps": [f"U+{ord(c):04X}" for c in value or ""],
                         "value_equals_text": value == text,
                         "keydowns": [(k["key"], k["code"], k["kc"]) for k in keys][-len(text):],
                         "input_events": [(e["ty"], e["it"], e["data"], e["tr"]) for e in iev
                                          if e["it"] != "deleteContentBackward"][-len(text):]})
        # textarea on a second page (no probe there): value read back from the snapshot
        rows.append({"step": "open", **abx("open", BASE + "/fields.html")})
        snap = abx("snapshot"); rows.append({"step": "snapshot", **snap})
        ta = next(m.group(4) for m in map(REF.match, snap["stdout"].splitlines()) if m and m.group(1) == "textbox" and m.group(2) == "Reply")
        text = "so tired \U0001fae9 ⃁"
        r = abx("type", ta, text, "--clear")
        snap2 = abx("snapshot", "--find", "Reply")
        val = next((m.group(3) for m in map(REF.match, snap2["stdout"].splitlines()) if m and m.group(1) == "textbox" and m.group(2) == "Reply"), None)
        rows.append({"step": "type", "case": "textarea Reply: so tired U+1FAE9 U+20C1", "text": text, **r,
                     "snapshot_after": snap2["stdout"], "field_value": val, "value_equals_text": val == text})
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        srv.terminate()
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
        with OUT.open("w") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=True) + "\n")
        print(f"run dir: {RUN}; rows: {len(rows)}")
        for row in rows:
            if row["step"] == "type":
                print(f"{row['case']}: exit={row['exit']} line1={row['stdout'].splitlines()[0] if row['stdout'] else ''!r} "
                      f"err={row['stderr'].strip()[-120:]!r} value={row.get('field_value')!r} equal={row['value_equals_text']} "
                      f"keys={row.get('keydowns')}")


main()
