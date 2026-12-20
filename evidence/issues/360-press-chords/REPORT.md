# #360 `abx press`: printable characters, Delete and chords; eight browser shortcuts refused

Written by the round 1 coder at `43bb79e9` (code and docs) plus the evidence commit. The fix wave 1 coder added the
fixes for the r1 verifier's two should-fix findings: tests at `19a19582`, code and docs at `8144e654`. The review
fix wave 1 coder made `press` refuse a chord that repeats a modifier: test at `94f747b6`, code and docs at `9af4ec9b`.
The gatekeeper added `gates.txt`, `rebased-tests.txt` and this report's gate decision. No file under `abx/`, `stealth-check/` or `skills/` changed after `9af4ec9b`; `f4affc09` touched only `DECISIONS.md`, `DESIGN-abx.md` and evidence.

## What changed

`abx press` takes one printable character, alone or after modifiers, and `Delete`, besides its 13 named keys. It
refuses eight browser shortcuts as a usage error before anything is sent.

- `abx/abx/human.py`, `press_key_events`. The key is what follows the last `+` that has a character after it, so
  `+` and `Meta++` are keys. `_NAMED` gains `Delete` (`code` "Delete", keyCode 46). Any other key name must be one
  printable character, which goes on the key `key_for_char` gives it (the table `type` uses), with ShiftLeft added
  after the written modifiers when the character needs Shift. With Shift in the chord the key reports its shifted
  character (`Shift+/` sends `?`). After Meta, Control or Alt a letter names its key, so `Meta+K` sends Cmd with
  `key` "k". The chord's name ends in the main key's `code` (`Meta+KeyA`) and keys both `_MAC_COMMANDS` and the new
  `_RESERVED`. A chord in `_RESERVED` (Meta+T, Meta+W, Meta+L, Meta+N, Meta+Q, Meta+R, Meta+Shift+T, Meta+comma)
  raises `ValueError`, which the `press` argument parser turns into exit 2 with
  `error: argument key: Meta+w is a browser shortcut; abx does not send it`. `_MAC_COMMANDS` gains no row.
  `abx/abx/cli.py` is unchanged.
- `stealth-check/www/shortcuts.html` (loads probe.js, does not scroll) is the issue's fixture. Its status line shows
  each keydown, keypress and keyup of the last chord (key, code, keyCode, location, modifier flags, `isTrusted`),
  what has focus, the search box's value, whether the palette and the help are open, the list's rows, and the
  editor's bold and italic text.
- `stealth-check/t_abx.py` gets `check_shortcuts`, checks 237 to 239, after `check_settings`.
- `abx/tests/test_human.py` gets 80 test cases (199 collected, 119 on `origin/main`) for the new keys, the letter-case and Shift rules, the eight refused
  chords and their lowercase forms, and unknown keys.
- `skills/browser/SKILL.md`'s `press` entry lists the accepted keys, the rules for Shift and letter case, and the
  refused chords. `DESIGN-abx.md`, the TELLS C19 row and `DECISIONS.md` record the same.
- A modifier on a character that `key_for_char` puts on no key (code "") is refused (fix wave 1). `Meta+漢` exits 2
  with `unknown key`; before, it sent a Cmd keydown with code "" and keyCode 0 (finding RV1-2). A lone `漢` still
  sends what `type` sends. `SKILL.md` and `DESIGN-abx.md` name the refusal.
