"""#358 r1 verifier: calendar.html paths the t_abx.py checks (250-253) do not drive. 3 fresh loads each.

    ABX_IT_CDP_PORT=9351 ABX_IT_WEB_PORT=8881 ABX_IT_BASE=$TMPDIR/abx-it-358v uv run --project <root>/abx python \
        evidence/issues/358-popup-calendar/r1-coder/run_check.py <root> <this file>:paths

<root> is the worktree (branch) or a main tree with calendar.html copied in (main-vs-branch run).

- find_only: the SKILL.md recipe's literal steps, with no full snapshot after Next: click the field, Next by the
  ref of the snapshot after the click, then `snapshot --find "February 15"`, click it, `snapshot --find "February
  18"`, click it. The page must take 2027-02-15 / 2027-02-18 and the field must read back the range.
- prev: Next, Next, Previous, each by the ref of a fresh snapshot, then the two days: the page logs
  views=2026-12,2027-01:next,2027-02:next,2027-01:prev and takes the two dates.
- disabled: a click on the ref of `Not available Thursday, December 17th, 2026` (snapshot marks it (disabled)): what
  abx prints, and what the page took (expected: nothing; the click log shows disabled:2026-12-17).
- old_ref: the C358-1 reproduction: the ref of January 18th from before Next. A FAIL here is the known #355 case.
"""
import re

FIELD = "Check-in – Check-out"
D15, D18 = "Choose Monday, February 15th, 2027", "Choose Thursday, February 18th, 2027"


def page(out):
    m = re.search(r"checkin=(\S*) checkout=(\S*)\s+clicks=(\S*) views=(\S*) end", out)
    return list(m.groups()) if m else [None] * 4


def field_value(out):
    m = re.search(rf'^\s*- textbox "{FIELD}" = "(.*?)"(.*)$', out, re.M)
    return m and (m[1], m[2].strip())


