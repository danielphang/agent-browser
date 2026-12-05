Closes #7

# `abx hover <eN>` (#7): left open as a draft

**Outcome: not merged; left open as a draft (burn-down loop 2 gatekeeper).** The merge rule does not hold: the last
verifier verdict (round 3) has a failed check, and no reviewer has read the final diff. The 3-round loop cap is
reached, and loop 2 hit its own cap before a carry-over round ran for #7, so nothing changed in the code since loop 1.
No `blocking` finding is open, so this is not abandoned. The one open finding, R3V1 (should-fix), has a small,
already-specified fix. See `POSTMORTEM.md`. Gate outputs for every verdict: `gates.txt`.
All evidence paths are relative to `evidence/issues/7-hover/` on branch `issue/7-hover`.

## What changed
- `abx/abx/page.py`: `Tab.hover_node` = `click_node(..., press=False)`. `click_at` is split into `move_to` + `press`.
  `click_node` re-runs the hit test (`cover()`) after the pointer move and before the press. If the target is gone it
  raises `NotClickable` and presses nothing (r3 fix for R2V1, a silent misclick in nested flyouts).
- `abx/abx/cli.py`: new `hover <eN>` subcommand (stale-ref check, guarded move, settle, inside the existing paced
  `act`). `ref_arg` accepts only `eN` refs. The launch/focus code (`chrome.py`, `restore_front` in `act`) is untouched.
- Tests: `abx/tests/test_hover.py` (new), a hover section in `stealth-check/t_abx.py`, fixture `stealth-check/www/hover.html`.
- Docs: `skills/browser/SKILL.md`, `README.md`, `DESIGN-abx.md`, `DECISIONS.md`.
- No new CDP method: only `Input.dispatchMouseEvent mouseMoved` and the already-allowlisted `DOM.getNodeForLocation`.

## Proof (what holds)
- Menu items are absent before hover and listed after `abx hover` (CSS and JS menus); clicks on them land
  (`r3-verifier/integration.txt`, 45 PASS incl. 4 hover checks; `r1-coder/hover-transcript.txt`).
- Hover sends no press; only trusted pointer events; stealth flags clean (`r1-verifier/e2e.txt`, `r3-verifier/probe-clicks.txt`).
- R2V1 fixed: 10 nested-flyout trials, 0 silent misclicks (`r3-verifier/e2e-head.txt`).
- Unit suite at r3 HEAD 729fa0b: 118 passed (`r3-verifier/pytest.txt`).

## Not proven / failing / not-exercised
- **Failing (R3V1):** hovering a product card whose `:hover` overlay covers it exits 1 `not clickable (covered by
  button)` 4 of 4, though the snapshot lists "Quick view" (`r3-verifier/overlay-head.txt`). Before r3 the same hover
  returned `ok` 4 of 4 (`r3-verifier/overlay-base371.txt`), so the r3 fix caused it.
- Integration focus checks (launch restore, no focus steal, restore after a new-tab click): **not-exercised** in every
  round, screen locked (frontmost `com.apple.loginwindow`, head of each `integration.txt`).
- No code review: the verifier gate never passed, so no reviewer ran.
- No rebased unit run (`rebased-tests.txt`): not produced because the merge rule already fails.
- No acceptance run on a real site (none planned).

## Deferred
- R3V1 stays in this PR (the next carry-over round): keep the post-move `cover()` only when pressing; for hover check
  only that the target is still rendered. No follow-up issue: the PR is not merging, so nothing is deferred past it.
- Below-fold hover menus (V1): SKILL.md workaround here, code fix filed as #46.
- Nested flyout path leaves the menu (R3V2, nit): filed as #47.

## Decisions made without the user
- `hover` reuses the click path and its refusal wording, refs only, settles after the move (`DECISIONS.md`).
- r3 added a second hit test after the pointer move for click and hover; the hover half caused R3V1.
- Below-fold menus and nested flyout paths handled with SKILL.md recipes plus #46/#47, not code in #7.
- Gatekeeper (loop 2): ruled the one changed test line (an import widened by `COVER_JS`) as accepted (`DECISIONS.md`,
  "Test-change ruling for #7, r3").
- Gatekeeper (loop 2): left the PR as a draft with `POSTMORTEM.md` instead of merging, per the merge rule.

