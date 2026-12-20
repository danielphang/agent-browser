# #356 Autocomplete journey: type part of a place, wait for the suggestions, pick one

The round 1 coder wrote this report at `d0f89103` (merge base `401d9d0d`, which is `origin/main`). The fix-wave
coder updated it at `3bde1079` (section "Fix wave after verify r1").

## What changed

The integration run now picks an airport from three kinds of suggestion lists on a local page, and SKILL.md tells an
agent how to do it.

- `stealth-check/www/autocomplete.html` has three airport fields. From is an ARIA 1.2 combobox: 300 ms after the
  last key and a 400 ms fake fetch, it lists the airports whose name starts with the text in a `role=listbox` popup
  at the end of `<body>`. The popup closes on blur, ArrowDown marks the next option, and Enter picks it. To is built
  from divs in the style of react-select, and its options have no role; a pick empties its input and shows the
  airport in text before it. Stopover is an `<input list>` with a `<datalist>`. A pick fills the field and its hidden
  input (`airport_id` for From), and the page shows `From: SFO / San Francisco, CA` and a pick log,
  `Picks: from:SFO`.
- `stealth-check/t_abx.py` gets `check_autocomplete` with four checks (265 to 268), after the shop checks and before
  the probe-wide checks, so those cover the 12 autocomplete loads.
