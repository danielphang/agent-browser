# #357 Slider journey: set a price or distance slider to an exact value with keys

The round 1 coder wrote this report at `8b309e17` (merge base `a47d5775`, which is `origin/main`).

## What changed

The integration run now sets a native range and a two-thumb ARIA slider to exact values on a local page, and
SKILL.md tells an agent how.

- `stealth-check/www/slider.html` shows its filters below a block taller than the window. Max price is a native
  `<input type=range min=0 max=1000 step=10>` at 500. Distance has two `role=slider` thumbs, Minimum distance at 200
  and Maximum distance at 800, with `aria-valuemin`, `aria-valuemax` and `aria-valuenow`. The page moves a thumb 10
  on an arrow key, 100 on PageUp or PageDown, and to the end of its range on Home or End; each thumb's range ends at
  the other's value. 300 ms after the last change, `#state` shows `State: price=<n> min=<n> max=<n>`. The page lists
  each change with the event that caused it, such as `min 200 -> 0 by keydown Home`.
- `stealth-check/t_abx.py` gets `check_slider` with four checks (274 to 277), after the autocomplete checks and
  before the probe-wide checks, so those cover the 3 slider loads.
- `skills/browser/SKILL.md` gets a **Sliders** page pattern: click the thumb's ref, set the value with Home, End,
  PageUp, PageDown and the arrows, and read the value from a snapshot after each key. The `press` entry says a
  focused slider moves on those keys.
- `DECISIONS.md` records the fixture's tall block, the fourth check and the keys the checks press.
- No file under `abx/` changes (`r1-coder/abx-vs-main.txt`).

The fix that makes `click` press a native range's thumb is merged (#346, `dd3b3f3b`), and this branch uses it: the
click on Max price leaves it at 500 in every load.

## Proof

- **Red.** The tests commit (`b245a8bf`) adds 83 lines to `t_abx.py` and removes none. Run alone at that commit,
  with no fixture in the tree, all four checks fail: the page is a 404 and every `click` exits 1 (`r1-coder/red.txt`).
- **ARIA slider.** `click` the Minimum distance thumb, `press Home`, then `press PageUp` until its snapshot value
  reads 100. `click` Maximum distance; `press Home` stops it at 100, the low thumb's value, and three `PageUp`s
  reach 400. Every command exits 0, the last snapshot reads 100 and 400, and `#state` reads `min=100 max=400`, 3 of
  3 fresh loads (`r1-coder/integration.txt` line 212).
- **Native range.** `click` Max price leaves it at 500 in each load. `press Home`, then two `PageUp`s reach 200, and
  `#state` reads `price=200`, the value the snapshot reads, 3 of 3 fresh loads (line 213).
- **Keys.** In all 3 loads the probe sees only trusted input. The keydowns are exactly the 9 keys pressed, in order,
  each on the slider being set, each with its own keyup 57.9 to 131.9 ms later and no repeat. The page logs one
  value change per key, each `by keydown <that key>`, and none by a mousedown (line 214).
- **No scroll.** The sliders sit below the first screen. `click` wheels the page to scrollY 1226, and the probe
  counts no scroll without a wheel while the keys move the sliders (line 215). The probe-wide checks pass and read
  the 3 slider loads (lines 246 to 257).
- **Mutants.** Thumbs that do not call `preventDefault` still reach every value, and `press Home` scrolls the page
  back to the top: only check 277 fails (`r1-coder/mutation-no-prevent.txt`). A mousedown that moves Max price to 730
  is undone by Home: checks 274 and 275 pass, and check 276 fails on the page log's mousedown change
  (`r1-coder/mutation-click-moves.txt`).
- **Other keys.** On all three sliders, `End`, `PageDown`, `ArrowLeft` and `ArrowRight` each move the value, and on
  the tall page no key scrolls it (`r1-coder/spike.txt`, `r1-coder/spike2.txt`).
- Full lane A2 run: 275 PASS, 0 FAIL, 12 not exercised on a locked screen, exit 0. Unit suite: 1037 passed.

## Decisions made without the owner

