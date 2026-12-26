"""#358 rvf1 coder: the Popup calendars recipe in skills/browser/SKILL.md, run as it now reads, 3 fresh loads.

    ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2 uv run --project abx python \
        evidence/issues/358-popup-calendar/r1-coder/run_check.py . evidence/issues/358-popup-calendar/rvf1-coder/recipe.py:recipe

Each load: click the field and snapshot; read December 17th's gridcell and button lines; click that button's ref
and read what abx prints and what the page took; click Next month by a fresh snapshot's ref; `snapshot --find
"February 15"`, click the button's ref it lists; the same for February 18; `snapshot` and read the field back.
"""
import re

FIELD = "Check-in – Check-out"
D17 = "Not available Thursday, December 17th, 2026"
D15, D18 = "Choose Monday, February 15th, 2027", "Choose Thursday, February 18th, 2027"


def page(out):
    m = re.search(r"checkin=(\S*) checkout=(\S*)\s+clicks=(\S*) views=(\S*) end", out)
    return list(m.groups()) if m else [None] * 4


def lines(out, name):
    return [l for l in out.splitlines() if f'"{name}"' in l]


def pair(out, name):
    m = re.search(rf'^  - gridcell "{name}" \[e(\d+)\]\n    - button "{name}" \[e(\d+)\]$', out, re.M)
    return bool(m) and int(m[2]) == int(m[1]) + 1


def recipe(t):
    runs = []
    for i in range(3):
        cmds = [t.abx("open", f"{t.BASE}/calendar.html?tag=rvf1rec{i}"), t.abx("snapshot")]
        cmds.append(t.abx("click", t.ref(cmds[-1].out, "textbox", FIELD) or "e0"))
        s1 = t.abx("snapshot")
        c17 = t.abx("click", t.ref(s1.out, "button", D17) or "e0")
        after17 = t.abx("text")
        s2 = t.abx("snapshot")
        n = t.abx("click", t.ref(s2.out, "button", "Next month") or "e0")
        f15 = t.abx("snapshot", "--find", "February 15")
        c15 = t.abx("click", t.ref(f15.out, "button", D15) or "e0")
        f18 = t.abx("snapshot", "--find", "February 18")
        c18 = t.abx("click", t.ref(f18.out, "button", D18) or "e0")
        a, x = t.abx("snapshot"), t.abx("text")
        cmds += [s1, c17, after17, s2, n, f15, c15, f18, c18, a, x]
        value = re.search(rf'^\s*- textbox "{FIELD}" = "(.*?)"', a.out, re.M)
        runs.append({"exits": [c.code for c in cmds], "d17": [l.strip() for l in lines(s1.out, D17)],
                     "c17": c17.out.strip(), "after17": page(after17.out)[:3],
                     "find15": f15.out.strip().splitlines()[-2:], "pair15": pair(f15.out, D15),
                     "pair18": pair(f18.out, D18), "page": page(x.out)[:3], "field": value and value[1]})
    t.check("rvf1 recipe: `snapshot --find` lists each day as its gridcell line, then its button line indented under "
            "it with the next ref, for February 15th and 18th, 3 of 3",
            all(r["pair15"] and r["pair18"] for r in runs), f"find15={[r['find15'] for r in runs]}", "#358 rvf1")
    t.check("rvf1 recipe: December 17th's gridcell line has no mark and its button line has `(disabled)`, 3 of 3",
            all(len(r["d17"]) == 2 and r["d17"][0].startswith(f'- gridcell "{D17}" [e')
                and r["d17"][1].startswith(f'- button "{D17}" (disabled) [e') for r in runs),
            f"d17={[r['d17'] for r in runs]}", "#358 rvf1")
    t.check("rvf1 recipe: a click on December 17th's button ref prints `ok` and the page takes no date "
            "(click log field,disabled:2026-12-17), 3 of 3",
            all(r["c17"].startswith("ok") and r["after17"] == ["", "", "field,disabled:2026-12-17"] for r in runs),
            f"[click output, page after]={[(r['c17'], r['after17']) for r in runs]}", "#358 rvf1")
    t.check("rvf1 recipe: clicking the button refs `snapshot --find` gave picks 2027-02-15 to 2027-02-18, the field "
            "reads back `Feb 15, 2027 – Feb 18, 2027`, and every command exits 0, 3 of 3",
            all(r["exits"] == [0] * 14 and r["page"] == ["2027-02-15", "2027-02-18",
                                                         "field,disabled:2026-12-17,next,day:2027-02-15,day:2027-02-18"]
                and r["field"] == "Feb 15, 2027 – Feb 18, 2027" for r in runs),
            f"runs={runs}", "#358 rvf1")
