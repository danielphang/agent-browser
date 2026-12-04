# Issue #4: prove focus restore end to end

## Intent
**Goal:** show with raw output whether abx leaves the user's frontmost app replaced by the agent Chrome. The 3 front-app checks in `stealth-check/t_abx.py` that were NOT EXERCISED during the build (screen locked) now run and pass, the launch flicker that DECISIONS.md marked [UNTESTED] is measured, and the focus gaps found on the way are documented.
**Out of scope:** real websites, the agent Chrome on 9222.
**Tier:** small. No production code changed: round 2 added a between-command restore, round 3 removed it again, so `abx/abx/` is identical to `origin/main` (`r3-coder/code-vs-r1.txt`).

## What changed
- `stealth-check/t_abx.py` (tests commit b5ded93): one new non-gating INFO line that measures how long the test Chrome was frontmost during launch.
- `abx/tests/test_focus.py`: new unit test `test_late_popup_is_adopted_without_moving_focus`. A tab the page opens after a command returned is adopted by the next command, and no app is activated. It fails on the round-2 code (`r3-coder/red-new-test-on-r2-code.txt`).
- `DECISIONS.md`: launch flicker changed from [UNTESTED] to [TESTED #4] (about 0.4–0.5 s); new "Known gaps" entry for the `target=_blank` front time and the late-tab gap, and why abx does not take the front back.
- `REPORT.md`: "Not proven #1" (focus) rewritten with the evidence and both known gaps.
- `skills/browser/SKILL.md`, `README.md`: "never steals focus" / "never takes keyboard focus" replaced by "gives focus back after each command", plus one sentence about the late-tab gap (review RV1).

## Evidence (`evidence/issues/4-prove-focus-restore/`)
| check | result | evidence file |
|---|---|---|
| integration with screen unlocked (front = ghostty) | 44 PASS, 0 FAIL, exit 0 | `r1-coder/integration.txt` |
| launch: frontmost app restored after launch | PASS (same pid before and after) | `r1-coder/integration.txt` |
| focus: no focus steal during commands | PASS (484 samples, none stolen) | `r1-coder/integration/focus-samples.json` |
| focus: frontmost app restored after new-tab click | PASS | `r1-coder/integration.txt` |
| launch flicker (INFO) | 0.45 s span, restored 3.3 s before `abx open` returns | `r1-coder/integration.txt` |
| cold launch, lsappinfo before / +1 s / +3 s | ghostty each time; Chrome frontmost ~0.5 s right after start | `r1-coder/cold-launch.txt` |
| `target=_blank` click | Chrome in front ~2.4 s, restored before `abx` returns | `r1-verifier/front-intervals.txt` |
| late `window.open` after the command returned | Chrome stays in front until the user switches away (accepted gap, see below) | `r1-verifier/edge/edge.log` |
| round-3 integration | 41 PASS; the 3 front-app checks NOT EXERCISED (screen locked). Code is identical to the round-1 code that passed 44/44 | `r3-coder/integration.txt`, `r3-coder/code-vs-r1.txt` |
| unit suite (HEAD before rebase) | 110 passed | `rf1-verifier/pytest.txt` |
| unit suite on branch rebased onto main | 112 passed, exit 0 | `rebased-tests.txt` |
| tests changed only by additions (52 added / 0 removed in test_focus.py; t_abx.py +7 INFO) | pass | `r3-verifier/tests-diff.txt` |
| review findings RV1/RV2 fixed (docs, PR body) | pass | `rf1-verifier/docs.txt`, `rf1-verifier/pr-body.txt` |
| P1 (hand-off user pulled out of agent window) no longer reproduces | pass | `r3-verifier/repro-paths.txt` |
| gates for every verdict | see file | `gates.txt` |
| docs no longer overclaim | no "never steals focus" / "never takes" left | `rf1-coder/docs.txt` |

Red baseline: `r1-coder/red.txt` quotes the 3 NOT EXERCISED lines from the build run, when the screen was locked.

## Gates
Last verifier: `rf1-verifier` pass (r3-verifier pass-with-fixes, its should-fix R3V1 fixed in rf1). Last reviewer: `r2-review` pass (2 nits). Earlier fail gates (r1-verifier, r2-verifier, r1-review) were looped and fixed. All gate outputs: `gates.txt`.

## Unproven / not exercised
- The 3 front-app integration checks were exercised only in round 1 (unlocked, 44/44, two independent runs: `r1-coder/integration.txt`, `r1-verifier/integration.txt`). Later rounds ran with the screen locked (`r3-coder/integration.txt`, `r3-verifier/integration.txt`: NOT EXERCISED). The production code at HEAD is identical to round 1 (`r3-coder/code-vs-r1.txt`, `r3-verifier/tests-diff.txt`), so the round-1 proof applies.
- Integration was not re-run after the docs-only review-fix wave (`rf1-verifier/verdict.json`).
- Late popup opened between commands: a known, accepted gap, not covered by any gating integration check (follow-up issue filed).
- Popup opened during a non-act command (`wait`/`snapshot`) is never adopted: pre-existing, reproduced at code level (`r3-verifier/repro-paths.txt` P2), out of scope (follow-up issue filed).

## Deferred should-fix / nits
- r2-review R2V1 (nit): two dead `chrome.frontmost` stubs in `test_late_popup_is_adopted_without_moving_focus`; comments describe a scenario the test does not exercise.
- r2-review R2V2 (nit): DECISIONS.md "Known gaps" narrates PR-internal rounds ("Round 2 tried ... round 3 removed").
- rf1-verifier RF1V1 (nit): REPORT.md build table still says 109 unit tests.
- rf1-verifier RF1V2 (nit): DECISIONS.md:50 still opens with "abx never steals focus provided it ...".
No should-fix finding is open.

## Decisions made without you
- **Late-popup gap accepted, not fixed.** Round 2 re-activated the app recorded when the previous command ended. The round-2 verifier showed that this pulls the user out of the agent window when they went there on purpose (exit-3 login hand-off, `r2-verifier/repro-paths.txt` P1), and abx cannot tell that apart from a stale record. Round 3 reverted it: abx moves focus only inside the command that caused the change. Recorded in `DECISIONS.md` "Known gaps" and `REPORT.md` "Not proven #1".
- The flicker measurement is non-gating (INFO), so a slow machine cannot turn it into a flaky failure.
- Known and measured, not changed: a `target=_blank` click brings Chrome forward for about 2.4 s (Chrome does this itself) before abx restores the app.
- Merged by the burn-down gatekeeper under the burn-down merge rule (last verifier and reviewer gates pass, only nits open, tests changed only by additions).
- Follow-up issues deduplicated: the six proposed issues collapse to three (late-popup focus, integration check for a late popup, popup during a non-act command not adopted).

