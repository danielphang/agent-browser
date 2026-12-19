# #360 `abx press`: printable characters, Delete and chords; eight browser shortcuts refused

Written by the round 1 coder at `43bb79e9` (code and docs) plus the evidence commit.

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
- `abx/tests/test_human.py` gets 68 test cases for the new keys, the letter-case and Shift rules, the eight refused
  chords and their lowercase forms, and unknown keys.
- `skills/browser/SKILL.md`'s `press` entry lists the accepted keys, the rules for Shift and letter case, and the
  refused chords. `DESIGN-abx.md`, the TELLS C19 row and `DECISIONS.md` record the same.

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
  `r1-coder/wrong-test-pair.txt`). It awaits the verifier's ruling (r1).

## Unproven or not exercised

- The full run's one FAIL is the check that a tab the page opens during `wait --text` is adopted by the next
  command (#34, tracked in #149): the page's popup never opened. The diff touches no wait, click or tab code,
  and 3 of 3 repeats of that check pass on the same lane (`r1-coder/flake34/repeats.txt`, loads 6.35 to 6.87),
  so it is a flake by the workflow's rule, reported on #340. Load average was 4.68 at the run's start and 7.29
  at its end (`r1-coder/loadavg.txt`).

- The screen was locked for every run (`r1-coder/screen-state.txt`), so the focus checks of the full run are
  not-exercised, and the chord measurements ran with the test Chrome in the background.
- Which editing commands Chrome on a Mac sends with `Delete` and the new character chords needs a real keyboard
  (#224).
- Comment Sicko (the no-comments step) did not run: this session has no subagent tool. The comments in the diff
  were reviewed by hand.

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
