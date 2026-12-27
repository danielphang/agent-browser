"""#356 r2 verifier: SKILL.md's read-back for suggestion boxes as written at the fix-wave head (3bde1079), applied
mechanically to the snapshot an agent takes after each way of filling an autocomplete.html field, and compared with
the page's own answer from `abx text` (`<Field>: SFO / San Francisco, CA` or `<Field>: none`).

    ABX_IT_CDP_PORT=935x ABX_IT_WEB_PORT=88xx ABX_IT_BASE=<dir> [VERIFY_ABX=<abx project dir>] \
        uv run --project abx python ../r1-verifier/run_check.py <worktree> <this file>:readback

VERIFY_ABX points t_abx's abx() at another abx project (main's copy, for the main-vs-branch run).

The rule at HEAD, for a suggestion box: the field holds the whole name (`combobox "<F>" = "<name>"`, or the name on a
`StaticText` line just before the field), and its list is gone (no `option` line, no suggestion line after the field,
no `expanded` on the field's line). For a datalist field: the field holds the full value.
"""
import json
import os
import re
from pathlib import Path

SFO = "San Francisco, CA (SFO)"
SUGGESTIONS = ("San Francisco, CA (SFO)", "San Fernando, Philippines (SFE)", "San Felipe, Mexico (SFH)")


def rule(snap, field, datalist):
    lines = snap.splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.strip().startswith(f'- combobox "{field}"'))
    fl = lines[i].strip()
    holds = f'= "{SFO}"' in fl or lines[i - 1].strip().startswith(f'- StaticText "{SFO}"')
    if datalist:
        return {"field_line": fl, "holds": holds, "list_gone": None, "rule_says_picked": holds}
    left = [ln.strip() for ln in lines if ln.strip().startswith("- option ")]
    left += [ln.strip() for ln in lines[i + 1:] if any(ln.strip().startswith(f'- StaticText "{s}"') for s in SUGGESTIONS)]
    gone = not left and "expanded" not in fl
    return {"field_line": fl, "holds": holds, "suggestion_lines_left": left, "list_gone": gone,
            "rule_says_picked": holds and gone}


def readback(t):
    if os.environ.get("VERIFY_ABX"):
        t.ABX = Path(os.environ["VERIFY_ABX"])
    print(f"abx project: {t.ABX}")
    base = t.BASE + "/autocomplete.html"
    rows = []

    def run(*a):
        r = t.abx(*a)
        print(f"$ abx {' '.join(a)}\n[exit {r.code}]\n{r.out}{('stderr: ' + r.err) if r.err.strip() else ''}")
        return r

    def case(tag, field, steps, datalist=False):
        print(f"\n===== {tag}: {field}")
        run("open", f"{base}?tag={tag}")
        snap = run("snapshot").out
        box = t.ref(snap, "combobox", field)
        exits = []
        for step in steps:
            args = []
            for x in step:
                if x == "BOX":
                    x = box
                elif isinstance(x, tuple):
                    x = t.ref(snap, x[0], x[1])
                args.append(x)
            r = run(*args)
            exits.append(r.code)
            if args[0] == "snapshot":
                snap = r.out
        final = run("snapshot").out
        page = dict(re.findall(r"\b(From|To|Stopover): ([^\n]*)", run("text").out))[field]
        row = {"tag": tag, "field": field, "exits": exits, **rule(final, field, datalist), "page": page}
        row["page_picked"] = page == "SFO / San Francisco, CA"
        row["agree"] = row["rule_says_picked"] == row["page_picked"]
        rows.append(row)

    settle = ("type", "BOX", "San F", "--settle")
    case("r2fromclick", "From", [settle, ("snapshot",), ("click", ("option", SFO))])
    case("r2toclick", "To", [settle, ("snapshot",), ("click", ("StaticText", SFO))])
    case("r2fromkeys", "From", [settle, ("press", "ArrowDown"), ("press", "Enter")])
    case("r2frompartial", "From", [settle])
    case("r2fromtyped", "From", [("type", "BOX", SFO, "--settle")])
    case("r2totyped", "To", [("type", "BOX", SFO, "--settle")])
    case("r2via", "Stopover", [settle, ("snapshot",), ("wait", "--text", "San Francisco", "--timeout", "5"),
                               ("type", "BOX", SFO, "--clear")], datalist=True)
    # outside the recipe: the full name typed, then focus leaves the field before the read-back snapshot
    case("r2fromtypedtab", "From", [("type", "BOX", SFO, "--settle"), ("press", "Tab")])
    case("r2totypedtab", "To", [("type", "BOX", SFO, "--settle"), ("press", "Tab")])

    print("\n===== ROWS")
    for r in rows:
        print(json.dumps(r))
    recipe = [r for r in rows if not r["tag"].endswith("tab")]
    print(f"recipe cases: rule agrees with the page in {sum(r['agree'] for r in recipe)} of {len(recipe)}")
    off = [r for r in rows if r["tag"].endswith("tab")]
    print(f"off-recipe blur cases: rule agrees with the page in {sum(r['agree'] for r in off)} of {len(off)}")
