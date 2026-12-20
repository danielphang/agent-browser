"""Finding C358-1: after Next month, the ref the earlier snapshot gave `Choose Monday, January 18th, 2027` still
clicks, on the button calendar.html rewrote for February, and abx prints ok. 3 fresh loads.

    ABX_IT_CDP_PORT=9353 ABX_IT_WEB_PORT=8885 ABX_IT_BASE=$TMPDIR/abx-it-358 uv run --project abx python \
        evidence/issues/358-popup-calendar/r1-coder/run_check.py . evidence/issues/358-popup-calendar/r1-coder/old_ref.py:old_ref

A FAIL line is the defect: the page took another date than the one the ref named in the snapshot."""
import re


def old_ref(t):
    runs = []
    for i in range(3):
        o = t.abx("open", f"{t.BASE}/calendar.html?tag=oldref{i}")
        s = t.abx("snapshot")
        f = t.abx("click", t.ref(s.out, "textbox", "Check-in – Check-out") or "e0")
        s1 = t.abx("snapshot")
        old = t.ref(s1.out, "button", "Choose Monday, January 18th, 2027")
        n = t.abx("click", t.ref(s1.out, "button", "Next month") or "e0")
        c = t.abx("click", old or "e0")
        x = t.abx("text")
        m = re.search(r"checkin=(\S*) checkout=(\S*)\s+clicks=(\S*)", x.out)
        runs.append({"exits": [r.code for r in (o, s, f, s1, n, c, x)], "old ref": old, "click": c.line1,
                     "page": m.groups() if m else None})
    t.check("old ref after Next: the ref of `Choose Monday, January 18th, 2027` from before Next picks 2027-01-18 or "
            "is refused", all(r["page"] and r["page"][0] in ("2027-01-18", "") for r in runs), f"runs={runs}",
            "#358 finding C358-1; #355")
