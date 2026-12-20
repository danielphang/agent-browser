# #228 `type` reports nothing typed when its keys into a mention chip change no text

## What changed

`abx type` exits 1 with `nothing typed (focus is on a part of the field that takes no text)` when its click leaves the
caret in a `contenteditable=false` part of an editor, such as a mention chip, and the keys it sends leave the editor's
text unchanged. Main printed `ok` there. A page that inserts the keys itself changes the text, and `type` prints `ok`
there, as main does.

The code change is a new page question, `CHIP_CARET_JS` (`abx/abx/page.py`), and three lines in `cmd_type`
(`abx/abx/cli.py`). After the end chord or the clear, every `type` asks the page for the focused editor's text, which
the page returns only when the caret sits in such a part. `type` then sends the keys. With the caret in such a part, it
asks again and refuses when the text reads the same. Each `type` thus asks the page one isolated-world question more
than main (a `DOM.resolveNode` and a `Runtime.callFunctionOn`), and two more with the caret in such a part
(`rvf1-coder/calls.txt`, rerun by the verifier in `rvf1-verifier/calls.txt`). No CDP method is added, and `type` sends
the same input as main. `skills/browser/SKILL.md` and `DESIGN-abx.md` describe the error, and `DECISIONS.md` records
the choices made without the user.

## Rounds

- **r1** refused before any key once the caret sat in a chip. The r1 verifier built an editor that inserts each
  printable key itself from keydown (V228-1, `r1-verifier/www/hunt.html`, `f=keyins`). With the caret in its chip,
  main typed ` yo` in 10 of 10 loads, and r1 refused in 10 of 10 (blocking). It also found that SKILL.md's advice to
  run the same `type` again loops on an editor whose chip covers the band a click lands in (V228-2, should-fix).
- **rf1** sends the keys and judges the editor's text after them. SKILL.md now says to run the same `type` once more,
  and after a second refusal to stop and report it. The r2 verifier passed both fixes and ruled the five changed
  `t_abx.py` lines.
- **r1 review** found the PR body's claim of "the same calls as main" false (R1-228-1, should-fix). **rvf1** fixed the
  PR body and REPORT.md, and its verifier reran the call count at the branch and at main.
- **r2 review** read the final diff and passed it with two nits (below).

## Cause

`r1-coder/repro/repro.py` runs `abx type <Chip> " yo"` ten times on the issue's Chip field (`Hi there ` and an `@Bob`
chip). The page logs where the selection sits at each mouse, key and input event. On main, 3 of 10 runs printed `ok`
with the field unchanged. In each of the 3, the press landed on the chip and Chrome put the caret inside the chip's
text (`#text("@Bob")@2 in span[ne]`). `Meta+ArrowDown` left the caret there, and the keys reached the editor with no
`input` event. In the other 7 runs the caret sat in `Hi there ` after the press, and ` yo` landed at the end
(`r1-coder/main-vs-branch.txt`).

For an editor inside an open shadow root, `document.getSelection()` reports `body@9`, the host's position. Only the
shadow root's `getSelection()` shows the caret (`r1-coder/repro/spike-main.jsonl`). A check on the document's
selection would miss every caret in a shadow-root editor's chip, so `CHIP_CARET_JS` asks the editor's root node.

## Proof

The r2 verifier ran the same hunt script, ports and fixture against main af9ed17a and the branch at e625306f, whose
code, tests and docs are the final head's (`r2-review/code-since-integration.txt`): 14 editor shapes, 68 runs per side
(`r2-verifier/tally.txt`).

