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
(`rvf1-coder/calls.txt`). No CDP method is added, and `type` sends the same input as main. `skills/browser/SKILL.md`
and `DESIGN-abx.md` describe the error, and `DECISIONS.md` records the choices made without the user.

## Fix wave rf1

Round r1 refused before any key once the caret sat in a chip. The r1 verifier built an editor that inserts each
printable key itself from keydown (V228-1, `r1-verifier/www/hunt.html`, `f=keyins`). With the caret in its chip, main
typed ` yo` in 10 of 10 loads, and r1 refused in 10 of 10. At r1's head the reproduction repeats it: main typed in 3
of 3 loads, and r1 refused in 3 of 3 with no keydown (`rf1-coder/repro/summary.txt`). rf1 sends the keys and judges
the editor's text after them.

The r1 verifier also found that SKILL.md's advice to run the same `type` again loops forever on an editor whose chip
covers the band a click lands in (V228-2). SKILL.md now says to run it once more, and after a second refusal to stop
and report it.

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

| run | main af9ed17a | branch 14b4cbf1 |
|---|---|---|
| r1 verifier's hunt page, 11 editor shapes, 52 runs per side (`rf1-coder/hunt/tally.txt`) | `ok` with nothing typed in 29 runs: Chip 4 of 10, and Mid, Lead, Clear, Slate and Textin 5 of 5 each | never `ok` with nothing typed; refused after the keys in 28 runs: Chip 3 of 10, and Mid, Lead, Clear, Slate and Textin 5 of 5 each |
| same page, the editor that inserts keys itself (Keyins), 5 runs | appended 5 of 5 | appended 5 of 5 |
| same page, Allsel, Inner, Norm and Frame, 12 runs | appended 12 of 12 | appended 12 of 12 |
| check 266: Reply and Shadow reply, 3 loads | `ok`, text unchanged (`r1-coder/red.txt`) | exit 1 after the page saw ` thanks`, text unchanged, 3 of 3 (`rf1-coder/integration.txt`) |
| check 267: Note and Shadow note, 3 loads | ` tomorrow` appended (`r1-coder/red.txt`) | ` tomorrow` appended, 3 of 3 (`rf1-coder/integration.txt`) |
| check 268: Chip, 6 loads | 3 of 6 `ok` with the field unchanged (`r1-coder/red.txt`) | 3 appended, 3 refused after the page saw ` yo` with the field unchanged (`rf1-coder/integration.txt`) |
| check 269: Keys, 3 loads | not run on main (the Keyins row above) | `ok`, ` thanks` appended, 3 of 3 (`rf1-coder/integration.txt`) |

With the rf1 tests at r1's code, the two new unit cases for an unchanged chip editor fail with `DID NOT RAISE`, and
checks 266, 268 and 269 fail: r1 sent no key and refused Keys (`rf1-coder/red/`). With the fix, the four chip checks
pass when run alone (`rf1-coder/green/integration-green.txt`) and in the full run.

The rf1 tests commit (`952ec866`) and a commit that teaches `test_frames.py`'s fake page the new question (`14b4cbf1`)
add lines, and five lines of `stealth-check/t_abx.py` change: the texts of checks 266 and 268 and the two assertions
that expected no key on a refusal (`rf1-coder/tests-diff.txt`). The verifier (r2) ruled the five lines accepted in
`DECISIONS.md` (`r2-verifier/tests-diff.txt`).

## Decisions made without you

- **Send the keys into a chip, then compare the text.** This replaces r1's check before the keys. Only the editor's
  text after the keys tells a page that inserts them itself from chip.html's Reply, where Chrome inserts nothing. A
  refused `type` sends its keys into the chip, as main did.
- **Compare only with the caret in a `contenteditable=false` part.** Elsewhere, `type` behaves as on main. A page that
  drops the text with the caret in editable text, such as a cancelled `beforeinput`, still prints `ok`.
- **No second click.** `type` does not click elsewhere in the field after a refusal. SKILL.md says to run the same
  `type` once more, then stop and report it. A follow-up issue is proposed for editors whose chip covers the click
  band.

## Unproven or not exercised

- The 12 focus and frontmost checks of the integration run: the screen was locked (`rf1-coder/screen-state.txt`).
- Real chat and compose editors: no real site was used. The fixtures' chips are bare `contenteditable=false` spans.
- A page that replaces the editor element while the caret sits in its chip: the read after the keys was not exercised
  there.

## Gates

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
