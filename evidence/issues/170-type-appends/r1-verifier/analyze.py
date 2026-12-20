"""Summarise verify-main.jsonl and verify-branch.jsonl: values against the expected append, and per field what the page
saw between the click and the first typed character (from its own event log: [id, type, key, code, meta, trusted, ms,
scrollY]). A no-break space (what a contenteditable inserts for a typed space next to
an edge) counts as a space. Usage: python3 analyze.py > analysis.txt"""
import json
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
START = {"golf": "San Francisco golf courses", "tee": "tee times at baylands golf", "rtl": "שלום עולם טוב מאוד",
         "picky": "golf courses near", "mail": "someone@example.com", "site": "https://example.com/path",
         "phone": "4155551234567", "secret": "hunter2hunter2", "find": "baylands golf course",
         "rich": "one twothree four", "chip": "Hi there @Bob", "shade": "shadow value text"}
TYPED = {"golf": " near me", "tee": " course", "rtl": " abc", "picky": " xyz", "mail": ".uk", "site": "/more",
         "phone": "89", "secret": "!!", "find": " today", "rich": " five", "chip": " yo", "shade": " more"}
LONG = "\n".join(f"line {i}" for i in range(1, 31)) + " END\nline 31"


def chord(events, field):
    """Key events on `field` before its first printable keydown, the mouseup->first key gap, keypress count, untrusted."""
    ev = [e for e in events if e[0] == field]
    ups = [e for e in ev if e[1] == "mouseup"]
    keys = [e for e in ev if e[1] in ("keydown", "keyup", "keypress")]
    first_char = next((i for i, e in enumerate(keys) if e[1] == "keydown" and len(e[2]) == 1), len(keys))
    pre = keys[:first_char]
    holds, downs = {}, {}
    for _, kind, key, code, meta, _, ms, _ in pre:
        if kind == "keydown":
            downs[code] = ms
        elif kind == "keyup" and code in downs:
            holds[code] = round(ms - downs.pop(code), 1)
    gap = round(keys[0][6] - ups[-1][6], 1) if ups and keys else None
    return {"pre": [f"{k}:{c}{'+meta' if m else ''}" for _, k, _, c, m, *_ in pre], "holds_ms": holds,
            "mouseup_to_first_key_ms": gap, "keypress_with_meta": sum(1 for e in keys if e[1] == "keypress" and e[4]),
            "untrusted": sum(1 for e in ev if not e[5])}


for tree in ("main", "branch"):
    print(f"== {tree}")
    for line in (HERE / f"verify-{tree}.jsonl").read_text().splitlines():
        r = json.loads(line)
        v, ev = r["values"], r["events"]
        bad_exit = {k: x for k, x in r["exits"].items() if x not in (0, [0, 0], [0, 0, 0])}
        print(f" run {r['run']}  nonzero exits: {bad_exit or 'none'}")
        for f in START:
            want = START[f] + TYPED[f]
            print(f"  {f:6} {'OK ' if v[f].replace(chr(0xa0), ' ') == want else 'BAD'} {v[f]!r}  {json.dumps(chord(ev, f))}")
        print(f"  blank  {'OK ' if v['blank'] == 'hello world' else 'BAD'} {v['blank']!r}  "
              f"{json.dumps(chord(ev, 'blank'))}")
        print(f"  wipe   {'OK ' if v['wipe'] == 'x' else 'BAD'} {v['wipe']!r}  {json.dumps(chord(ev, 'wipe'))}")
        print(f"  long   {'OK ' if v['long'] == LONG else 'BAD'} ...{v['long'][-24:]!r}")
        print(f"  day    {v['day']!r} (started 2026-12-07; typed '9' into the Day segment)  {json.dumps(chord(ev, 'day'))}")

print("== --clear on Wipe, page-measured holds (keydown->keyup of the same code, ms) and gaps between its 6 events")
for tree in ("main", "branch"):
    for line in (HERE / f"verify-{tree}.jsonl").read_text().splitlines():
        r = json.loads(line)
        keys = [e for e in r["events"] if e[0] == "wipe" and e[1] in ("keydown", "keyup")][:6]
        downs, holds = {}, {}
        for _, kind, _, code, _, _, ms, _ in keys:
            if kind == "keydown":
                downs[code] = ms
            elif code in downs:
                holds[code] = round(ms - downs.pop(code), 1)
        print(f"  {tree} run {r['run']}: events={[f'{e[1]}:{e[3]}' for e in keys]} holds={holds} "
              f"gaps={[round(b[6] - a[6], 1) for a, b in zip(keys, keys[1:])]}")

print("== tally: runs where the field reads back the expected value (main vs branch); a regression is main > branch")
tally = {}
for tree in ("main", "branch"):
    for line in (HERE / f"verify-{tree}.jsonl").read_text().splitlines():
        v = json.loads(line)["values"]
        got = {f: v[f].replace(chr(0xa0), " ") == START[f] + TYPED[f] for f in START}
        got.update(blank=v["blank"] == "hello world", wipe=v["wipe"] == "x", long=v["long"] == LONG)
        for f, ok in got.items():
            tally.setdefault(f, {"main": 0, "branch": 0})[tree] += ok
for f, t in tally.items():
    print(f"  {f:6} main {t['main']}/3  branch {t['branch']}/3{'  REGRESSION' if t['main'] > t['branch'] else ''}")
print(f"  regressions: {sum(t['main'] > t['branch'] for t in tally.values())}")