def paths(t):
    find_only, prev, disabled, old = [], [], [], []
    for i in range(3):
        cmds = [t.abx("open", f"{t.BASE}/calendar.html?tag=vfind{i}")]
        cmds.append(t.abx("snapshot"))
        cmds.append(t.abx("click", t.ref(cmds[-1].out, "textbox", FIELD) or "e0"))
        cmds.append(t.abx("snapshot"))
        cmds.append(t.abx("click", t.ref(cmds[-1].out, "button", "Next month") or "e0"))
        f15 = t.abx("snapshot", "--find", "February 15")
        c15 = t.abx("click", t.ref(f15.out, "button", D15) or "e0")
        f18 = t.abx("snapshot", "--find", "February 18")
        c18 = t.abx("click", t.ref(f18.out, "button", D18) or "e0")
        x, a = t.abx("text"), t.abx("snapshot")
        cmds += [f15, c15, f18, c18, x, a]
        find_only.append({"exits": [c.code for c in cmds], "page": page(x.out), "field": field_value(a.out),
                          "find15": f15.out.strip().splitlines()[-3:], "find18": f18.out.strip().splitlines()[-3:]})
    t.check("verifier find_only: SKILL.md recipe with snapshot --find after Next (no full snapshot) picks "
            "2027-02-15/2027-02-18, the field reads back the range, 3 of 3",
            all(r["exits"] == [0] * 11 and r["page"][:2] == ["2027-02-15", "2027-02-18"]
                and r["field"] and r["field"][0] == "Feb 15, 2027 – Feb 18, 2027" for r in find_only),
            f"runs={find_only}", "#358 r1 verifier")

    for i in range(3):
        cmds = [t.abx("open", f"{t.BASE}/calendar.html?tag=vprev{i}")]
        cmds.append(t.abx("snapshot"))
        cmds.append(t.abx("click", t.ref(cmds[-1].out, "textbox", FIELD) or "e0"))
        for name in ("Next month", "Next month", "Previous month"):
            s = t.abx("snapshot")
            cmds += [s, t.abx("click", t.ref(s.out, "button", name) or "e0")]
        s = t.abx("snapshot")
        cmds += [s, t.abx("click", t.ref(s.out, "button", D15) or "e0"), t.abx("click", t.ref(s.out, "button", D18) or "e0")]
        x = t.abx("text")
        cmds.append(x)
        prev.append({"exits": [c.code for c in cmds], "page": page(x.out)})
    t.check("verifier prev: Next, Next, Previous by fresh refs, then Feb 15 and Feb 18: page takes the range and logs "
            "views=2026-12,2027-01:next,2027-02:next,2027-01:prev, 3 of 3",
            all(r["exits"] == [0] * 13 and r["page"] == ["2027-02-15", "2027-02-18",
                                                         "field,next,next,prev,day:2027-02-15,day:2027-02-18",
                                                         "2026-12,2027-01:next,2027-02:next,2027-01:prev"]
                for r in prev), f"runs={prev}", "#358 r1 verifier")

    for i in range(3):
        o = t.abx("open", f"{t.BASE}/calendar.html?tag=vdis{i}")
        s = t.abx("snapshot")
        f = t.abx("click", t.ref(s.out, "textbox", FIELD) or "e0")
        s1 = t.abx("snapshot")
        line = next((l.strip() for l in s1.out.splitlines() if "December 17th" in l), None)
        c = t.abx("click", t.ref(s1.out, "button", "Not available Thursday, December 17th, 2026") or "e0")
        x = t.abx("text")
        disabled.append({"exits": [r.code for r in (o, s, f, s1, c, x)], "snapshot line": line, "click": c.out.strip(),
                         "page": page(x.out)})
    t.check("verifier disabled: a click on the aria-disabled past day leaves checkin/checkout empty, the page logs "
            "disabled:2026-12-17 (records what abx prints), 3 of 3",
            all(r["page"][:3] == ["", "", "field,disabled:2026-12-17"] for r in disabled),
            f"runs={disabled}", "#358 r1 verifier")

    cells = []
    for i in range(3):
        cmds = [t.abx("open", f"{t.BASE}/calendar.html?tag=vcell{i}")]
        cmds.append(t.abx("snapshot"))
        cmds.append(t.abx("click", t.ref(cmds[-1].out, "textbox", FIELD) or "e0"))
        cmds.append(t.abx("snapshot"))
        cmds.append(t.abx("click", t.ref(cmds[-1].out, "button", "Next month") or "e0"))
        f15 = t.abx("snapshot", "--find", "February 15")
        c15 = t.abx("click", t.ref(f15.out, "gridcell", D15) or "e0")
        f18 = t.abx("snapshot", "--find", "February 18")
        c18 = t.abx("click", t.ref(f18.out, "gridcell", D18) or "e0")
        x = t.abx("text")
        cmds += [f15, c15, f18, c18, x]
        cells.append({"exits": [c.code for c in cmds], "page": page(x.out)[:3]})
    t.check("verifier gridcell: `snapshot --find` also lists a gridcell with the day's full name; clicking the gridcell "
            "refs of Feb 15 and Feb 18 picks the same range, 3 of 3",
            all(r["exits"] == [0] * 10 and r["page"] == ["2027-02-15", "2027-02-18",
                                                         "field,next,day:2027-02-15,day:2027-02-18"] for r in cells),
            f"runs={cells}", "#358 r1 verifier")

    for i in range(3):
        o = t.abx("open", f"{t.BASE}/calendar.html?tag=voldref{i}")
        s = t.abx("snapshot")
        f = t.abx("click", t.ref(s.out, "textbox", FIELD) or "e0")
        s1 = t.abx("snapshot")
        stale = t.ref(s1.out, "button", "Choose Monday, January 18th, 2027")
        n = t.abx("click", t.ref(s1.out, "button", "Next month") or "e0")
        c = t.abx("click", stale or "e0")
        x = t.abx("text")
        old.append({"exits": [r.code for r in (o, s, f, s1, n, c, x)], "old ref": stale, "click": c.line1,
                    "page": page(x.out)[:3]})
    t.check("verifier old_ref (C358-1, #355): the ref of January 18th from before Next picks 2027-01-18 or is refused",
            all(r["page"][0] in ("2027-01-18", "") for r in old), f"runs={old}", "#358 r1 verifier; #355")