| run | main af9ed17a | branch e625306f |
|---|---|---|
| issue's Chip field, 10 loads | `ok` with the field unchanged 7, appended 3 | appended 6, refused after the keys with the field unchanged 4 |
| Mid, Lead, Clear, Clearempty (5 each), Slate, Textin (3 each) | `ok` with the field unchanged in all 26 | refused after the keys in all 26 |
| Keyins (10), Keyraf, Keyrafx (5 each): the page inserts the keys itself | appended 20 of 20 | appended 20 of 20 |
| Allsel, Frame, Inner, Norm, 3 each | appended 12 of 12 | appended 12 of 12 |
| check 266: Reply and Shadow reply, 3 loads | `ok`, text unchanged (`r1-coder/red.txt`) | exit 1 after the page saw ` thanks`, text unchanged, 3 of 3 (`r2-verifier/integration.txt`) |
| check 267: Note and Shadow note, 3 loads | ` tomorrow` appended (`r1-coder/red.txt`) | ` tomorrow` appended, 3 of 3 (`r2-verifier/integration.txt`) |
| check 268: Chip, 6 loads | 3 of 6 `ok` with the field unchanged (`r1-coder/red.txt`) | never `ok` with the field unchanged; 6 of 6 appended in this run (`r2-verifier/integration.txt`) |
| check 269: Keys, 3 loads | not run on main (the Keyins row above) | `ok`, ` thanks` appended, 3 of 3 (`r2-verifier/integration.txt`) |

Main printed `ok` with nothing typed in 33 of 68 runs, and the branch in none. The branch does at least as well as
main on every shape. With the rf1 tests at r1's code, the two new unit cases for an unchanged chip editor fail with
`DID NOT RAISE`, and checks 266, 268 and 269 fail (`rf1-coder/red/`).

The integration run at e625306f had 266 PASS, 1 FAIL and 12 not exercised. The FAIL is the #34 wait-popup check,
which the diff does not touch; it passed 3 of 3 on repeat (`r2-verifier/flake34-repeats.txt`), so it counts as a
flake under the workflow's rule. After `git merge origin/main` (already up to date at af9ed17a), the full unit suite
passed, 1037 tests (`rebased-tests.txt`).

## Test changes