- The sliders sit below a block taller than the window, and a fourth check (277), past the issue's Done-when, shows
  that Home and PageUp on a focused slider scroll nothing there. SKILL.md says `Home` and `End` scroll the page on a
  Mac, even in a field, so the recipe's keys needed a page that can scroll.
- Each of the 3 loads sets all three sliders.
- From Home, PageUp alone reaches 200, 100 and 400, so the gated checks never press ArrowRight (nit C357-1). The two
  spikes press ArrowRight, ArrowLeft, End and PageDown on all three sliders.
- The fixture's thumbs also take ArrowUp and ArrowDown, as the native range does.

## Unproven or not exercised

- The screen was locked for every run (`r1-coder/screen-state.txt`), so the integration run's 12 focus and
  frontmost checks are not exercised. The diff touches no launch, focus or prerender code.
- The main-vs-branch regression run is not exercised: no file under `abx/` changes, so main and the branch run the
  same abx.
- No real site was used. Real sliders may take other keys or step sizes; the recipe says to read the value after
  each key.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "focus checks (launch frontmost restore, focus steal, 8 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 8b309e17: 1037 passed; abx/ has no diff against the merge base a47d5775 | pass | `r1-coder/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at 8b309e17, screen locked: 275 PASS, 0 FAIL, 12 not exercised, exit 0 | pass | `r1-coder/integration.txt` |
| issue proof, ARIA slider (check 274, integration.txt line 212): `click` the Minimum distance thumb, `press Home`, `press PageUp` until its snapshot value reads 100; `click` Maximum distance, `press Home` (it stops at 100, the low thumb's value), `press PageUp` three times to 400: every command exits 0, the last snapshot reads 100 and 400, and #state reads min=100 max=400, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| issue proof, native range (check 275, line 213): `click` Max price leaves it at 500 in each load (the click presses the thumb, #346); `press Home` then `PageUp` twice reaches 200; #state reads price=200, the value the snapshot reads, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| issue proof, keys (check 276, line 214): in all 3 loads untrustedInput is false and every click and input/change event is trusted; the keydowns are exactly the 9 keys pressed, in order, each on the slider being set, each with its own keyup 57.9 to 131.9 ms later (27 keys) and no repeat, hold times varying (sd > 5 ms); the page logs one value change per key, each `by keydown <that key>`, none by a mousedown | pass | `r1-coder/integration.txt` |
| no scroll from the keys (check 277, line 215): the sliders sit below the first screen, `click` wheels the page to scrollY 1226, and the probe counts 0 scrolls without a wheel in each load | pass | `r1-coder/integration.txt` |
| probe-wide gates read the 3 slider loads: A1, B1, C1, B2, B5, C7/C11, C10, A4, A11 and B3 pass (lines 246-257); B5 lists 3 /slider.html rows with 0 hidden and 0 unfocused inputs, A11 and B3 list slider0 to slider2 | pass | `r1-coder/integration.txt` |
| issue proof, SKILL.md: a Sliders page pattern (click the thumb's ref, set the value with Home, End, PageUp, PageDown and the arrows, read the value from a snapshot after each key, two thumbs may stop at each other's value) and a line under `press` that a focused slider moves on those keys | pass | `r1-coder/fixture-and-docs-diff.txt` |
| red first: at the tests commit b245a8bf, with no slider.html in the tree, checks 274-277 all fail (404 page, every click exits 1, no probe line) | pass | `r1-coder/red.txt` |
| tests-untouched: `git diff b245a8bf -- abx/tests stealth-check/t_abx.py` is empty at 8b309e17; the tests commit adds 83 lines and removes none; no merge commits | pass | `r1-coder/tests-untouched.txt` |
| main-vs-branch regression run | not-exercised | the branch changes no file under abx/ (abx-vs-main.txt), so main and the branch run the same abx; the branch's full integration run runs every check main has, and the 4 new checks need the new fixture |
| focus checks (launch frontmost restore, focus steal, 8 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 12 NOT-EXERCISED. The diff touches no launch, focus or prerender code |
