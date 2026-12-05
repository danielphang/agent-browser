Closes #15

Relative evidence paths are under `evidence/issues/15-tells-status/`.

## Intent
Every TELLS.md row that a **gating** check in `stealth-check/t_abx.py` covers now says TESTED and quotes the exact check name. Rows that t_abx.py does not gate on stay TODO, with a note on what does exist (an INFO line, a unit test). Docs-only: no code or test changed. Full intent: `evidence/issues/15-tells-status/INTENT.md`.

## Changed rows (proof)
Generated from origin/main vs this branch (`r1-coder/row-map.txt`). Every quoted name in a TESTED row is in `ALL_CHECKS` and is a `PASS` line in the latest full integration run, `evidence/issues/19-named-profiles/r2-verifier/integration.txt`. That run used the current t_abx.py/www, which have not changed since #16 (`r1-coder/provenance.txt`). **That run as a whole exits 1** (`SUMMARY: 49 PASS, 3 FAIL, 35 INFO; exit 1`): the 3 FAILs are focus checks that were NOT EXERCISED because the screen was locked (frontmost=loginwindow), none of them cited by TELLS.md (`r2-review/cited-run-and-pr-body.txt`). Every cited name PASSes, but there is no fully passing integration run behind this PR. The checker script: `r1-coder/check_names.py`, output: `r1-coder/check-names.txt` (29 names, 0 missing, exit 0).

| row | old status | new status | t_abx.py checks |
|---|---|---|---|
| A1 | TESTED | TESTED | probe: webdriver false everywhere; launch: exact Chrome flags |
| A5 | TESTED | TESTED | — |
| A6 | TODO | TESTED (mitigation) | launch: exact Chrome flags |
| A11 | TESTED locally (`evidence/issues/16-local-probes/r1-coder/integration.txt`) | TESTED locally (`evidence/issues/16-local-probes/r1-coder/integration.txt`) | probe: iframe and worker agree with the main frame (A11) |
| B1 | TESTED (patchright 0/7, agent-browser 6/9) | TESTED (patchright 0/7, agent-browser 6/9) | probe: no cdpNow/cdpEver |
| B2 | TESTED | TESTED | probe: no automation globals |
| B3 | TESTED locally (`evidence/issues/16-local-probes/r1-coder/integration.txt`) | TESTED locally (`evidence/issues/16-local-probes/r1-coder/integration.txt`) | probe: no foreign stack frames in hooked DOM APIs (B3) |
| B5 | TESTED (0 hidden/unfocused inputs in all 5 layouts — but see B6) | TESTED (0 hidden/unfocused inputs in all 5 layouts — but see B6) | probe: no input while hidden/unfocused (B5) |
| B6 | TODO (observed in harness: tab-bg & tab-front both focused) | TODO (observed in harness: tab-bg & tab-front both focused; t_abx.py prints per-command focus/blur as INFO "B6 focus/blur during …", not gating) | — |
| C1 | TESTED (zendriver `.click()` fails) | TESTED (zendriver `.click()` fails) | probe: no untrusted input |
| C2 | TODO | TESTED (teleport); linear: unit only | click: >=10 mousemoves before the click; probe: every mousedown preceded by >=10 moves, buttons==1 |
| C3 | TODO | TODO (harness logs, does not gate) | click: offset from centre (C3) |
| C4 | TODO | TESTED | click: mousedown buttons==1, mouseup buttons==0, hold>=30ms |
| C5 | TESTED (fill=0 keys, type=5) | TESTED (fill=0 keys, type=5) | type: value and keydowns == chars typed |
| C6 | TODO | TESTED | type: key timing sd > 5 ms (dwell, flight) |
| C7 | TODO | TESTED | scroll command: wheel steps; probe: no scroll without wheel (C7/C11) |
| C9 | TODO | TODO (unit only) | — |
| C10 | TODO | TESTED | probe: never a mousemove at (0,0) (C10) |
| C11 | TODO | TESTED | scroll container: inner button clicked via wheel; far target: page wheel-scrolled then clicked; probe: no scroll without wheel (C7/C11) |
| C12 | TODO | TESTED | type: field clicked before typing (no programmatic focus) |
| C13 | TODO (fix in coder r2) | TODO (unit only) | — |
| C14 | TODO (fix in coder r2) | TODO (no size check) | screenshot |
| D7 | TODO | TESTED (handoff + backoff) | challenge: block page -> exit 3 + handoff message; challenge: multiplier bumped + screenshot |
| D9 | TODO | TESTED | snapshot: display:none honeypot not listed; honeypot: opacity-0 link refused; honeypot: off-screen input refused; honeypot: covered button refused |
| `beh.nav.honeypot` (coverage table) | **new, important** — abx must refuse hidden targets | TESTED (abx refuses hidden/covered targets) | |
| `beh.input.none`, `beh.pointer.teleport`, `beh.pointer.linear` (coverage table) | **C9/C10 found in patchright source** | C2 (teleport), C10 TESTED; C9 and linearity unit-only | |
| `beh.click.centred` (coverage table) | TODO | TODO (logged, not gated) | |
| `beh.key.uniform`, `beh.key.injected` (coverage table) | C5 TESTED, C6 TODO (dwell too) | TESTED (C6: dwell and flight) | |
| scroll `wheel_vs_programmatic_ratio` (coverage table) | **C11 found in patchright source** | TESTED | |

