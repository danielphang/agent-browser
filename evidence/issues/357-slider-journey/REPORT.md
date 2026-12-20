# #357 Slider journey: set a price or distance slider to an exact value with keys

The round 1 coder wrote this report at `8b309e17` (merge base `a47d5775`). The gatekeeper updated it after merging
`origin/main` (`267cad53`) into the branch.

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
- **Other keys.** On the committed fixture, the verifier's load v3 sets price to 230 with Home, PageUp and
  ArrowRight, Minimum distance to 130 the same way, and Maximum distance to 370 with End, PageDown and ArrowLeft.
  Every value lands, `#state` agrees, every key is trusted and no key scrolls the page (`r1-verifier/repro-branch.txt`).
  The coder's spikes press the same keys, `r1-coder/spike.txt` on a draft of the fixture and `r1-coder/spike2.txt`
  on the tall page.
- **Independent reproduction and regression run.** The verifier's own script sets price 200, min 100 and max 400 in
  3 of 3 fresh loads (`r1-verifier/repro-branch.txt`). The same script with main's abx (`a47d5775`) gives identical
  keys, values and `#state` (`r1-verifier/main-vs-branch.txt`).
- **Full runs.** The coder's lane A2 run at `8b309e17`: 275 PASS, 0 FAIL, 12 not exercised on a locked screen, exit 0.
  Unit suite: 1037 passed. The verifier's lane A2 run at `391080c8` gives the same counts (`r1-verifier/integration.txt`).
- **After the merge.** With `origin/main` merged in, the unit suite passes, 1047 tests
  (`gatekeeper/rebased-tests.txt`). Neither the branch's commits after the tests commit nor the merge change a test
  line (`gatekeeper/tests-untouched.txt`).

## Decisions made without the owner

- The sliders sit below a block taller than the window, and a fourth check (277), past the issue's Done-when, shows
  that Home and PageUp on a focused slider scroll nothing there. SKILL.md says `Home` and `End` scroll the page on a
  Mac, even in a field, so the recipe's keys needed a page that can scroll.
- Each of the 3 loads sets all three sliders.
- From Home, PageUp alone reaches 200, 100 and 400, so the gated checks never press ArrowRight (nit C357-1). The two
  spikes press ArrowRight, ArrowLeft, End and PageDown on all three sliders.
- The fixture's thumbs also take ArrowUp and ArrowDown, as the native range does.
- The gatekeeper merged `origin/main` and kept both `DECISIONS.md` appends, #309's first. It gzipped the two
  integration transcripts (`r1-coder/it/transcript.txt.gz`, `r1-verifier/it/transcript.txt.gz`), as #356's
  evidence does.

## Deferred

Follow-up issue #426 holds four nits: the `press` sentence on sliders does not say the keys may also scroll a page
(R357-1), check 276 relies on each slider's id matching its short name (R357-3), check 277 ignores scrolls within
1 s of a wheel (V357-2), and the gated checks never press ArrowRight, End, PageDown or ArrowLeft (C357-1).

Issue #425 records the reviewer's observation from the verifier's locked-screen run: in one load the page saw three
key holds in a row of exactly 82.7 ms (`r1-review/key-holds.txt`). The holds come from main's abx; this PR changes no file under `abx/`.

## Unproven or not exercised

- The screen was locked for every run (`r1-coder/screen-state.txt`), so the integration run's 12 focus and
  frontmost checks are not exercised. The diff touches no launch, focus or prerender code.
