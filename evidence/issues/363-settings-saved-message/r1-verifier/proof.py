"""r1 verifier for #363: the issue's Done-when, run on stealth-check/www/settings.html with abx, raw rows printed.
Each function takes the t_abx module (see run_proof.py) and returns an exit code: 1 when a row misses the Done-when.

journey  per switch kind, 3 fresh loads: click it, snapshot shows (checked), click Save, `wait --text "Saved"`, `text`
         shows the change in #saved; then `text` every ~0.5 s until "Saved" is gone (the message really goes away)
nosave   per switch kind, 1 fresh load: click it, no Save, `wait --text "Saved" --timeout 3` exits 1
knob     the div switch, 15 fresh loads: where the click landed (probe mousedown) against the knob's box before the
         click, and whether snapshot then shows (checked)
"""
import json
import re
import time

SWITCHES = {"weekly": "Email me weekly", "news": "Product news", "alerts": "Security alerts"}


def state(out, name):
    m = re.search(rf'^\s*- switch "{re.escape(name)}"(?: = ".*?")?(?: \(([a-z, ]+)\))? \[', out, re.M)
    return None if not m else (m[1] or "").split(", ")


def stored_line(out):
    return next((ln.strip() for ln in out.splitlines() if ln.strip().startswith("Stored settings")), None)


def journey(t):
    bad = 0
    for key, name in SWITCHES.items():
        want = "Stored settings: " + " ".join(f"{k}={'on' if k == key else 'off'}" for k in SWITCHES)
        for i in range(3):
            o = t.abx("open", f"{t.BASE}/settings.html?tag=v-{key}{i}")
            s = t.abx("snapshot")
            c = t.abx("click", t.ref(s.out, "switch", name) or "e0")
            a = t.abx("snapshot")
            v = t.abx("click", t.ref(a.out, "button", "Save") or "e0")
            w = t.abx("wait", "--text", "Saved")
            x = t.abx("text")
            gone_at, polls = None, []
            while time.time() - v.t1 < 6:
                p = t.abx("text")
                polls.append((round(p.t1 - v.t1, 2), "Saved" in p.out))
                if "Saved" not in p.out:
                    gone_at = round(p.t1 - v.t1, 2)
                    break
                time.sleep(0.4)
            last_present = max((s_ for s_, has in polls if has), default=None)
            row = {"switch": name, "load": i, "exits": [r.code for r in (o, s, c, a, v, w, x)],
                   "before": state(s.out, name), "after": state(a.out, name),
                   "click_save_s": round(v.secs, 2), "wait": w.line1, "wait_s": round(w.secs, 2),
                   "stored": stored_line(x.out), "saved_in_text": "Saved" in x.out.split("Stored settings")[0],
                   "saved_last_seen_s_after_save_returned": last_present,
                   "saved_gone_s_after_save_returned": gone_at}
            ok = (row["exits"] == [0] * 7 and row["before"] == [""] and row["after"] and "checked" in row["after"]
                  and row["wait"] == "ok" and row["wait_s"] < 1 and row["stored"] == want and gone_at is not None)
            bad += not ok
            print(("OK   " if ok else "MISS ") + json.dumps(row))
    print(f"journey: {9 - bad} of 9 rows meet the Done-when")
    return 1 if bad else 0


def nosave(t):
    bad = 0
    for key, name in SWITCHES.items():
        o = t.abx("open", f"{t.BASE}/settings.html?tag=v-nosave-{key}")
        s = t.abx("snapshot")
        c = t.abx("click", t.ref(s.out, "switch", name) or "e0")
        w = t.abx("wait", "--text", "Saved", "--timeout", "3")
        x = t.abx("text")
        row = {"switch": name, "exits": [o.code, s.code, c.code, w.code], "wait": w.line1, "wait_s": round(w.secs, 2),
               "stored": stored_line(x.out)}
        ok = row["exits"] == [0, 0, 0, 1] and row["wait"].startswith("error: timeout")
        bad += not ok
        print(("OK   " if ok else "MISS ") + json.dumps(row))
    print(f"nosave: {3 - bad} of 3 rows meet the Done-when")
    return 1 if bad else 0


def toggle_box(t, url_part):
    """[x, y, w, h] of #alerts, read over the harness's own CDP connection with DOM.* (test code, not abx)."""
    from websockets.sync.client import connect
    tabs = json.loads(t.DIRECT.open(f"http://127.0.0.1:{t.CDP_PORT}/json/list", timeout=5).read())
    ws = next(x["webSocketDebuggerUrl"] for x in tabs if x.get("type") == "page" and url_part in x.get("url", ""))
    with connect(ws, max_size=None, proxy=None) as c:
        def send(i, method, params):
            c.send(json.dumps({"id": i, "method": method, "params": params}))
            while (m := json.loads(c.recv())).get("id") != i:
                pass
            return m["result"]
        root = send(1, "DOM.getDocument", {"depth": 0})["root"]["nodeId"]
        node = send(2, "DOM.querySelector", {"nodeId": root, "selector": "#alerts"})["nodeId"]
        q = send(3, "DOM.getContentQuads", {"nodeId": node})["quads"][0]
        return [q[0], q[1], q[2] - q[0], q[5] - q[1]]


def knob(t):
    rows, bad = [], 0
    for i in range(15):
        tag = f"v-knob{i}"
        o = t.abx("open", f"{t.BASE}/settings.html?tag={tag}")
        s = t.abx("snapshot")
        c = t.abx("click", t.ref(s.out, "switch", SWITCHES["alerts"]) or "e0")
        a = t.abx("snapshot")
        downs = t.wait_for(lambda: t.clicks_in(c))
        bx, by, bw, bh = toggle_box(t, tag)
        pt = (downs[-1]["x"], downs[-1]["y"]) if downs else None
        on_knob = pt is not None and bx + 2 <= pt[0] <= bx + 22 and by + 2 <= pt[1] <= by + 22
        row = {"load": i, "exits": [o.code, s.code, c.code, a.code], "click": c.line1, "point": pt,
               "toggle_box": [round(v, 1) for v in (bx, by, bw, bh)], "on_knob": on_knob,
               "after": state(a.out, SWITCHES["alerts"])}
        ok = row["exits"] == [0, 0, 0, 0] and row["after"] and "checked" in row["after"]
        bad += not ok
        rows.append(row)
        print(("OK   " if ok else "MISS ") + json.dumps(row))
    print(f"knob: {15 - bad} of 15 clicks turned the div switch on; "
          f"{sum(r['on_knob'] for r in rows)} of 15 landed on the knob")
    return 1 if bad else 0


def all_(t):
    return max(journey(t), nosave(t), knob(t))
