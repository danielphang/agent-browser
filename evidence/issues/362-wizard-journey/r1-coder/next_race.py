"""Measure: on wizard.html, does Next refuse taken@example.test when it is clicked right after typing it (inside the
500 ms the email check waits after Email loses focus), and when `press Tab` ran first? 2 fresh loads each.

    uv run --project abx python run_check.py <worktree> evidence/issues/362-wizard-journey/r1-coder/next_race.py:race"""


def race(t):
    for first_tab in (False, True):
        for i in range(2):
            t.abx("open", f"{t.BASE}/wizard.html?tag=race{int(first_tab)}{i}")
            s = t.abx("snapshot")
            t.abx("type", t.ref(s.out, "textbox", "Full name") or "e0", "Ada Lovelace")
            t.abx("select", t.ref(s.out, "combobox", "Country") or "e0", "Canada")
            t.abx("type", t.ref(s.out, "textbox", "Email") or "e0", "taken@example.test")
            if first_tab:
                t.abx("press", "Tab")
            n = t.abx("click", t.ref(s.out, "button", "Next") or "e0")
            after = t.abx("snapshot")
            heading = next((line.strip() for line in after.out.splitlines() if "- heading" in line), None)
            print(f"press Tab first={first_tab} load {i}: Next exit={n.code} heading after Next: {heading}; "
                  f"error text listed={'This email is already registered' in after.out}", flush=True)