- The integration run was not repeated after the merge. The branch changes no file under `abx/`; the merge brings in
  main's #309 change to `abx/abx/cli.py`.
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

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch frontmost restore, focus steal, 8 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 391080c8: 1037 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at 391080c8, screen locked: 275 PASS, 0 FAIL, 12 not exercised, exit 0; slider checks 274-277 pass (lines 212-215); probe-wide checks pass and read the 3 slider loads (B5 rows /slider.html 18/0/0; A11 and B3 list slider0-slider2) | pass | `r1-verifier/integration.txt` |
| tests-untouched: the tests commit b245a8bf adds 83 lines to t_abx.py and removes none; git log -p --first-parent --no-merges b245a8bf..HEAD -- abx/tests stealth-check/t_abx.py is empty; no merge commits; abx/ has no diff against origin/main, so no test ruling is due | pass | `r1-verifier/tests-untouched.txt` |
| issue proof, ARIA slider and native range (verifier's own reproduction, repro.py, loads v0-v2): click each thumb's ref, press Home, then PageUp/ArrowRight until the snapshot reads the goal; every command exits 0, snapshots read price 200, min 100, max 400, #state reads price=200 min=100 max=400, 3 of 3 fresh loads; the click leaves Max price at 500 and every thumb (focused) in the next snapshot | pass | `r1-verifier/repro-branch.txt` |
| issue proof, keys (repro.py, all 4 loads): probe untrustedInput false with no untrusted change or click; probe keydowns equal the keys pressed, in order, on the slider being set; one keyup per keydown 53.3-120.9 ms later, no repeat; the page logs one change per key, each `by keydown <that key>`; scrollNoWheel 0 and the probe's scrollY never changes during a slider's keys | pass | `r1-verifier/repro-branch.txt` |
| keys the gated checks never press, on the committed fixture (repro.py load v3): price to 230 (Home, PageUp x2, ArrowRight x3), min to 130 (Home, PageUp, ArrowRight x3), max to 370 (End, PageDown x6, ArrowLeft x3): every value lands, #state agrees, no scroll, all keys trusted | pass | `r1-verifier/repro-branch.txt` |
| main-vs-branch regression run: repro.py on the branch fixture with abx from origin/main a47d5775 (git archive to a scratch folder) and from the branch: every load passes on both, and the keys, values, #state and expectation results are identical | pass | `r1-verifier/main-vs-branch.txt` |
| issue proof, SKILL.md: a Sliders page pattern (click the thumb's ref, Home/End/PageUp/PageDown/arrows, read the value from a snapshot after each key) and a `press` line for a focused slider | pass | `r1-verifier/skill-diff.txt` |
| focus checks (launch frontmost restore, focus steal, 8 new-tab focus restores, the abx tabs frontmost check) and the #233 prerender check | not-exercised | screen locked: screen-state.txt, screen-state-repro-branch.txt and screen-state-repro-main.txt show com.apple.loginwindow; integration.txt lists 12 NOT-EXERCISED. The diff touches no launch, focus or prerender code |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests-untouched: the tests commit b245a8bf adds 83 lines to t_abx.py and removes none; git log -p --first-parent --no-merges b245a8bf..HEAD -- abx/tests stealth-check/t_abx.py is empty; no merge commits; no diff under abx/ against the merge base, so no new CDP method | pass | `r1-review/diff-scope.txt` |

### gatekeeper — gatekeeper round 1

gate: `{"gate": "pass", "stage": "09-gatekeeper", "round": 1, "role": "gatekeeper", "failed_checks": [], "not_exercised": ["integration t_abx.py on the merged branch, focus checks included"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| gates: r1-coder, r1-verifier and r1-review each give pass; the last verifier and the last reviewer have no blocking finding, no should-fix and no failed check (6 nits in all) | pass | `gatekeeper/gates.txt` |
| spot check: the raw files the last verifier and reviewer cite say what their verdicts claim (integration lines 212-215 PASS, SUMMARY 275 PASS 0 FAIL 12 not exercised, main-vs-branch identical, merge conflict in DECISIONS.md only, key holds 82.7 ms x3) | pass | `gatekeeper/spot-check.txt` |
| full unit suite after git merge origin/main (267cad53; DECISIONS.md conflict, both appends kept, #309's first): 1047 passed, exit 0 | pass | `gatekeeper/rebased-tests.txt` |
| tests-untouched: the branch's own commits change no test line after the tests commit b245a8bf; the merge commit's remerge-diff changes no test line; the tests commit adds 83 lines and removes none, so no ruling is needed | pass | `gatekeeper/tests-untouched.txt` |
| integration t_abx.py on the merged branch, focus checks included | not-exercised | not run: the merge rule's test gate is the local unit suite, and the screen is locked (com.apple.loginwindow frontmost). The branch changes no file under abx/; the merge brings in main's #309 abx change, which main's own gatekeeper tested. The r1 integration runs (r1-coder/integration.txt, r1-verifier/integration.txt) gave 275 PASS, 0 FAIL, 12 not exercised for the locked screen |
