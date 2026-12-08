# #273: `wait --text` finds text copied from `snapshot` across no-break spaces, line breaks and table cells

Closes #273. Round 1 (coder). The verifier, reviewer and gatekeeper rounds add their sections below.

## What changed

- `abx/abx/cli.py` `cmd_wait`: the match expression collapses whitespace runs on both sides. The page text is
  collapsed in the isolated world with `.replace(/\s+/g, ' ')`. The wanted string is collapsed in Python with
  `' '.join(text.split())`, the way `snapshot` prints names. The page and each listed frame use the same expression,
  so frames get the fix too. `abx text` output is unchanged.
- `skills/browser/SKILL.md` (the `wait` line), `DESIGN-abx.md`, `README.md` ("Development": the unit suite needs
  `node`), `DECISIONS.md` (#273 entry).
- Tests (commit `67ce3d98`, added lines only): `abx/tests/test_wait_text.py` drives `cmd_wait` through a fake Chrome
  that runs each expression abx sends in node, on spaces.html's real innerText. `stealth-check/www/spaces.html` and
  one new t_abx.py check (`ALL_CHECKS[176]`) cover the same strings in real Chrome.
- No new CDP method, no new tell: the expression still runs through `Runtime.evaluate` in the abx isolated world.

## Proof

- Bug reproduced on main's code (`r1-coder/repro-main.txt`). `snapshot` prints `heading "Tee times Monday"`,
  `StaticText "Price: $45 · 4 spots"` and `button "Book now"`. `wait --text` on each, and on `7:05 AM $45`, exits 1
  after 3 s. `abx text` shows the raw page text, `Price:\xa0$45` and `7:05 AM\t$45`.
- Same script on the branch (`r1-coder/repro-branch.txt`): every one of those exits 0 in 0.12 s. The strings copied
  from `abx text` still exit 0, and `Price: $46` still times out.
- Unit: `test_wait_text.py` is red on the tests commit with main's code, with 6 failed and 6 passed
  (`r1-coder/red.txt`). The 6 failures are the snapshot strings and `Book  \n now`, all timeouts. The 6 that pass
  are the raw-copied strings and the three strings that are not on the page. The full suite on the branch: 701 passed
  (`r1-coder/unit.txt`).
- Integration: t_abx.py prints `SUMMARY: 176 PASS, 0 FAIL, 5 not exercised; exit 0`. The new #273 check passes with
  waits of 0.12 to 0.13 s (`r1-coder/integration.txt`, line 130). The screen was locked, so the 5 focus checks are
  not exercised (`r1-coder/screen-state.txt`). The diff touches no launch or focus code.

## Decisions made without you

- Unit tests may run page JS in node. Reason: the bug is about what JS's `\s` matches, and a Python model of it
  would only test itself. The unit suite now needs `node` on PATH. GitHub's ubuntu-latest image has it; locally it
  comes from fnm. Recorded in DECISIONS.md.
- Accepted edges, recorded in DECISIONS.md. Leading and trailing whitespace in the wanted string is dropped. Text now
  matches across a line or cell boundary. JS `\s` and Python `split()` disagree on U+FEFF, U+001C to U+001F and
  U+0085 (nit C1).

## Unproven / not-exercised

- Focus checks of the integration run: screen locked (`r1-coder/screen-state.txt`).
- The integration run used the code before the `cmd_wait` docstring was reworded. Nothing else changed afterwards,
  and the unit run is at the head.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks of the integration run (frontmost restored, no focus steal)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the branch head d9be25a5: 701 passed, exit 0 | pass | `r1-coder/unit.txt` |
| issue proof (unit): tests/test_wait_text.py is red on the tests commit 67ce3d98 with main's code (6 failed: the 5 snapshot strings and `Book  \n now` time out; 6 passed: raw-copied strings and the 3 not-on-page strings), 12 passed on the branch (unit.txt) | pass | `r1-coder/red.txt` |
| issue proof (real Chrome): on spaces.html, `wait --text` on each string copied from `snapshot` (`Tee times Monday`, `Price: $45 · 4 spots`, `Price: $45`, `Book now`) and the two cells joined (`7:05 AM $45`) exits 0 in 0.12 s; strings copied from `text` (U+00A0, tab) still exit 0; `Price: $46` still times out (exit 1) | pass | `r1-coder/repro-branch.txt` |
| main-vs-branch regression run: the same script and page on main's code (ce6ca774): the 5 snapshot strings each time out after 3 s, exit 1; the text-copied strings exit 0 and `Price: $46` times out on both. No case does better on main (branch run: repro-branch.txt) | pass | `r1-coder/repro-main.txt` |
| integration run t_abx.py on the branch (code equal to d9be25a5 apart from the cmd_wait docstring wording, tightened after the run): SUMMARY 176 PASS, 0 FAIL, 5 not exercised, exit 0; the new #273 check PASS with waits of 0.12-0.13 s (line 130) | pass | `r1-coder/integration.txt` |
| tests-untouched: git diff 67ce3d98 d9be25a5 -- abx/tests stealth-check/t_abx.py is empty; the tests commit adds lines only (57 + 15 + 11, 0 removed) | pass | `r1-coder/tests-untouched.txt` |
| focus checks of the integration run (frontmost restored, no focus steal) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists the 5 focus checks as NOT-EXERCISED. The diff touches no launch or focus code. |
