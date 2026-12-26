"""Tabulate hunt*-{main,branch}.jsonl: per field and tree, how each `type` ended, judged from the raw dump.
appended = exit 0 and the editor's text is its start text plus the typed text (spaces normalised);
ok-unchanged = exit 0 and the text is unchanged (abx said ok, nothing landed); refused = exit 1 `nothing typed`, the
page saw no keydown and the text is unchanged; other = anything else. Also: where the selection sat after the press.
rf1 copy of r1-verifier/tally.py: adds `refused after keys` = exit 1 `nothing typed`, the page saw keydowns, the text
is unchanged (the rf1 design sends the keys before it refuses).
r2 verifier copy: adds the texts of keyrafx and clearempty."""
import collections
import glob
import json

START = {"chip": "Hi there @Bob", "mid": "Hi @Robert Johnson-Smith there", "lead": "@Robert Johnson-Smith hi",
         "frame": "Hi there, see you soon", "inner": "Hi [Robert Johnson-Smith]", "slate": "Hi ﻿@Robert Johnson-Smith"}
TYPED = {"clear": " new", "keyrafx": "x", "clearempty": ""}
norm = lambda s: " ".join(s.replace("\xa0", " ").split()) if s else s
tally = collections.defaultdict(collections.Counter)
for path in sorted(glob.glob("hunt*-main.jsonl") + glob.glob("hunt*-branch.jsonl")):
    for ln in open(path):
        r = json.loads(ln)
        d, code, f = r["dump"], r["exits"][2], r["f"]
        start, typed = START.get(f, "Hi @Robert Johnson-Smith"), TYPED.get(f, " yo")
        text = norm(d["text"]) if d else None
        keys = [e for e in d["ev"] if e[1] == "keydown"] if d else None
        after = next((e[2] for e in d["ev"] if e[1] == "after-mouseup"), "?") if d else "?"
        want = norm(typed) if r["clear"] else norm(start + typed)
        kind = ("appended" if code == 0 and text == want else "ok-unchanged" if code == 0 and text == norm(start)
                else "refused" if code == 1 and "nothing typed" in r["type_stdout"] and not keys and text == norm(start)
                else "refused after keys" if code == 1 and "nothing typed" in r["type_stdout"] and keys
                and text == norm(start)
                else "other")
        caret = "caret in [ne] part" if "[ne]" in after.split(" .. ")[0] else "caret in editable"
        tally[(f, r["tree"])][f"{kind} ({caret})"] += 1
for (f, tree), c in sorted(tally.items()):
    print(f"{f:7} {tree:7} {sum(c.values()):2} runs  " + ", ".join(f"{k}: {v}" for k, v in sorted(c.items())))
