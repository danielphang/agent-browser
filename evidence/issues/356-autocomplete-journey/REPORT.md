# #356 Autocomplete journey: type part of a place, wait for the suggestions, pick one

The round 1 coder wrote this report at `d0f89103` (merge base `401d9d0d`, which is `origin/main`).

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
  pick by `click` on its line or by `ArrowDown` until the snapshot marks it `(selected)` and then `Enter`, to read
  the field back, and to type the full value into a field that takes its list from a `<datalist>`. The `abx select`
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

## Unproven or not exercised

- The focus checks and the prerender check: the screen was locked (`r1-coder/screen-state.txt`), so 12 checks are
  not exercised. The diff touches no launch, focus or prerender code.
- The main-against-branch run: the branch changes no file under `abx/`, so main and the branch run the same abx.
- SKILL.md's line for a dropdown that opens on a click (`abx click` it, `abx snapshot`, then click the option's line)
  has no check: the fixture's custom dropdown opens on typing (finding C356-1, nit).
- The datalist result comes from a locked screen. Chrome draws a datalist's list outside the page, so the snapshot
  would not list it on an unlocked screen either (inferred, not run).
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