The tests commit `9d3947b0` adds `stealth-check/www/chip.html` and checks 266 to 268. Later commits add check 269,
the Keys field, two unit tests, one `FakeCDP` line in `abx/tests/test_type.py` and two `FakeChrome` lines in
`abx/tests/test_frames.py`. Five lines of `stealth-check/t_abx.py` change: the texts of checks 266 and 268 and the two
assertions that expected no key on a refusal. The r2 verifier ruled them accepted in `DECISIONS.md` ("Ruling: the
#228 rf1 coder's five changed lines"). The branch has no merge commit, and no test line changed after that ruling
(`rvf1-verifier/tests-diff.txt`, `r2-review/tests-diff.txt`).

## Decisions made without you

- **Send the keys into a chip, then compare the text.** This replaces r1's check before the keys. Only the editor's
  text after the keys tells a page that inserts them itself from chip.html's Reply, where Chrome inserts nothing. A
  refused `type` sends its keys into the chip, as main did.
- **Compare only with the caret in a `contenteditable=false` part.** Elsewhere, `type` behaves as on main. A page that
  drops the text with the caret in editable text, such as a cancelled `beforeinput`, still prints `ok`.
- **No second click.** `type` does not click elsewhere in the field after a refusal. SKILL.md says to run the same
  `type` once more, then stop and report it.
- **Gatekeeper.** Merged with two review nits open and the follow-up filed as #420 (below). Added a superseded note to
  `INTENT.md` for R2-228-2.

## Deferred

- **#420** (Follow-up to #228): on an editor whose chip covers the band a click lands in, `type` refuses every run
  (V228-2; Mid, Lead, Clear 5 of 5 in `r2-verifier/tally.txt`; check 266). Fixing it changes where the click lands,
  which needs a design note.
- **R2-228-1** (nit, carried in #420): rename `stuck` in `cmd_type` to `chip_text`.
- **R2-228-2** (nit): INTENT.md now carries a superseded note, and this report's tables include every round.

## Unproven or not exercised

- The 12 focus and frontmost checks of every integration run: the screen was locked (`r2-verifier/screen-state.txt`).
  The diff does not touch launch or focus code.
- Real chat and compose editors: no real site was used. The fixtures' chips are bare `contenteditable=false` spans.
- A page that replaces the editor element while the caret sits in its chip: the read after the keys was not exercised
  there.

## Gates

`gates.txt` holds `gate.py` for every round. The tables below come from `scripts/report.py`.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 1d057c9d (tests commit 9d3947b0 + the fix): 1034 passed, exit 0 | pass | `r1-coder/unit.txt` |
| integration t_abx.py on lane A ports (CDP 9344, web 8785) at 1d057c9d, screen locked: 266 PASS, 0 FAIL, 12 not exercised, exit 0 | pass | `r1-coder/integration.txt` |
| focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised | not-exercised | screen locked: r1-coder/screen-state.txt shows com.apple.loginwindow frontmost, and integration.txt lists 12 NOT-EXERCISED lines |
| issue proof, integration checks 266-268 (#228) in the full run: Reply and Shadow reply exit 1 `nothing typed (focus is on a part of the field that takes no text)` with no key and the text unchanged, 3 of 3; Note and Shadow note append ` tomorrow`, 3 of 3; Chip appends ` yo` in 2 of 6 loads and refuses with no key in 4, never `ok` with the field unchanged. The same three checks run alone also pass (Chip 3 appended, 3 refused) | pass | `r1-coder/integration.txt` |
| main vs branch, the same CLI reproduction on the issue's Chip field, 10 runs each (repro/repro.py): main 7 appended and 3 `ok` with the field unchanged, each of the 3 with the caret inside the chip after the press; branch 6 appended, 4 refused with no key, 0 `ok` unchanged, each refusal with the caret inside the chip | pass | `r1-coder/main-vs-branch.txt` |
| red: at the tests commit 9d3947b0 (main's code) checks 266 and 268 fail with main's output (exit 0 `ok`, keys sent, field unchanged; Chip unchanged in 3 of 6) and 267 passes, as it should on main | pass | `r1-coder/red.txt` |
| tests-untouched: git diff 9d3947b0 -- abx/tests stealth-check/t_abx.py at 1d057c9d is empty; the tests commit adds 60 lines to t_abx.py and the fixture chip.html and removes or changes no test line; no merge commits | pass | `r1-coder/tests-diff.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost, prerender): 12 not exercised"], "blocking": 1, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at a94c9a95: 1034 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at a94c9a95, lane ports CDP 9345 / web 8786, screen locked (screen-state.txt, loadavg.txt): 266 PASS, 0 FAIL, 12 not exercised, exit 0; checks 266-268 (#228) PASS | pass | `r1-verifier/integration.txt` |
| focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost, prerender): 12 not exercised | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow frontmost; integration.txt lists 12 NOT-EXERCISED lines |
| tests-untouched: the tests commit 9d3947b0 adds 60 lines to t_abx.py and chip.html and removes or changes no test line; git log -p --first-parent --no-merges 9d3947b0..HEAD on abx/tests, t_abx.py and chip.html is empty; no merge commits | pass | `r1-verifier/tests-diff.txt` |
| issue proof on the issue's Chip field, 10 fresh loads with the branch's abx (hunt.py, own fixture copy www/hunt.html?f=chip): 0 runs exit 0 with the field unchanged; 8 appended ` yo` with the caret in editable text, 2 refused `nothing typed (focus is on a part of the field that takes no text)` with no keydown and the caret in the chip. Integration check 268 adds 6 loads (4 appended, 2 refused) [tally.txt is built by tally.py from hunt-main.jsonl and hunt-branch.jsonl; main tree per main-tree.txt] | pass | `r1-verifier/tally.txt` |
| main vs branch, same reproduction on the issue's Chip field, 10 loads each, same port and fixture: main af9ed17a printed ok with the field unchanged in 2 of 10 (both with the caret in the chip after the press), the branch in 0 of 10; the branch appended in 8 of 10 like main [tally.txt is built by tally.py from hunt-main.jsonl and hunt-branch.jsonl; main tree per main-tree.txt] | pass | `r1-verifier/tally.txt` |

Findings:
- **V228-1** (blocking) Severity (a): main does better than the branch on the same reproduction. On an editor that inserts printable keys itself from keydown (www/hunt.html?f=keyins: chip.html's Reply plus a keydown handler that appends the key to the editor), main typed ` yo` in 10 of 10 loads, because the page takes the keys although the DOM caret sits in the chip. The branch refuses in 10 of 10 with no key sent, since the check judges only where the DOM caret sits, before any key. The page shape is verifier-built; the reviewer and orchestrator should judge how common it is (editors that normalise the caret on selectionchange, the norm field, type fine on both; a textInput-driven editor and a slate-shaped void editor get nothing on main either). — tally.txt rows keyins main/branch; hunt-main.jsonl + hunt2-main.jsonl (f=keyins: exit 0, text `Hi @Robert Johnson-Smith yo`, keydowns logged with the caret in span[ne]); hunt-branch.jsonl + hunt2-branch.jsonl (f=keyins: exit 1 `nothing typed (focus is on a part of the field that takes no text)`, no keydown, text unchanged); fixture www/hunt.html
- **V228-2** (should-fix) SKILL.md tells the agent to run the same `type` again after `(focus is on a part of the field that takes no text)`. On an editor whose chip spans the band the click lands in, every retry refuses: Mid (chip mid-text) 5 of 5, Lead (chip first) 5 of 5, Clear (--clear) 5 of 5, plus Reply and Shadow reply in integration check 266. An agent following SKILL.md retries without end and is not told what the repeated refusal means. Main printed ok with nothing typed on all of these, so the branch is not worse; the gap is the instruction. — tally.txt rows mid, lead, clear (branch: refused, caret in [ne] part; main: ok-unchanged); hunt-branch-run.txt; integration.txt line 178

### rf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised", "tests diff since the tests commit 9d3947b0 (no merge commits): rf1 adds check 269, the Keys fixture field, two unit tests, one FakeCDP line and two test_frames.py FakeChrome lines; it changes five lines of stealth-check/t_abx.py (ALL_CHECKS[266] and [268] texts, the two assertions that expected no key on a refusal), listed for the r2 verifier's ruling in DECISIONS.md under #228 rf1 coder"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 14b4cbf1: 1037 passed, exit 0 | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at 14b4cbf1 on lane ports (CDP 9344, web 8785), screen locked: 267 PASS, 0 FAIL, 12 not exercised, exit 0 | pass | `rf1-coder/integration.txt` |
| focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 12 not exercised | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow frontmost, and integration.txt lists 12 NOT-EXERCISED lines |
| issue proof, integration checks 266-269 (#228) in the full run: Reply and Shadow reply exit 1 `nothing typed (focus is on a part of the field that takes no text)` after the page saw ` thanks`, text unchanged, 3 of 3; Note and Shadow note append ` tomorrow`, 3 of 3; Keys (the page inserts keys itself) prints ok and reads `Hi @Robert Johnson-Smith thanks`, 3 of 3; Chip appends ` yo` in 3 of 6 loads and refuses after the keys with the field unchanged in 3, never ok with the field unchanged | pass | `rf1-coder/integration.txt` |
| main vs branch on the r1 verifier's hunt page (r1-verifier/hunt.py, www/hunt.html), 11 editor shapes, 52 runs per side, same ports and fixture: main af9ed17a printed ok with nothing typed in 29 runs (Chip 4 of 10; Mid, Lead, Clear, Slate, Textin 5 of 5 each), the branch in 0, refusing after the keys in 28 (Chip 3 of 10; the five shapes 5 of 5 each); on Keyins (V228-1) both appended 5 of 5; Allsel, Inner, Norm, Frame both appended 12 of 12 [tally.py is r1-verifier/tally.py plus a `refused after keys` class] | pass | `rf1-coder/hunt/tally.txt` |
| red: the rf1 tests at r1's code (216418a0 code + tests commit 952ec866 uncommitted then): the two unit cases for an unchanged chip editor fail with DID NOT RAISE (1035 passed); checks 266 and 268 fail (r1 sent no key before the refusal) and 269 fails (r1 refused Keys); 267 passes | pass | `rf1-coder/red/integration-red.txt` |
| tests diff since the tests commit 9d3947b0 (no merge commits): rf1 adds check 269, the Keys fixture field, two unit tests, one FakeCDP line and two test_frames.py FakeChrome lines; it changes five lines of stealth-check/t_abx.py (ALL_CHECKS[266] and [268] texts, the two assertions that expected no key on a refusal), listed for the r2 verifier's ruling in DECISIONS.md under #228 rf1 coder | not-exercised | five changed test lines await the round's verifier ruling (the coder does not rule): tests-diff.txt lists them; DECISIONS.md #228 rf1 coder, Test files |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the prerender check: 12 not exercised"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at e625306f (cd abx && uv run pytest -q): 1037 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at e625306f, lane ports CDP 9347 / web 8775, screen locked (screen-state.txt, loadavg.txt { 4.88 4.03 4.13 }): 266 PASS, 1 FAIL, 12 not exercised, exit 1. #228 checks 266-269 PASS (lines 179-182). The one FAIL is the #34 wait-popup check (line 208), which the diff does not touch; repeated 3 times with run_check.py check_wait_popup on the same ports it failed 0 of 3, so by SKILL.md it is a flake, commented on #340, not a finding. An earlier run on web port 8789 stopped at check_leave_loading with `Address already in use`: its +8 port 8797 is held by a 14-day-old scratch server of another lane (integration-portclash.txt; 220 PASS, 0 FAIL before the stop, #228 checks included); the port-range guard gap is #378 | pass | `r2-verifier/integration.txt` |
| focus and frontmost checks of the integration run (launch frontmost restore, focus steal, 8 new-tab focus restores, abx tabs frontmost) and the prerender check: 12 not exercised | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow frontmost; integration.txt lists 12 NOT-EXERCISED lines |
| tests-untouched: no merge commits after tests commit 9d3947b0; git log -p --first-parent --no-merges 9d3947b0..HEAD on abx/tests, t_abx.py and chip.html adds lines and changes five t_abx.py lines (ALL_CHECKS[266] and [268] texts, the two no-key assertions). The r2 verifier rules them accepted in DECISIONS.md ("Ruling: the #228 rf1 coder's five changed lines"): each assertion stays an exact match on exit 1, the error line, the keys the page saw and the unchanged field | pass | `r2-verifier/tests-diff.txt` |
| issue proof on the issue's Chip field at e625306f: hunt (www/hunt.html?f=chip, 10 fresh loads) 6 appended ` yo`, 4 refused `nothing typed (focus is on a part of the field that takes no text)` after the keys with the field unchanged, 0 printed ok with the field unchanged; integration check 268, 6 of 6 loads appended. Reply and Shadow reply refuse 3 of 3 with the field unchanged (check 266) | pass | `r2-verifier/tally.txt` |
| V228-1 re-check (keyins: an editor that inserts printable keys itself from keydown, caret in the chip): main af9ed17a 10 of 10 appended, branch 10 of 10 appended (it refused 10 of 10 at r1). Integration check 269 (Keys on chip.html) PASS 3 of 3 | pass | `r2-verifier/tally.txt` |
| main vs branch regression run, same script, ports and fixture (hunt.py, 68 runs per side, 14 editor shapes): the branch does at least as well as main on every shape. Main printed ok with nothing typed in 33 runs (chip 7 of 10; mid, lead, clear, clearempty 5 of 5 each; slate, textin 3 of 3 each); the branch in 0, refusing after the keys in those shapes. Both append on keyins 10/10, keyraf 5/5, keyrafx 5/5 (the page inserts in the next animation frame, one key), allsel, inner, norm, frame 3/3 each | pass | `r2-verifier/tally.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 3e1c13ee (cd abx && uv run pytest -q) | pass | `r1-review/unit.txt` |
| tests-untouched since tests commit 9d3947b0: no merge commits; no code or test change after the r2 verifier's head e625306f; the only removed or changed test lines are the five t_abx.py lines the r2 verifier ruled accepted in DECISIONS.md ("Ruling: the #228 rf1 coder's five changed lines") | pass | `r1-review/tests-diff.txt` |

Findings:
- **R1-228-1** (should-fix) The PR body says "Everywhere else, the same calls as main." That is false. cli.py:746 asks CHIP_CARET_JS on every `type` (one DOM.resolveNode and one Runtime.callFunctionOn in the isolated world, after the chord and before the first key), including <input>, <textarea> and editors whose caret sits in editable text. Only the second read (cli.py:748) is limited to a caret in a chip. A user reading the merged PR to judge risk is told the common path is unchanged when it gains a page round trip between the chord and the first key. — r1-review/calls-plain-type.txt: a plain `type e7 hi` with the caret not in a chip makes 1 CHIP_CARET_JS call (12 Runtime.callFunctionOn in all) at HEAD; main has no such call

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code-fix", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at d4aff52f (cd abx && uv run pytest -q): 1037 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| tests-untouched: this wave changes only evidence/issues/228-chip-type-drop (REPORT.md and rvf1-coder/); no file under abx, stealth-check or skills and no DESIGN-abx.md, DECISIONS.md, README.md or TELLS.md line changes; the code under test is rf1's 14b4cbf1; no merge commits; the only test commits since 9d3947b0 are 952ec866 and 14b4cbf1, whose five changed t_abx.py lines the r2 verifier ruled accepted in DECISIONS.md | pass | `rvf1-coder/tests-diff.txt` |
| integration t_abx.py | not-exercised | this wave changes no code, test, fixture or doc (tests-diff.txt: git diff 14b4cbf1 HEAD -- abx stealth-check skills DESIGN-abx.md is empty); the code is the one rf1-coder/integration.txt and r2-verifier/integration.txt ran |

### rvf1-verifier — verifier (re-check after review fix wave 1) round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier (re-check after review fix wave 1)", "failed_checks": [], "not_exercised": ["integration t_abx.py"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1-228-1 fixed: the live PR #419 body no longer says 'the same calls as main' (0 matches); Blast Radius says every `type` asks one more isolated-world question (DOM.resolveNode + Runtime.callFunctionOn) after the chord or the clear and before the first key, and asks again after the keys with the caret in a contenteditable=false part. Body is 37 lines, draft=false. REPORT.md's What changed says the same. | pass | `rvf1-verifier/pr-body.txt` |
| the corrected numbers hold, rerun independently at HEAD 03fdb35a and main af9ed17a with each tree's own FakeCDP: plain type HEAD 1 CHIP_CARET_JS call, 12 Runtime.callFunctionOn, 12 DOM.resolveNode; main 0, 11, 11; caret in a chip HEAD 2, 13, 13. Matches the PR body and REPORT.md and cli.py:746/748 (the second read short-circuits on stuck is None). | pass | `rvf1-verifier/calls.txt` |
| full unit suite at 03fdb35a (cd abx && uv run pytest -q): 1037 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched since rf1's code 14b4cbf1: git diff 14b4cbf1 HEAD -- abx stealth-check skills DESIGN-abx.md TELLS.md README.md is empty; only evidence/ and DECISIONS.md (the r2 ruling) changed; no merge commits | pass | `rvf1-verifier/tests-diff.txt` |
| integration t_abx.py | not-exercised | this wave changes no browser behaviour: tests-diff.txt shows no change under abx, stealth-check or skills since 14b4cbf1, the code rf1-coder/integration.txt and r2-verifier/integration.txt ran |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD ef86c47b (cd abx && uv run pytest -q): 1037 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched since tests commit 9d3947b0: no merge commits, origin/main af9ed17a is an ancestor of HEAD; the only removed or changed test lines are the five t_abx.py lines (ALL_CHECKS[266] and [268] texts, two assertions) that DECISIONS.md:4635 rules accepted (r2 verifier) | pass | `r2-review/tests-diff.txt` |
| integration and the issue's proof hold at HEAD: no change under abx, stealth-check, skills, DESIGN-abx.md, TELLS.md or README.md since e625306f, where r2-verifier/integration.txt lines 179-182 show checks 266-269 PASS (Reply and Shadow reply refused after the page saw ` thanks` with the text unchanged; Keys typed; Chip never ok with the field unchanged); no added CDP call or method name and test_allowlist.py and TELLS.md untouched | pass | `r2-review/code-since-integration.txt` |