---

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-7-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red: new unit tests fail before implementation (no hover command / no Tab.hover_node) | pass | `r1-coder/red.txt` |
| unit suite green (116 passed, incl. CDP allowlist) | pass | `r1-coder/pytest.txt` |
| tests unchanged since tests commit 699715e | pass | `r1-coder/tests-diff.txt` |
| integration: menu items absent before hover | pass | `r1-coder/integration.txt` |
| integration: hover sends no press; CSS :hover menu items in snapshot after hover | pass | `r1-coder/hover-transcript.txt` |
| integration: click on CSS menu item lands (probe: clicked css-laptops, 58 moves, buttons 1) | pass | `r1-coder/integration.txt` |
| integration: JS mouseenter menu listed after hover; click on Sign out lands | pass | `r1-coder/integration.txt` |
| integration: all other pre-existing gating checks | pass | `r1-coder/integration/results.json` |
| integration focus checks (launch restore, no focus steal, restore after new-tab) | not-exercised | screen locked during run (frontmost=com.apple.loginwindow, see head of integration.txt); t_abx.py reports them as NOT EXERCISED |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-7-verify", "round": 1, "role": "verifier", "failed_checks": ["menu whose items open below the fold: hover ok, items listed, click on last item refused 'not clickable (hidden)' 3/3"], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite green, re-run by verifier (116 passed) | pass | `r1-verifier/pytest.txt` |
| tests untouched since tests commit 699715e (abx/tests, t_abx.py, www fixtures); only new test file vs main is test_hover.py | pass | `r1-verifier/tests-diff.txt` |
| integration t_abx.py re-run: 45 PASS incl. 4 hover checks (items absent before hover; hover sends no press and CSS menu listed after; click on CSS item lands with >=10 moves, buttons 1; JS mouseenter menu listed and Sign out click lands) | pass | `r1-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, restore after new-tab) | not-exercised | screen locked during run (frontmost=com.apple.loginwindow, head of integration.txt); these 3 are the only FAIL lines and are reported NOT EXERCISED, cause of exit 1 |
| e2e: hover-intent menu (opens 700 ms after mouseenter) is in the snapshot after hover (settle waits) | pass | `r1-verifier/e2e.txt` |
| e2e: hover emits only trusted pointerover/mouseover/mouseenter, no mousedown/mouseup/click/contextmenu | pass | `r1-verifier/e2e.txt` |
| e2e: element hidden after its ref was taken -> exit 1 'not clickable (hidden)'; covered -> 'covered by span'; closed menu item -> 'hidden'; stale ref after navigation -> 'stale ref' | pass | `r1-verifier/e2e.txt` |
| e2e: far (2600px down) JS menu: hover wheel-scrolls (21 wheels, scrollNoWheel=0), item listed, click lands; webdriver=false, cdpEver=false, untrustedInput=false, zeroMoves=0 | pass | `r1-verifier/e2e.txt` |
| e2e: usage errors exit 2 (no ref, a point 300,200, garbage) | pass | `r1-verifier/e2e.txt` |
| e2e: CSS :hover menu hover -> snapshot -> click Laptops/Phones, 20/20 trials (pointer path stays inside the menu) | pass | `r1-verifier/e2e.txt` |
| pointer continuity: saved pointer = hover end point; next command's first mousemove 1.0 px from it (no teleport) | pass | `r1-verifier/continuity.txt` |
| menu whose items open below the fold: hover ok, items listed, click on last item refused 'not clickable (hidden)' 3/3 | fail | `r1-verifier/fold.txt` |
| workaround for below-fold menu: scroll down first, then hover + click lands 2/2 | pass | `r1-verifier/fold-workaround.txt` |
| first e2e attempt (superseded): 2 checks failed from verifier fixture bugs (visibility:hidden button not in snapshot --all; growing log paragraph caused scroll anchoring), fixed in fixture and re-run in e2e.txt | pass | `r1-verifier/e2e-run1.txt` |

Findings:
- **V1** (should-fix) When a hover menu's items open below the fold, snapshot lists them but `abx click <item>` wheel-scrolls with the pointer still at the hover point; the content moves under the pointer, the menu closes and the click is refused 'not clickable (hidden)' (3/3). It fails cleanly (no wrong click), but an agent following SKILL.md has no way to know the fix. `abx scroll down` first, then hover + click, works (2/2). — fold.txt, fold-workaround.txt (fixture fold/vfold.html)

### r2-coder — coder round 2

gate: `{"gate": "pass", "stage": "issue-7-coder", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V1 reproduced before fix: hover menu opening below the fold, click on last item refused 'not clickable (hidden)' 3/3, nothing clicked | pass | `r2-coder/fold-repro.txt` |
| V1 fix (SKILL.md recipe): scroll down, hover, snapshot, click on the same item lands 2/2 (chosen: fold-c) | pass | `r2-coder/fold-workaround.txt` |
| V2 fixed: `abx hover foo` / `abx type foo x` / `abx hover 300,200` say 'expected a ref like e12'; `abx click foo` keeps the ref-or-point message | pass | `r2-coder/v2-messages.txt` |
| unit suite green (116 passed) | pass | `r2-coder/pytest.txt` |
| tests unchanged since tests commit 699715e | pass | `r2-coder/tests-diff.txt` |
| integration: hover checks and all other gating checks (45 PASS, same as r1) | pass | `r2-coder/integration.txt` |
| integration focus checks (launch restore, no focus steal, restore after new-tab) | not-exercised | screen locked during run (frontmost=com.apple.loginwindow, see head of integration.txt); t_abx.py marks them NOT EXERCISED |

### r2-verifier — verifier round 2

gate: `{"gate": "fail", "stage": "issue-7-verify", "round": 2, "role": "verifier", "failed_checks": ["nested flyout (CSS :hover submenu to the right): hover Catalog, hover 'More options', snapshot lists 'Deep two', click 'Deep two' -> lands only 2/5; 3/5 abx says ok (exit 0) but the press hits <p> under the closed flyout"], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run by verifier: 116 passed | pass | `r2-verifier/pytest.txt` |
| tests untouched since tests commit 699715e (abx/tests, t_abx.py); code diff since then is cli.py, page.py and docs only | pass | `r2-verifier/tests-diff.txt` |
| integration t_abx.py re-run: 45 PASS incl. 4 hover checks (items absent before hover; hover no press + CSS menu listed; click on Laptops lands 51 moves buttons 1; JS menu listed + Sign out click lands) | pass | `r2-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, restore after new-tab) | not-exercised | screen locked during run (frontmost=com.apple.loginwindow, checked with lsappinfo before the run and at head of integration.txt); the 3 FAIL lines are these, marked NOT EXERCISED |
| V1 re-check as an agent meets it: hover, click on below-fold item refused 'not clickable (hidden)', then SKILL.md recipe literally (`abx scroll down` default, snapshot, hover, snapshot, click) lands on Fold C, 3/3 | pass | `r2-verifier/e2e.txt` |
| V2 re-check: hover foo / 300,200 / E5 / e / no arg, type foo x -> exit 2 with 'expected a ref like e12'; click foo keeps ref-or-point message | pass | `r2-verifier/e2e.txt` |
| stealth: hover on JS menu lists items; probe inputs=0, ev only mousemoves, webdriver=false, cdpEver=false, untrustedInput=false, 0 clicks | pass | `r2-verifier/e2e.txt` |
| nested flyout (CSS :hover submenu to the right): hover Catalog, hover 'More options', snapshot lists 'Deep two', click 'Deep two' -> lands only 2/5; 3/5 abx says ok (exit 0) but the press hits <p> under the closed flyout | fail | `r2-verifier/nested-misclick.txt` |