- `skills/browser/SKILL.md`: the **Suggestion boxes** page pattern becomes **Suggestion boxes and custom dropdowns**.
  It says to type with `--settle` and snapshot, to `wait --text` for the suggestion when it is not listed yet, to
  pick by `click` on its line or by `ArrowDown` until the snapshot marks it `(selected)` and then `Enter`, and to
  read the field back: the field holds the whole name, no suggestion line is left, and the field's line no longer
  says `expanded`. When the snapshot lists nothing and `wait --text` times out, it says the field may take its list
  from a `<datalist>`, and to type the full value and read it back. The `abx select`
  entry says it works only on a native `<select>` and names the `cannot select (not a <select>)` error for any other
  `combobox` (#206).
- `DECISIONS.md` records which journey uses `type --settle` and which uses plain `type` and `wait --text`, and the
  datalist advice.
- No file under `abx/` changes (`r1-coder/abx-vs-main.txt`).

The settle-after-type issue (#345) is merged as the `type --settle` flag (`3ca93db0`), and this branch uses it.

## Proof

- **Red.** The tests commit (`279d5de5`) adds 108 lines to `t_abx.py` and removes none. Run alone at that commit,
  with no fixture in the tree, all four checks fail: the page is a 404 (`r1-coder/red.txt`).
- **Click journeys.** On From and on To, `type` San F, `wait --text "San Francisco"`, `snapshot`, then `click` the
  `San Francisco, CA (SFO)` line that snapshot lists (an `option` on From, a `StaticText` on To). All 7 commands
  exit 0, the page shows `SFO / San Francisco, CA`, and the next snapshot shows the field holding the whole name
  with no other suggestion left, 3 of 3 fresh loads each (`r1-coder/integration.txt` line 204).
- **Keyboard.** On From, `type` San F `--settle`, then `snapshot` lists the three San F airports. `press ArrowDown`,
  `snapshot` marks only `San Francisco, CA (SFO)` `(selected)`, and `press Enter` gives the same result, 3 of 3
  fresh loads (line 205).
- **Datalist.** On Stopover, the snapshot after `type` San F `--settle` lists no `listbox`, no `option` and no
  airport, in 3 of 3 loads. `type` of the full `San Francisco, CA (SFO)` with `--clear` makes the page show
  `SFO / San Francisco, CA` (line 206).
- **Probe log.** In all 12 loads the probe saw only trusted input. The keydowns other than Shift are the typed
  characters and the pressed keys (ArrowDown and Enter; `--clear`'s Meta, `a` and Backspace). The page's pick log
  reads `none` in the snapshot before the click, the Enter or the full value, and holds exactly one pick at the end
  (line 207).
- **What the checks catch.** A mutant fixture that commits the first suggestion as soon as the list shows keeps
  checks 265 to 267 green and fails check 268: the pick log reads `from:SFO` before the click. A mutant whose listbox
  lets the mousedown blur the field closes the list before the click lands: `click` prints `ok`, the page picks
  nothing, the field reads back `San F`, and checks 265 and 268 fail (`r1-coder/mutation.txt`, the two
  `mutation-*.diff` files and their transcripts).
- **Full integration run** at `d0f89103`, lane A2, screen locked: 266 PASS, 0 FAIL, 12 not exercised, exit 0. The
  probe-wide checks pass; B5 lists the 12 autocomplete loads with no hidden or unfocused input, and A11 and B3 list
  all 12 tags (lines 237 to 248).
- **Unit suite** at `d0f89103`: 1027 passed (`r1-coder/unit.txt`).
- **Tests untouched.** `git diff 279d5de5 -- abx/tests stealth-check/t_abx.py` is empty, and the branch has no merge
  commit (`r1-coder/tests-untouched.txt`).

Before the tests commit, the checks were drafted against the fixture (`r1-coder/spike.txt`,
`r1-coder/draft-run.txt`, `r1-coder/draft-run2.txt`). The first draft expected the picked airport on the line after
To's `combobox` line; the snapshot shows it on the line before, as react-select's DOM order puts it.

## Fix wave after verify r1

The verifier found that SKILL.md's read-back passed a suggestion box that had picked nothing (finding V356-1,
should-fix). Typed in full, the name fills From with its list still open, and the page shows `From: none`.

- **Reproduced first**, at `c95c70b6`. Six ways of filling a field, each on a fresh load, each read back from the
  next snapshot and checked against the page's own `abx text`. The old read-back (the field holds the whole name)
  agrees with the page in 4 of 6. It passes From and To with the full name typed and nothing picked: their lines
  read `= "San Francisco, CA (SFO)" (expanded, focused)`, one suggestion is still listed, and the page shows
  `none`. The new read-back agrees in 6 of 6 (`rf1-coder/repro-readback.txt`, script `rf1-coder/readback.py`).
- **Fix** (`3bde1079`, SKILL.md only). The read-back also requires the list to be gone: no suggestion line left, and
  no `expanded` on the field's line. If the list is still open, SKILL.md says to pick the suggestion. The datalist
  advice now starts from what the agent sees: the snapshot lists nothing and `wait --text` times out. On the
  Stopover field this happens (`wait --text "San Francisco" --timeout 5` exits 1 in `repro-readback.txt`), and
  typing the full value with `--clear` then commits SFO. The sentence no longer gives a reason for the missing list
  (finding V356-2, nit).
- **Checks** at `3bde1079`. The full integration run on lane A2, screen locked, gives 266 PASS, 0 FAIL, 12 not
  exercised, exit 0, and the four autocomplete checks pass (`rf1-coder/integration.txt` lines 203 to 206). 1027
  unit tests pass (`rf1-coder/unit.txt`). No test line changed after the tests commit, and no file under `abx/`
  differs from the merge base (`rf1-coder/tests-untouched.txt`, `rf1-coder/fix-wave-diff.txt`).

## Unproven or not exercised

- The focus checks and the prerender check: the screen was locked (`r1-coder/screen-state.txt`), so 12 checks are
  not exercised. The diff touches no launch, focus or prerender code.
- The main-against-branch run: the branch changes no file under `abx/`, so main and the branch run the same abx.
- SKILL.md's line for a dropdown that opens on a click (`abx click` it, `abx snapshot`, then click the option's line)
  has no check: the fixture's custom dropdown opens on typing (finding C356-1, nit).
- The datalist result comes from a locked screen. Chrome draws a datalist's list outside the page, so the snapshot
  would not list it on an unlocked screen either (inferred, not run). Whether the field's line says `expanded` while
  Chrome shows that list was not run either; the datalist read-back in SKILL.md checks only that the field holds the
  value.
- Real suggestion boxes: the fixture follows the issue's description; no real site was used (#227 needs the user).

## Decisions made without you

- The click journeys run the issue's plain `type` and `wait --text`; the keyboard journey runs `type --settle`.
  SKILL.md's recipe gives `--settle` first and `wait --text` as the fallback. For a datalist field it says to type
  the full value (`DECISIONS.md`, the #356 entry).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "focus checks (launch frontmost restore, focus steal, 8 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at d0f89103: 1027 passed; abx/ has no diff against the merge base 401d9d0d | pass | `r1-coder/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at d0f89103, screen locked: 266 PASS, 0 FAIL, 12 not exercised, exit 0 | pass | `r1-coder/integration.txt` |
| issue proof, click journeys (check 265, integration.txt line 204): on From (ARIA combobox, listbox in a portal at the end of <body>) and To (react-select style, options with no role), `type` San F, `wait --text "San Francisco"`, `snapshot`, `click` the San Francisco line (an option, a StaticText): all 7 commands exit 0, the page shows `SFO / San Francisco, CA`, the next snapshot shows the field holding `San Francisco, CA (SFO)` and no other suggestion, 3 of 3 fresh loads each | pass | `r1-coder/integration.txt` |
| issue proof, keyboard (check 266, line 205): on From, `type` San F --settle, `snapshot` lists the three San F airports, `press ArrowDown`, `snapshot` marks only `San Francisco, CA (SFO)` (selected), `press Enter`: the page shows `SFO / San Francisco, CA` and From holds `San Francisco, CA (SFO)`, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| issue proof, datalist (check 267, line 206): on Stopover, the snapshot after `type` San F --settle lists no listbox, option or airport line (recorded: listed=[] in each load); `type` of `San Francisco, CA (SFO)` with --clear makes the page show `SFO / San Francisco, CA`, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| issue proof, probe log (check 268, line 207): in all 12 loads untrustedInput is false and every click and input event is trusted; the keydowns other than Shift are exactly S,a,n,space,F (click journeys), plus ArrowDown,Enter (keyboard), or plus Meta,a,Backspace and the full value (datalist); the page's pick log reads `none` in the snapshot before the click, the Enter or the full value, and exactly one pick at the end | pass | `r1-coder/integration.txt` |
| issue proof, probe-wide gates: A1, B1, C1, B2, B5, C7/C11, C2, C10, A4, A11 and B3 pass (lines 237-248); B5 lists 12 /autocomplete.html rows with 0 hidden and 0 unfocused inputs, and A11 and B3 list all 12 autocomplete tags | pass | `r1-coder/integration.txt` |
| issue proof, SKILL.md: `abx select` is for a native <select> only and names `error: cannot select (not a <select>)` for any other combobox; the Suggestion boxes and custom dropdowns pattern says to type with --settle, snapshot, wait --text when the one wanted is missing, click its line or ArrowDown until (selected) then Enter, read the field back, and type the full value into a datalist field | pass | `r1-coder/fixture-and-docs-diff.txt` |
| tests-untouched: `git diff 279d5de5 -- abx/tests stealth-check/t_abx.py` is empty at d0f89103; the tests commit adds 108 lines and removes none; no merge commits | pass | `r1-coder/tests-untouched.txt` |
| main-vs-branch regression run | not-exercised | the branch changes no file under abx/ (abx-vs-main.txt), so main and the branch run the same abx; the branch's full integration run runs every check main has, and the 4 new checks need the new fixture |
| focus checks (launch frontmost restore, focus steal, 8 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 12 NOT-EXERCISED. The diff touches no launch, focus or prerender code |

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, 8 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at e863b850: 1027 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at e863b850, screen locked, two full runs: 265 PASS, 1 FAIL, 12 not exercised each. Checks 265-268 pass in both, and every check main's full run passes also passes in both (compare-full-runs.txt). The one FAIL is the #34 wait-popup check, which main's full run at 401d9d0d fails the same way (finding V356-3) Raw: integration.txt, integration-2.txt, integration-main.txt; screen-state-it1/it2.txt, loadavg-it1/it2.txt. | pass | `r1-verifier/compare-full-runs.txt` |
| issue proof, click journeys with the issue's exact commands (type San F, wait --text "San Francisco", snapshot, click the option or StaticText ref), each widget 3 of 3 fresh loads: all 7 commands exit 0, `abx text` shows `SFO / San Francisco, CA` for From (a) and To (b), the pick log reads none before the click and one pick after (rows vfrom0-2, vto0-2) | pass | `r1-verifier/repro-branch.txt` |
| issue proof, keyboard on (a) with the issue's exact commands (type San F, wait --text, press ArrowDown, press Enter, no snapshot in between), 3 of 3 fresh loads: From shows `SFO / San Francisco, CA`, picks from:SFO (rows vkeys0-2) | pass | `r1-verifier/repro-branch.txt` |
| issue proof, datalist (c): check 267 passes in both full runs (snapshot after type San F --settle lists no listbox, option or airport; typing the full value with --clear commits SFO, 3 of 3); on a locked screen (line 205; also integration-2.txt) | pass | `r1-verifier/integration.txt` |
| issue proof, probe log: check 268 passes in both full runs, and in the 13 verifier loads untrustedInput is false, every click and input event is trusted, and the keydowns other than Shift equal the typed characters plus the pressed keys; B5 lists the 12 autocomplete loads with 0 hidden and 0 unfocused inputs, A11 lists all 12 (line 206 and the probe-wide lines; verifier loads in repro-branch.txt ROWS: all_trusted, keys_match) | pass | `r1-verifier/integration.txt` |
| issue proof, SKILL.md select claim run on the fixture: `abx select <ref> "San Francisco, CA (SFO)"` on From, To and Stopover each exits 1 with `error: cannot select (not a <select>)`, the page logs 0 clicks and no pick (section C, row vselect) | pass | `r1-verifier/repro-branch.txt` |
| issue proof, SKILL.md recipe first step on To (no-role options): type San F --settle then snapshot lists the three San F StaticText lines; click on the SFO line commits `SFO / San Francisco, CA` (row vtosettle) | pass | `r1-verifier/repro-branch.txt` |
| tests-untouched: the tests commit 279d5de5 adds 108 lines to t_abx.py and removes none; git log -p --first-parent --no-merges 279d5de5..HEAD -- abx/tests stealth-check/t_abx.py is empty; no merge commits; no file under abx/ differs from origin/main. No test line needs a DECISIONS.md ruling | pass | `r1-verifier/tests-untouched.txt` |
| main-vs-branch regression run: the same verify.py (13 loads, parts A-F) with main's abx (git archive origin/main 401d9d0d) and with the branch's abx, same fixture: all 13 rows identical after ref normalisation (raw: repro-main.txt, repro-branch.txt) | pass | `r1-verifier/compare-main-branch.txt` |
| focus checks (launch frontmost restore, focus steal, 8 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check | not-exercised | screen locked: screen-state-it1.txt and screen-state-it2.txt show com.apple.loginwindow; integration.txt lists 12 NOT-EXERCISED. The diff touches no abx code |

Findings:
- **V356-1** (should-fix) The recipe's read-back passes for a suggestion box that picked nothing. Typing the full name into From (the ARIA combobox) without picking leaves `- combobox "From" = "San Francisco, CA (SFO)" (expanded, focused)` with the SFO option still listed, while the page shows `From: none` and `Picks: none`. SKILL.md says to check that the field holds the whole name, which this line does. The datalist advice makes this path likely: SKILL.md says to type the full value into a field that takes its list from a <datalist>, but the snapshot shows the datalist field and the ARIA combobox alike (`- combobox "Stopover"`, `- combobox "From"`), and the recipe's own fallback, `wait --text`, exits 1 after its timeout on the datalist field with no next step. An agent that applies the full-value advice to an ordinary suggestion box reads success back and has picked nothing. Check 265 asserts more than SKILL.md says: it requires no suggestion left. — finding-readback.txt (excerpt of repro-branch.txt sections E and F); repro-branch.txt rows vvia and vfromtyped

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "focus checks (launch frontmost restore, focus steal, 8 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 3bde1079: 1027 passed, exit 0 | pass | `rf1-coder/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at 3bde1079, screen locked (screen-state.txt, loadavg.txt): 266 PASS, 0 FAIL, 12 not exercised, exit 0. The four autocomplete checks pass (lines 203-206) and the #34 wait-popup check passes this run (line 207); the probe-wide checks pass (lines 237-248) | pass | `rf1-coder/integration.txt` |
| issue proof: checks 265 to 268 (click journeys on From and To, keyboard on From, full value on Stopover, trusted input and no early pick), 3 of 3 fresh loads each, at 3bde1079 (integration.txt lines 203-206) | pass | `rf1-coder/integration.txt` |
| tests-untouched: git log -p --first-parent --no-merges 279d5de5..HEAD -- abx/tests stealth-check/t_abx.py is empty at 3bde1079 and the branch has no merge commit; this wave changes only skills/browser/SKILL.md outside evidence/ (fix-wave-diff.txt), so DECISIONS.md needs no ruling | pass | `rf1-coder/tests-untouched.txt` |
| main-vs-branch regression run | not-exercised | this wave changes only skills/browser/SKILL.md, and no file under abx/ differs from the merge base 401d9d0d (fix-wave-diff.txt), so main and the branch run the same abx; the r1 verifier's main-vs-branch run gave identical rows (r1-verifier/compare-main-branch.txt) |
| focus checks (launch frontmost restore, focus steal, 8 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 12 NOT-EXERCISED (lines 4, 223, 227, 280, 290-297). The diff touches no launch, focus or prerender code |
