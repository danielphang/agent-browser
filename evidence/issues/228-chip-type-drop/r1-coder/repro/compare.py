"""Tabulate repro-main.jsonl and repro-branch.jsonl (repro.py, 10 runs each): per run, what the press hit, where the
selection sat after it, the `type` exit and first output line, the keydowns the field saw, the inputs it took, and
its text after. Then the tally the merge rule needs: runs that printed ok with the field unchanged."""
import json
import sys

START = "Hi there @Bob"
for label in ("main", "branch"):
    rows = [json.loads(ln) for ln in open(f"repro-{label}.jsonl")]
    print(f"== {label}")
    tally = {"appended": 0, "refused, no key": 0, "ok, unchanged": 0, "other": 0}
    for r in rows:
        d, code, line1 = r["dump"], r["exits"][2], (r["type_stdout"].splitlines() or [""])[0]
        ev = d["ev"]
        hit = next((e[4] for e in ev if e[1] == "mousedown"), None)
        after = next((e[2] for e in ev if e[1] == "after-mouseup"), None)
        keys = [e[2] for e in ev if e[1] == "keydown"]
        inputs = "".join(e[3] or "" for e in ev if e[1] == "input")
        text = d["text"].replace("\xa0", " ")
        kind = ("appended" if code == 0 and text == START + " yo" else "refused, no key"
                if code == 1 and text == START and not keys else "ok, unchanged" if code == 0 and text == START
                else "other")
        tally[kind] += 1
        print(f" run {r['run']:2}  press on <{hit}>  caret after press: {after}\n"
              f"         type exit {code} {line1!r}  keydowns {keys}  inserted {inputs!r}  text {d['text']!r}  -> {kind}")
    print(f" tally: {tally}")