Findings:
- **R2V1** (should-fix) In a nested hover flyout, the Bezier path from 'More options' to 'Deep two' cuts the corner, leaves both the submenu parent and the flyout, so the CSS :hover flyout closes mid-path. click_node still presses at the precomputed point and reports `ok`, exit 0, while the probe shows the press landed on `p` (page content), 3/5 trials. On a real site that is a silent click on whatever lies under the menu (often a link), which the agent believes was the menu item. Pre-existing in click, but #7 and its SKILL.md recipe (hover, snapshot, click item) are what send agents through transient hover UI. — nested-misclick.txt (probe: r2nest1/3/4 clicked 'p'; transcript: abx click exit 0 'ok'), e2e.txt B0-B4, fixture e2e/www/vnested.html, script e2e/run.py

### r3-coder — coder round 3

gate: `{"gate": "pass", "stage": "06-fix-wave", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R2V1 reproduced at HEAD 371fcd3: 5/8 nested-flyout clicks print ok (exit 0) but land on <p> | pass | `r3-coder/repro-before.txt` |
| R2V1 probe before fix: missed trials pressed on 'p' | pass | `r3-coder/probe-before-clicks.txt` |
| red: new unit test (target gone after move -> NotClickable, no press; click and hover) fails before fix | pass | `r3-coder/red.txt` |
| R2V1 after fix: 10 trials, 0 silent misclicks (7 landed ok, 3 refused 'not clickable (covered by p)' exit 1) | pass | `r3-coder/repro-after.txt` |
| R2V1 after fix, probe: refused trials had inputs=0, clicks=[] (no press reached the page); webdriver/cdpEver/untrusted false | pass | `r3-coder/probe-after-clicks.txt` |
| SKILL.md recovery for 'covered by' (hover each level again, snapshot, click; <=3 retries): 7/8 landed, 0 silent misclicks; 1 trial refused 4 times | pass | `r3-coder/recipe-retry.txt` |
| unit suite: 118 passed | pass | `r3-coder/pytest.txt` |
| tests changed since tests commit 699715e: only additions to test_hover.py (no test weakened) | pass | `r3-coder/tests-diff.txt` |
| integration t_abx.py: 45 PASS, 0 real failures | pass | `r3-coder/integration.txt` |
| integration focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked (frontmost=loginwindow), see integration.txt FAIL lines marked NOT EXERCISED; same as r2 |
| R2V2: SKILL.md act-command list now includes hover | pass | `r3-coder/../../../../skills/browser/SKILL.md` |

### r3-verifier — verifier round 3

gate: `{"gate": "fail", "stage": "issue-7-verify", "round": 3, "role": "verifier", "failed_checks": ["hover on a product-card link whose :hover overlay button (sibling) covers it: at HEAD hover exits 1 'not clickable (covered by button)' 4/4 although snapshot right after lists 'Quick view' 4/4 (the hover worked) [transcript e2e/transcript-headO.txt, fixture e2e/www/voverlay.html]"], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run by verifier at 729fa0b: 118 passed | pass | `r3-verifier/pytest.txt` |
| tests since tests commit 699715e: only additions to abx/tests/test_hover.py (one import widened, one new parametrized test); t_abx.py unchanged; code diff is cli.py, page.py | pass | `r3-verifier/tests-diff.txt` |
| integration t_abx.py re-run: 45 PASS incl. 4 hover checks (items absent before hover; hover no press + CSS menu listed; Laptops click lands 47 moves buttons 1; JS menu Sign out click lands) | pass | `r3-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: frontmost=com.apple.loginwindow (lsappinfo before run; integration.txt FAIL lines say NOT EXERCISED) |
| R2V1 re-check, nested CSS flyout (hover Catalog, hover More options, click Deep two), 10 trials at HEAD: 0 silent misclicks (exit 0 iff landed); 5 landed, 5 refused 'not clickable (covered by p)' exit 1 [transcript e2e/transcript-head.txt, results e2e/results-head.json] | pass | `r3-verifier/e2e-head.txt` |
| R2V1 refused trials pressed nothing: probe clicks=[] for headN2/4/5/6/9; landed trials clicked n-deep2 buttons 1; webdriver/cdpEver/untrustedInput false, inputHidden/inputUnfocused 0 in every trial [from e2e/probe-head.jsonl] | pass | `r3-verifier/probe-clicks.txt` |
| hover on a product-card link whose :hover overlay button (sibling) covers it: at HEAD hover exits 1 'not clickable (covered by button)' 4/4 although snapshot right after lists 'Quick view' 4/4 (the hover worked) [transcript e2e/transcript-headO.txt, fixture e2e/www/voverlay.html] | fail | `r3-verifier/overlay-head.txt` |
| same overlay scenario on pre-fix abx (371fcd3, git archive): hover exits 0 'ok' 4/4 and Quick view listed 4/4 -> the r3 fix introduced the false hover failure [transcript e2e/transcript-baseO.txt] | pass | `r3-verifier/overlay-base371.txt` |

Findings:
- **R3V1** (should-fix) The post-move hit test also runs for `hover`. When the thing the agent hovers reveals hover UI over itself (product card 'Quick view'/'Add to cart' overlay, a common shop pattern), the hit test finds the new overlay and `abx hover` exits 1 'not clickable (covered by button)' although the hover did exactly what it is for (snapshot lists Quick view, 4/4). Pre-fix abx returned ok 4/4. SKILL.md then tells the agent the menu closed and to hover again, which fails the same way every time. Nothing is pressed, so there is no safety reason for the re-check on hover. Compare overlay-base371.txt; transcript e2e/transcript-headO.txt shows hover exit 1 then snapshot listing button "Quick view". — overlay-head.txt

🤖 Generated with [Claude Code](https://claude.com/claude-code)

https://claude.ai/code/session_01SCTd1ZDCFZrWSTTpdRWBxU