- TELLS C19 records a residual (fix wave 1, finding RV1-1): with Option a Mac types another character (Option+a
  types `å`), where abx sends the key's own character as `key` (`Alt+a` sends `a`) and no text. The `key` a Mac
  reports for Option and Cmd+Shift character chords is unmeasured (#224).
- A chord that names a modifier twice is refused (review fix wave 1, finding RR1-1). `Meta+Meta+T` exits 2 with
  `unknown key`; before, it got past `_RESERVED` and sent Cmd+T. `Meta+Meta+ArrowUp` and `Shift+Shift+Tab`, which
  `origin/main` sent as two keydowns of the modifier with no keyup between them, exit 2 as well. `DESIGN-abx.md`
  names the refusal.

## Proof

- **Red.** The tests commit (`33361a38`) adds 86 lines to `test_human.py` and 74 to `t_abx.py`, and removes none.
  At that commit 61 unit tests fail with `unknown key …`, or for the refused chords with a usage error that does not
  say "browser shortcut" (`r1-coder/red-unit.txt`). Checks 237 to 239, run alone on the fixture, fail: every new
  key exits 2 with `unknown key` (`r1-coder/red-integration.txt`).
- **Green.** The unit suite passes 987 at `43bb79e9` (`r1-coder/unit.txt`). Checks 237 to 239 pass alone
  (`r1-coder/green-check.txt`) and in the full run in lane A2 (`r1-coder/integration.txt`, lines 180-182: 236 PASS, 1 FAIL, 11 not exercised). On the fixture the page sees
  `keydown:k:KeyK:75`, `?` as Shift down, `keydown:?:Slash:191+shift`, `?` up and Shift up, `/` as
  `keydown:/:Slash:191`, `Meta+k` and `Control+Shift+T` with no keypress, and `Delete` as
  `keydown:Delete:Delete:46`. With nothing focused, `/` focuses the search box and leaves it empty, `?` opens the
  help, `Meta+k` opens the palette, which the snapshot lists as `dialog "Command palette"`, and `Delete` removes
  the selected row. In the editor, `Meta+b` and `Meta+i` bold and italicise a word selected with
  `Meta+Shift+ArrowLeft`. The eight refused chords, their lowercase forms and `Foo` each exit 2, and the page's
  record of the last chord stays empty.
- **Main's keys are unchanged.** For each of main's 13 named keys alone and after every ordered selection of 1 to 4
  distinct modifiers, 845 specs, the branch sends the same events as `origin/main` (`r1-coder/old-keys-same.txt`).
- **Measured on a throwaway Chrome** (`r1-coder/chord-reach.txt`, script `chord_reach.py`). With the caret between
  `a` and `b` in `abc`, `press Delete` leaves `ac`. Raw `Input.dispatchKeyEvent` chords Cmd+T, Cmd+N, Cmd+R,
  Cmd+Shift+T, Cmd+1, Cmd+Shift+W and Cmd+W left the tab list as it was, the page saw each keydown and keyup, and
  after Cmd+R the page still showed the chord.
- **Fix wave 1.** At the tests commit `19a19582` the four new refusal cases fail with `DID NOT RAISE SystemExit`,
  and the three lone-character cases pass (`rf1-coder/red.txt`). At `8144e654` the unit suite passes 994
  (`rf1-coder/unit.txt`). `Meta+漢`, `Shift+漢`, `Control+漢`, `Alt+漢`, `Meta+😀` and `Meta+` a no-break space
  exit 2, and lone `漢`, `😀` and the no-break space send what `type` sends (`rf1-coder/repro-after.txt`; before
  the fix, `rf1-coder/repro-before.txt`). The 845 specs main accepts and the 94 lone printable ASCII characters send
  the same events as before (`rf1-coder/old-keys-same.txt`, `rf1-coder/edge-cases.txt`). The full run in lane A2
  at `8144e654` gives 237 PASS, 0 FAIL and 11 not exercised, and checks 237 to 239 pass
  (`rf1-coder/integration.txt`, lines 177-179).
- **Review fix wave 1.** At the tests commit `94f747b6` the five repeated-modifier cases fail with
  `DID NOT RAISE SystemExit` (`rvf1-coder/red.txt`). With the fix the unit suite passes 999 (`rvf1-coder/unit.txt`).
  `Meta+Meta+T`, `Meta+Meta+,`, `Shift+Meta+Shift+T` and `Shift+Shift+k` exit 2 with `unknown key`; before the fix
  each went out, `Meta+Meta+T` as Cmd+T (`rvf1-coder/repro-after.txt`, `rvf1-coder/repro-before.txt`). The 845
  specs main accepts with distinct modifiers and the 94 lone printable ASCII characters send the same events as
  before (`rvf1-coder/old-keys-same.txt`, `rvf1-coder/edge-cases.txt`). The full run in lane A2 at `9af4ec9b` gives
  237 PASS, 0 FAIL and 11 not exercised, and checks 237 to 239 pass (`rvf1-coder/integration.txt`, lines 177-179).

- **Verifier re-check after review fix wave 1** (`rvf1-verifier`, at `f4affc09`). `Meta+Meta+T` and ten other
  repeated-modifier specs exit 2 with `unknown key` through the real CLI. Across 37169 specs, no accepted spec sends
  a main key whose modifier bits and code form a refused chord, and none sends a modifier keydown twice
  (`rvf1-verifier/rr1-1-check.txt`). On the same specs `origin/main` accepts 4433; the branch sends the same events
  for the 845 with distinct modifiers and refuses the 3588 that repeat one (`rvf1-verifier/main-vs-branch-classified.txt`).
  The full run in lane A2 gives 237 PASS, 0 FAIL and 11 not exercised, exit 0, and checks 237 to 239 pass
  (`rvf1-verifier/integration.txt`, lines 177-179).
- **Code review round 2** (`r2-review`, at `a7379f5a`) read the whole diff and found no blocking or should-fix
  finding (`r2-review/verdict.json`).
- **Unit suite at the merge.** The gatekeeper ran `git merge origin/main` at `574dd7d0` (already up to date with
  `d5b01e16`), then the full suite: 999 passed (`rebased-tests.txt`).
- **Test lines.** The branch has no merge commit. After the tests commit `33361a38` one test line changed
  (`c460f8c4`), and the r1 verifier ruled it accepted in `DECISIONS.md`; every other test change adds lines only
  (`r2-review/tests-untouched.txt`).

## Gate decision

Every verdict passes `gate.py` (`gates.txt`): r1-coder, r1-verifier and r1-review pass with fixes, and the later
five pass. The last verifier (`rvf1-verifier`) has no finding and no failed check. The last reviewer (`r2-review`,
at `a7379f5a`, the same code as the head) has no blocking or should-fix finding and no failed check. The unit
suite passes after the merge with `origin/main`. The table below proves the Done-when, so the PR merges under the
merge rule.

## Deferred

Follow-up issue #401 holds the three nits still open: RV1-3 (after Meta an accented capital adds Shift), RR2-1
(DESIGN-abx.md's "both tables below") and RR1-2 (the TELLS C19 status cell cites only the #169 run). RR2-2, this
report's stale test count and table, is fixed here.

## Decisions made without you

Recorded in `DECISIONS.md` under "#360: how `press` reads a character chord, and which chords it refuses".

- After Meta, Control or Alt a letter names its key (`Meta+K` is Cmd+K), because the issue lists `Meta+T` and
  `Meta+Shift+T` as different chords. A lone `K` is pressed with Shift.
- `press Meta+a` sends the existing `selectAll` row, the one `type --clear` sends; no row is added.
- The refused list is the issue's eight. Cmd+Shift+W, Cmd+Shift+N and Cmd+1 go out; sent as raw CDP, none of them
  acted in the browser.
- `+` is a key (`+`, `Meta++`).
- One test line changed after the tests commit: a pair in `test_press_letter_case_and_shift_follow_the_keyboard`
  named Meta+Shift+T, one of the refused chords, and now names Meta+Shift+K (`c460f8c4`,
  `r1-coder/wrong-test-pair.txt`). The r1 verifier ruled it accepted (`DECISIONS.md`).
- `Alt` with a character keeps sending the key's own character, and TELLS C19 records the Mac difference as a
  residual (fix wave 1, `DECISIONS.md` "#360 fix wave 1"). Refusing it would contradict the issue and turn three
  cases of the tests commit red (`Alt+a`, `Alt+B`, `Alt+t`; `rf1-coder/alt-character-tests.txt`).
- A repeated modifier is `unknown key`, also for the named keys `origin/main` accepted with one
  (`DECISIONS.md` "#360 review fix wave 1"). `SKILL.md` keeps its wording: any other key name is `unknown key`.
- The gatekeeper merged with three nits open and filed them as #401 (`DECISIONS.md` "#360 gatekeeper").

## Unproven or not exercised

- The round 1 full run's one FAIL (the fix wave 1 run has none) is the check that a tab the page opens during `wait --text` is adopted by the next
  command (#34, tracked in #149): the page's popup never opened. The diff touches no wait, click or tab code,
  and 3 of 3 repeats of that check pass on the same lane (`r1-coder/flake34/repeats.txt`, loads 6.35 to 6.87),
  so it is a flake by the workflow's rule, reported on #340. Load average was 4.68 at the run's start and 7.29
  at its end (`r1-coder/loadavg.txt`).

- The screen was locked for every run (`r1-coder/screen-state.txt`, `rf1-coder/screen-state.txt`,
  `rvf1-coder/screen-state.txt`, `rvf1-verifier/screen-state.txt`), so the focus checks of the full run are
  not-exercised, and the chord measurements ran with the test Chrome in the background.
- Which editing commands Chrome on a Mac sends with `Delete` and the new character chords, and which `key` it reports
  for an Option or Cmd+Shift character chord, needs a real keyboard (#224).
- Comment Sicko (the no-comments step) did not run in round 1, fix wave 1 or review fix wave 1: no session had a
  subagent tool. The comments in the diff were reviewed by hand; neither fix wave adds one.

## Checks
### r1-coder — coder round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks of the integration run (launch frontmost restore, focus steal, 7 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 11 not exercised"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 43bb79e9: 987 passed | pass | `r1-coder/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at 43bb79e9, screen locked: 236 PASS, 1 FAIL, 11 not exercised, exit 1. The FAIL is the #34 wait-popup check (tracked in #149; the popup never opened, new tab=False), which the diff does not touch: 0 of 3 repeats of its own check fail (flake34/repeats.txt), so it is a flake by the workflow's rule, commented on #340. Checks 237-239 pass (integration.txt lines 180-182), and the probe-wide checks pass with the shortcuts.html loads among their pages | pass | `r1-coder/integration.txt` |
| issue proof (check 237): on shortcuts.html the page sees k, ?, /, Meta+k, Delete and Control+Shift+T with the expected key, code and keyCode; ? wrapped in Shift; a keypress for k and none for the Meta and Control chords | pass | `r1-coder/integration.txt` |
| issue proof (check 238): with nothing focused, / focuses the empty search box, ? opens the help, Meta+k opens the palette (dialog "Command palette" in the snapshot), Delete removes the selected row; Meta+b and Meta+i bold and italicise a word selected in the editor | pass | `r1-coder/integration.txt` |
| issue proof (check 239): the eight reserved chords, their lowercase forms and Foo each exit 2 with nothing sent: the page's chord record stays empty and the probe logs no keydown | pass | `r1-coder/integration.txt` |
| issue proof: the three checks alone pass at the branch code (3 PASS, 0 FAIL) | pass | `r1-coder/green-check.txt` |
| issue proof: unit tests cover each of the eight reserved chords, their lowercase forms and Shift+Meta+T (16 cases of test_press_refuses_browser_shortcuts_as_a_usage_error: ValueError and exit 2 with 'browser shortcut'), and Foo exits 2 (test_cli_refuses_unknown_keys) | pass | `r1-coder/unit.txt` |
| issue proof: SKILL.md's press entry lists the accepted keys (Delete, one printable character, chords) and the eight refused chords | pass | `r1-coder/code-and-docs-diff.txt` |
| red first: at tests commit 33361a38 the 68 new unit cases include 61 failing (unknown key, or no 'browser shortcut' message) and checks 237-239 fail on the fixture with every new key exiting 2 'unknown key' | pass | `r1-coder/red.txt` |
| tests-untouched diff vs 33361a38: the tests commit adds 86 + 74 lines and removes none; one test line changed after it (c460f8c4, a test pair that named the refused Meta+Shift+T), needs the r1 verifier's ruling (DECISIONS.md #360 entry); no merge commits | pass | `r1-coder/tests-untouched.txt` |
| main-vs-branch regression run: each of the 845 specs main accepts (13 named keys alone and after every ordered selection of 1-4 distinct modifiers) sends the same events on the branch as on origin/main d5b01e16 | pass | `r1-coder/old-keys-same.txt` |
| main-vs-branch on the new checks: with abx/abx at origin/main the three checks fail (red-integration.txt); at the branch they pass (green-check.txt) | pass | `r1-coder/red-integration.txt` |
| focus checks of the integration run (launch frontmost restore, focus steal, 7 new-tab focus restores, abx tabs frontmost) and the #233 prerender check: 11 not exercised | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow, and integration.txt lists 11 NOT-EXERCISED; the diff touches no launch, focus or prerender code |

Findings:
- **C360-1** (should-fix) One test line changed after tests commit 33361a38: test_press_letter_case_and_shift_follow_the_keyboard paired Meta+Shift+t with Meta+Shift+T, which is one of the eight chords the issue says press refuses, so both sides raised ValueError. The pair now names Meta+Shift+k and Meta+Shift+K: the same rule (after Meta a letter names its key; Shift makes it a capital) on a chord press sends. test_press_refuses_browser_shortcuts_as_a_usage_error still covers Meta+Shift+t and Meta+Shift+T. A changed test line needs the r1 verifier's ruling in DECISIONS.md. — wrong-test-pair.txt; tests-untouched.txt

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "05-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks (11): screen locked, frontmost com.apple.loginwindow"], "blocking": 0, "should_fix": 2, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at b8affacf: 987 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at b8affacf, screen locked: 237 PASS, 0 FAIL, 11 not exercised, exit 0; #360 checks 237-239 pass (lines 176-178) | pass | `r1-verifier/integration.txt` |
| integration focus/frontmost checks (11): screen locked, frontmost com.apple.loginwindow | not-exercised | screen-state.txt shows com.apple.loginwindow; integration.txt lists the 11 NOT-EXERCISED lines; the diff touches no launch or focus code |
| tests-untouched diff 33361a38..HEAD: one changed line in test_human.py (c460f8c4), no merge commit; ruled accepted in DECISIONS.md by this verifier | pass | `r1-verifier/tests-untouched.txt` |
| issue proof: on shortcuts.html the page sees k, ?, /, Meta+k, Delete, Control+Shift+T with the expected key, code, keyCode (trusted); ? wrapped in Shift; keypress for k, none for the Meta and Control chords | pass | `r1-verifier/repro-branch.txt` |
| issue proof: with nothing focused (focus=body before), / focuses the empty search box, Meta+k opens the palette (dialog "Command palette" in the snapshot), Delete removes the selected row; ? opens help; Meta+b and Meta+i bold and italicise in the editor | pass | `r1-verifier/repro-branch.txt` |
| issue proof: each of the eight reserved chords (plus Meta+t, Shift+Meta+T) exits 2 with 'is a browser shortcut; abx does not send it' and the page records no keydown; Foo exits 2 with 'unknown key' | pass | `r1-verifier/repro-branch.txt` |
| issue proof: unit tests cover every reserved chord (test_press_refuses_browser_shortcuts_as_a_usage_error, 16 cases) and unknown keys (test_cli_refuses_unknown_keys), all passing | pass | `r1-verifier/unit.txt` |
| issue proof: SKILL.md's press entry lists Delete, one printable character and chords, and the eight refused chords | pass | `r1-verifier/skill-press-entry.txt` |
| main-vs-branch regression run, same reproduction and fixture: main (d5b01e16) exits 2 'unknown key' for every new key and changes nothing on the page; the branch passes every step; the old key Meta+Shift+ArrowLeft exits 0 on both | pass | `r1-verifier/repro-main.txt` |
| main-vs-branch event equality: 845 specs main accepts (14 named keys alone and under every ordered selection of distinct modifiers) give identical events; a lone press of each of 94 printable ASCII characters equals type's char_key_events | pass | `r1-verifier/edge-cases.txt` |

Findings:
- **RV1-1** (should-fix) press now accepts Alt with a character and sends the base key's character as `key` (Alt+a -> key 'a', Alt+e -> key 'e') with no text. On a Mac, Option+letter composes a character: the keydown reports it as `key` (Option+a -> 'å', Option+e -> 'Dead') and a field gets it typed. A page that reads `key` with altKey on a Mac sees a shape no Mac keyboard makes. C19 records only that Option+Space sends no no-break space and that the editing commands of the new chords are unmeasured; it does not record the `key` value of Option+character chords (nor of Meta+Shift+letter). SKILL.md advertises `Alt+…` and says a letter after Alt names its key. — edge-cases.txt lines 24-25 (Alt+a, Alt+e as sent); the Mac Option composition is from macOS keyboard behaviour, not measured here (a real keyboard is #224, needs the user)
- **RV1-2** (should-fix) A modifier chord on a character that no key types goes out: `press Meta+漢` sends rawKeyDown key '漢', code '', keyCode 0 with metaKey (and Shift+漢 the same with Shift). No keyboard produces a Cmd keydown with an empty code. A lone `press 漢` sends what `type` sends (code '', keyCode 0, as recorded for #10); the chord form is new with #360. It is reachable only when a caller asks for it, so not rated blocking. — edge-cases.txt line 18 (Meta+漢 as sent); line 17 (lone 漢)

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks (11): screen locked, frontmost com.apple.loginwindow"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 8144e654: 994 passed (987 before plus the 7 new cases), exit 0 | pass | `rf1-coder/unit.txt` |
| red first for RV1-2: at tests commit 19a19582 (human.py unchanged) the 4 cases of test_cli_refuses_a_modifier_on_a_character_no_key_types fail with DID NOT RAISE SystemExit; the 3 lone-character cases pass | pass | `rf1-coder/red.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at 8144e654, screen locked: 237 PASS, 0 FAIL, 11 not exercised, exit 0; the #360 checks pass (integration.txt lines 177-179) | pass | `rf1-coder/integration.txt` |
| integration focus/frontmost checks (11): screen locked, frontmost com.apple.loginwindow | not-exercised | screen-state.txt shows com.apple.loginwindow; integration.txt lists 11 NOT-EXERCISED lines; this fix wave touches no launch, focus or prerender code |
| tests-untouched diff 33361a38..8144e654: no merge commit; the fix wave's tests commit 19a19582 adds 13 lines to test_human.py and removes or changes none; the only changed test line is c460f8c4, ruled accepted by the r1 verifier in DECISIONS.md | pass | `rf1-coder/tests-untouched.txt` |
| issue proof at 8144e654: checks 237-239 pass on shortcuts.html (key, code, keyCode of k, ?, /, Meta+k, Delete, Control+Shift+T; / focuses search, Meta+k opens the palette, Delete removes the row; the eight reserved chords and Foo exit 2 and send nothing) | pass | `rf1-coder/integration.txt` |
| main-vs-branch regression run: the 845 specs main accepts send the same events at 8144e654 as on origin/main d5b01e16 | pass | `rf1-coder/old-keys-same.txt` |
| main-vs-branch regression run: 845 old specs identical (verifier's script) and each of the 94 lone printable ASCII characters sends what type's char_key_events sends | pass | `rf1-coder/edge-cases.txt` |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "05-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks: screen locked, frontmost com.apple.loginwindow"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at cb540527: 994 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at cb540527, screen locked: 237 PASS, 0 FAIL, 11 not exercised, exit 0; #360 checks pass (lines 177-179) | pass | `r2-verifier/integration.txt` |
| integration focus/frontmost checks: screen locked, frontmost com.apple.loginwindow | not-exercised | screen-state.txt shows com.apple.loginwindow; integration.txt lines 4, 200, 251, 260-266 are lock-forced NOT-EXERCISED; the fix wave touches no launch or focus code |
| tests-untouched diff 33361a38..HEAD (no merge commit): the only changed test line is c460f8c4, already ruled in DECISIONS.md by the r1 verifier; the fix wave (19a19582) adds 13 lines and removes none | pass | `r2-verifier/tests-untouched.txt` |
| issue proof at cb540527 on shortcuts.html: k, ?, /, Meta+k, Delete, Control+Shift+T show the expected key, code and keyCode, trusted; ? in Shift; keypress only for k; with focus on body / focuses search, ? opens help, Meta+k opens the palette dialog, Delete removes the row; Meta+b and Meta+i bold and italicise; the eight reserved chords, Meta+t, Shift+Meta+T and Foo exit 2 and the page records no keydown | pass | `r2-verifier/repro-branch.txt` |
| RV1-2 fixed on the page: Meta+漢, Shift+漢, Control+😀 and Alt+NBSP each exit 2 'unknown key' and the page records no keydown; Meta+k right after reaches the page; a lone 漢 still goes out (keydown 漢, code '', keyCode 0, as type sends it) | pass | `r2-verifier/repro-branch.txt` |
| main-vs-branch regression run, same repro.py and fixture: main (d5b01e16) exits 2 'unknown key' on every new key, changes nothing on the page and fails Meta+b/Meta+i; the branch passes every step; main does better on no step | pass | `r2-verifier/repro-main.txt` |
| main-vs-branch event equality at cb540527: 845 specs main accepts give identical events; 94 lone printable ASCII characters equal type's char_key_events | pass | `r2-verifier/edge-cases.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 08ed3c5b (branch head; no code change since the r2 verifier's cb540527): 994 passed | pass | `r1-review/unit.txt` |
| tests-untouched diff 33361a38..HEAD, first-parent, no merges: the only removed or changed test line is c460f8c4's pair, ruled accepted by the r1 verifier in DECISIONS.md; 19a19582 adds lines only; 0 merge commits; no code, test or doc change after cb540527 | pass | `r1-review/tests-untouched.txt` |

Findings:
- **RR1-1** (should-fix) A repeated modifier gets a refused browser shortcut past _RESERVED. The chord name is built from `mods` as written, so `Meta+Meta+T` becomes `Meta+Meta+KeyT`, which is not in _RESERVED: `abx press Meta+Meta+T` parses (exit 0) and sends MetaLeft down twice, then KeyT with modifiers 4, which is Cmd+T on the wire. `Meta+Meta+,` and `Shift+Meta+Shift+T` go out the same way. The issue says the eight chords are refused with nothing sent; this spelling sends one. The page also sees two MetaLeft keydowns with no keyup between them, which no keyboard sends; main already sends that shape for named keys (`Meta+Meta+ArrowUp`), so that half predates this PR. Not blocking: a caller has to write the duplicate, and r1-coder/chord-reach.txt measured that raw CDP Cmd+T leaves the tab list alone. — repeated-modifier.txt (Meta+T raises; Meta+Meta+T, Meta+Meta+t, Shift+Meta+Shift+T, Meta+Meta+, are SENT; cli.parser accepts Meta+Meta+T)

### rvf1-coder — coder (review fix wave 1, after review r1) round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder (review fix wave 1, after review r1)", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks and the prerender check (11): screen locked, frontmost com.apple.loginwindow"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red first for RR1-1: at tests commit 94f747b6 (human.py unchanged) the 5 cases of test_cli_refuses_a_repeated_modifier (Meta+Meta+T, Meta+Meta+,, Shift+Meta+Shift+T, Shift+Shift+k, Meta+Meta+ArrowUp) fail with DID NOT RAISE SystemExit | pass | `rvf1-coder/red.txt` |
| full unit suite with the fix (committed as 9af4ec9b; code identical): 999 passed (994 before plus the 5 new cases), exit 0 | pass | `rvf1-coder/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at 9af4ec9b, screen locked: 237 PASS, 0 FAIL, 11 not exercised, exit 0; the #360 checks pass (integration.txt lines 177-179) | pass | `rvf1-coder/integration.txt` |
| integration focus/frontmost checks and the prerender check (11): screen locked, frontmost com.apple.loginwindow | not-exercised | screen-state.txt shows com.apple.loginwindow; integration.txt lists 11 NOT-EXERCISED lines; this fix wave touches no launch, focus or prerender code |
| tests-untouched diff 33361a38..9af4ec9b: no merge commit; the fix wave's tests commit 94f747b6 adds 9 lines to test_human.py and removes or changes none; the only changed test line is still c460f8c4, ruled accepted by the r1 verifier in DECISIONS.md | pass | `rvf1-coder/tests-untouched.txt` |
| issue proof at 9af4ec9b: checks 237-239 pass on shortcuts.html (key, code, keyCode of k, ?, /, Meta+k, Delete, Control+Shift+T; / focuses search, Meta+k opens the palette, Delete removes the row; the eight reserved chords and Foo exit 2 and send nothing) | pass | `rvf1-coder/integration.txt` |
| main-vs-branch regression run: the 845 specs main accepts with distinct modifiers send the same events with the fix as on origin/main d5b01e16 | pass | `rvf1-coder/old-keys-same.txt` |
| main-vs-branch regression run (r1 verifier's script): 845 old specs identical, Meta+Meta+k and Shift+Shift+k now unknown key, each of the 94 lone printable ASCII characters sends what type's char_key_events sends | pass | `rvf1-coder/edge-cases.txt` |
| RR1-1 repro after the fix: Meta+Meta+T, Meta+Meta+t, Meta+Meta+,, Shift+Meta+Shift+T, Shift+Shift+k exit 2 'unknown key' like main; Meta+T still 'browser shortcut'; Meta+k, Meta+Shift+k, Shift+Tab, Meta+ArrowUp, ? send the same events as before the fix (before: repro-before.txt) | pass | `rvf1-coder/repro-after.txt` |

### rvf1-verifier — verifier (re-check after review fix wave 1) round 3

gate: `{"gate": "pass", "stage": "05-verify", "round": 3, "role": "verifier (re-check after review fix wave 1)", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks and the prerender check (11 lines)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| RR1-1 fixed at f4affc09: Meta+Meta+T, Meta+Meta+t, Meta+Meta+,, Shift+Meta+Shift+T, Meta+Shift+Meta+T, Meta+Meta+Meta+T, Control+Meta+Meta+w, Shift+Shift+k, Meta+Meta+ArrowUp, Shift+Shift+Tab, Alt+Alt+a each raise 'unknown key' in press_key_events, and the real `abx press <spec>` exits 2 with 'unknown key' (refused in argparse, before main() touches Chrome); Meta+T, Meta+t, Shift+Meta+T, Meta+, still raise 'browser shortcut' | pass | `rvf1-verifier/rr1-1-check.txt` |
| RR1-1 exhaustive on the events sent: 37169 specs (0-4 modifiers with repeats, any order, over every named key, printable ASCII character and uppercase letter); the branch accepts 7068; 0 of them send a main-key down whose modifier bits plus code form a _RESERVED chord; 0 send a modifier keydown twice; 30084 repeated-modifier specs refused | pass | `rvf1-verifier/rr1-1-check.txt` |
| main-vs-branch regression run on the same 37169 specs: origin/main d5b01e16 accepts 4433; the branch sends identical events for all 845 with distinct modifiers; the 3588 that differ all name a modifier twice (e.g. Meta+Meta+ArrowUp), which main sent as two modifier keydowns with no keyup between and the branch refuses with exit 2, the behaviour change recorded in DECISIONS.md '#360 review fix wave 1' | pass | `rvf1-verifier/main-vs-branch-classified.txt` |
| full unit suite at f4affc09: 999 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched diff of the fix wave e1d8b061..f4affc09: no merge commit; 94f747b6 adds 9 lines to abx/tests/test_human.py and removes or changes none (grep for removed lines finds nothing), so no ruling is needed | pass | `rvf1-verifier/tests-untouched.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at f4affc09, screen locked: 237 PASS, 0 FAIL, 11 not exercised, exit 0; the issue's proof, checks at lines 177-179 (shortcuts.html key/code/keyCode, page shortcuts work, eight reserved chords and Foo exit 2 with no keydown), pass | pass | `rvf1-verifier/integration.txt` |
| integration focus/frontmost checks and the prerender check (11 lines) | not-exercised | screen-state.txt shows com.apple.loginwindow (screen locked); integration.txt lines 4, 196, 200, 251, 260-266 are the lock-forced NOT-EXERCISED lines; the fix wave touches no launch, focus or prerender code |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at a7379f5a (code identical to 9af4ec9b; only evidence changed since f4affc09): 999 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched diff 33361a38..HEAD, first-parent, no merges: no merge commit; the only removed or changed test line is c460f8c4's pair, ruled accepted by the r1 verifier in DECISIONS.md; all other test changes are added lines; branch base equals origin/main d5b01e16 | pass | `r2-review/tests-untouched.txt` |