## Differences from the issue text
- **C3, C13, C14 are not tested by t_abx.py**, although the issue says they are. C3 is printed as INFO with `gating=False` (t_abx.py:447). C13 has only a unit test (`test_focus.py::test_left_modifiers_carry_location_1`). C14's "screenshot" check only confirms that a PNG is written. All three stay TODO and are proposed as follow-up issues, along with C9 and B6.
- Three quoted names already on main matched no check: A11 and B3 (short forms of the real names) and A5 (a probe value). They are corrected here. Baseline: `r1-coder/check-names-before.txt`.

## Checks
| check | result | evidence |
|---|---|---|
| quoted names exist and PASS | pass | `r1-coder/check-names.txt` |
| unit suite (191 passed) | pass | `r1-coder/unit.txt` |
| no test changed | pass | `r1-coder/test-diff.txt` |
| fresh integration run on this branch | not-exercised (docs-only; not lane A) | — |

## Review rounds and gates
| round | result | evidence |
|---|---|---|
| r1 coder | pass | `r1-coder/gate.txt` |
| r1 verifier | pass (nit V1: cited run exits 1, not disclosed) | `r1-verifier/gate.txt` |
| r1 review | fail: R1 should-fix, the C14 row said "clicks go by ref", which is false (`click x,y` takes a point) | `r1-review/gate.txt`, `r1-review/c14-point-click.txt` |
| rf1 coder | pass: C14 clause replaced in 9c1bf54 | `rf1-coder/gate.txt` |
| rf1 verifier | pass | `rf1-verifier/gate.txt` |
| r2 review | fail: R2-1 should-fix, this report was missing and the PR body did not disclose the run's exit 1 | `r2-review/gate.txt` |
| rf2 coder | see `rf2-coder/gate.txt`: adds this REPORT.md and regenerates the PR body from it | `rf2-coder/gate.txt` |

Open nit, not fixed here: R2-2 (A1 row names `bin/agent-chrome`, which does not exist; abx launches Chrome from `chrome.py`), `r2-review/verdict.json`.

## Decisions made without you
- A6 is marked "TESTED (mitigation)". "launch: exact Chrome flags" proves abx does not pass the flag, but the bar itself is not screenshotted.
- D7 is marked "TESTED (handoff + backoff)". The reload count is not checked.
- C2 is TESTED for teleport only. Path linearity is covered by unit tests only.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU

