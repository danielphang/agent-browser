"""#358 rvf1 verifier: R358-1, the Popup calendars recipe text in skills/browser/SKILL.md, 3 fresh loads.

    ABX_IT_CDP_PORT=9350 ABX_IT_WEB_PORT=8871 ABX_IT_BASE=$TMPDIR/abx-it-a2 uv run --project abx python \
        evidence/issues/358-popup-calendar/r1-coder/run_check.py . evidence/issues/358-popup-calendar/rvf1-verifier/check_r358_1.py:check

Each load, both refs of a day are tried, so the recipe's "Click the button's ref" and "A click on that day can still
print ok while the page ignores it" are tested for the gridcell ref too:
1. open, click the field, `snapshot --find "December 17th"`: the gridcell line and the button line of the past day.
2. click December 17th's gridcell ref, then its button ref: what abx prints, and what the page took.
3. Next month by a fresh snapshot's ref, `snapshot --find "February 15"` (the recipe's command, printed verbatim).
4. click February 15th's gridcell ref: what abx prints, and what the page took.
5. click February 15th's button ref, then `--find "February 18"` and its button ref; read the field back.
"""
import re

FIELD = "Check-in – Check-out"
D17 = "Not available Thursday, December 17th, 2026"
D15, D18 = "Choose Monday, February 15th, 2027", "Choose Thursday, February 18th, 2027"


def page(out):
    m = re.search(r"checkin=(\S*) checkout=(\S*)\s+clicks=(\S*) views=(\S*) end", out)
    return list(m.groups()) if m else [None] * 4


def named(out, name):
    return [l for l in out.splitlines() if f'"{name}"' in l]


def check(t):
    runs = []
    for i in range(3):
        o = t.abx("open", f"{t.BASE}/calendar.html?tag=rvf1ver{i}")
        s0 = t.abx("snapshot")
        cf = t.abx("click", t.ref(s0.out, "textbox", FIELD) or "e0")
        f17 = t.abx("snapshot", "--find", "December 17th")
        g17 = t.abx("click", t.ref(f17.out, "gridcell", D17) or "e0")
        p_g17 = page(t.abx("text").out)
        b17 = t.abx("click", t.ref(f17.out, "button", D17) or "e0")
        p_b17 = page(t.abx("text").out)
        s1 = t.abx("snapshot")
        nx = t.abx("click", t.ref(s1.out, "button", "Next month") or "e0")
        f15 = t.abx("snapshot", "--find", "February 15")
        g15 = t.abx("click", t.ref(f15.out, "gridcell", D15) or "e0")
        p_g15 = page(t.abx("text").out)
        f15b = t.abx("snapshot", "--find", "February 15")
        b15 = t.abx("click", t.ref(f15b.out, "button", D15) or "e0")
        f18 = t.abx("snapshot", "--find", "February 18")
        b18 = t.abx("click", t.ref(f18.out, "button", D18) or "e0")
        fin = t.abx("snapshot")
        p_fin = page(t.abx("text").out)
        val = re.search(rf'^\s*- textbox "{FIELD}" = "(.*?)"', fin.out, re.M)
        runs.append({
            "exits": [c.code for c in (o, s0, cf, f17, g17, b17, s1, nx, f15, g15, f15b, b15, f18, b18, fin)],
            "d17": [l.strip() for l in named(f17.out, D17)],
            "g17": g17.out.strip().splitlines()[:1], "page_g17": p_g17[:3],
            "b17": b17.out.strip().splitlines()[:1], "page_b17": p_b17[:3],
            "find15": f15.out.rstrip().splitlines(),
            "g15": g15.out.strip().splitlines()[:1], "page_g15": p_g15[:3],
            "page_fin": p_fin[:3], "field": val and val[1],
        })
    for r in runs:
        print("RUN", r)
    t.check("rvf1 verifier R358-1: December 17th's gridcell line has no state mark and its button line carries "
            "`(disabled)`, 3 of 3",
            all(len(r["d17"]) == 2 and re.fullmatch(rf'- gridcell "{D17}" \[e\d+\]', r["d17"][0])
                and re.fullmatch(rf'- button "{D17}" \(disabled\) \[e\d+\]', r["d17"][1]) for r in runs),
            f"d17={[r['d17'] for r in runs]}", "#358 R358-1")
    t.check("rvf1 verifier R358-1: `snapshot --find \"February 15\"` lists the gridcell line, then the button line "
            "indented under it, 3 of 3",
            all(len(r["find15"]) >= 2 and re.fullmatch(rf'(\s*)- gridcell "{D15}" \[e\d+\]', r["find15"][-2])
                and re.fullmatch(rf'(\s*)- button "{D15}" \[e\d+\]', r["find15"][-1])
                and len(r["find15"][-1]) - len(r["find15"][-1].lstrip())
                > len(r["find15"][-2]) - len(r["find15"][-2].lstrip()) for r in runs),
            f"find15={[r['find15'] for r in runs]}", "#358 R358-1")
    t.check("rvf1 verifier R358-1: a click on December 17th (gridcell ref, then button ref) prints `ok` and the page "
            "takes no date, 3 of 3",
            all(r["g17"] == ["ok"] and r["b17"] == ["ok"] and r["page_g17"][:2] == ["", ""]
                and r["page_b17"][:2] == ["", ""] for r in runs),
            f"[gridcell click, page, button click, page]="
            f"{[(r['g17'], r['page_g17'], r['b17'], r['page_b17']) for r in runs]}", "#358 R358-1")
    t.check("INFO rvf1 verifier R358-1: what a click on February 15th's gridcell ref does (the recipe says to click "
            "the button's ref)", True,
            f"[gridcell click, page after]={[(r['g15'], r['page_g15']) for r in runs]}", "#358 R358-1",
            gating=False)
    t.check("rvf1 verifier R358-1: clicking the button refs picks 2027-02-15 to 2027-02-18 and the field reads back "
            "`Feb 15, 2027 – Feb 18, 2027`, every command exits 0, 3 of 3",
            all(r["exits"] == [0] * 15 and r["page_fin"][:2] == ["2027-02-15", "2027-02-18"]
                and r["field"] == "Feb 15, 2027 – Feb 18, 2027" for r in runs),
            f"[exits, page, field]={[(r['exits'], r['page_fin'], r['field']) for r in runs]}", "#358 R358-1")
