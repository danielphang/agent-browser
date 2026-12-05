Closes #7

# `abx hover <eN>` (#7): merged under the merge rule

**Outcome: squash-merged (burn-down loop 3 gatekeeper).** The last verifier (r4) and the reviewer (r1-review) gates
pass. No `blocking` finding or failed check is open. The unit suite is green on the branch rebased onto main 1e7ef28
(`rebased-tests.txt`, 361 passed, macOS). Gate outputs for every verdict are in `gates.txt`. All evidence paths are
relative to `evidence/issues/7-hover/`.

## What changed
- `abx/abx/page.py`: `Tab.hover_node` calls `click_node(..., press=False)`, and `click_at` is split into `move_to` +
  `press`. After the pointer move, `click_node` checks again before it presses:
  - **click/type/select** re-run the hit test (`cover()`). If something else is now under the pointer, they raise
    `NotClickable` and press nothing. This fixes R2V1, a silent misclick in nested flyouts.
  - **hover** only re-checks that the element is still rendered (`STYLE_JS`), because what a hover reveals may cover
    the element. This fixes R3V1, where hovering a product card falsely failed with "covered by button".
- `abx/abx/cli.py`: new `hover <eN>` subcommand. It checks for a stale ref, does the guarded move, then settles, all
  inside the existing paced `act`. `ref_arg` accepts only `eN`. `chrome.py` and the `restore_front` flow are untouched.
- Tests: `abx/tests/test_hover.py` (new), a hover section in `stealth-check/t_abx.py`, fixture `stealth-check/www/hover.html`.
- Docs: `skills/browser/SKILL.md`, `README.md`, `DESIGN-abx.md`, `DECISIONS.md`.
- No new CDP method: hover uses only `Input.dispatchMouseEvent mouseMoved` and the already-allowlisted
  `DOM.getNodeForLocation` (`r1-review/cdp-literals-added.txt` is empty).

## Proof (Done-when)
- **Integration** (`r4-verifier/integration.txt`, 82 PASS / 0 FAIL, exit 0):
  - Menu items are absent before hover.
  - After `abx hover`, the CSS `:hover` menu is listed and no press was sent.
  - The click on Laptops lands (buttons 1, at least 10 moves).
  - The JS `mouseenter` menu is listed and the click on Sign out lands.
- **Main vs branch:**
  - The integration check sets differ only by the 4 new hover checks: main 78 PASS, branch 82 PASS
    (`r4-verifier/integration-main-vs-branch.txt`).
  - On the product-card reproduction, main reports `ok` but clicks Quick view 4 of 4 times, while the branch refuses
    honestly (`r4-verifier/e2e-main.txt`, `e2e-head.txt`).
- **R3V1 fixed:** hovering the product card exits `ok` 4 of 4 times, and the next snapshot lists Quick view
  (`r4-verifier/e2e-head.txt`, part O).
- **R2V1 still holds:** in 6 nested-flyout trials there were 0 silent misclicks; exit 0 happened only when the click
  landed (`r4-verifier/e2e-head.txt`, part N).
- **Unit suite:** 361 passed on the rebased branch (`rebased-tests.txt`), and the r4 verifier and the reviewer each
  re-ran it with the same result.

## Unproven / not-exercised
- **Integration focus checks** (launch restore, no focus steal, restore after a new-tab click): **not exercised** in
  every round because the screen was locked (`r4-verifier/screen-state.txt`, `com.apple.loginwindow`). The diff adds
  a new caller of `act` but does not change launch or focus code. It belongs on the end-of-run `needs-user` list, to
  be cleared with one unlocked `t_abx.py` run on main.
- **Real sites:** no acceptance run was made on a real site; none was planned.

## Deferred
- R4V1 (nit, out of scope): a click on a link covered by its own hover overlay is always refused, and SKILL.md's
  retry advice loops. Filed as #147.
- Reviewer nits R1-1, R1-2 and R1-3 (duplicated ref regex, dense `press` branching, thin `hover_node` wrapper) were
  left as they are, with no follow-up issue (`DECISIONS.md`).
- Earlier follow-ups: #46 (below-fold hover menus) and #47 (nested flyout path), both closed.

## Decisions made without the user
- `hover` reuses the click path and its refusal wording, accepts refs only, and settles after the move (`DECISIONS.md`).
- After the move, click re-runs the full hit test, but hover only checks that the element is still rendered (c2,
  R3V1 fix).
- Test-change rulings, both accepted in `DECISIONS.md`:
  - The widened import (loop 2 gatekeeper).
  - The r3 test whose `press=False` case asserted the R3V1 defect (r4 verifier).
- The c2 coder squashed the eight post-tests commits into one (837e46a) to rebase onto main.
- Gatekeeper (loop 3):
  - Merged with the reviewer's nits left in place and R4V1 filed as #147.
  - `POSTMORTEM.md` from loop 2 is kept as history.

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

### c2-coder — coder round 4

gate: `{"gate": "pass", "stage": "06-fix-wave", "round": 4, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the rebased branch with the R3V1 fix (783f1bf): 361 passed | pass | `c2-coder/pytest.txt` |
| integration t_abx.py at 783f1bf: 82 PASS, 0 FAIL, exit 0, incl. the 4 hover checks (now ALL_CHECKS[79..82]) | pass | `c2-coder/integration.txt` |
| integration focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt bundleID=com.apple.loginwindow; integration.txt reports 3 not exercised |
| tests since the rebased tests commit a35b797: only additions to abx/tests/test_hover.py besides the import already ruled; t_abx.py unchanged | pass | `c2-coder/tests-diff.txt` |
| issue proof + R3V1 re-check (r3 verifier's e2e harness, copied): overlay hover exit 0 'ok' 4/4 with Quick view listed 4/4; nested flyout 6 trials, 5 landed, 0 silent misclicks | pass | `c2-coder/r3v1-e2e.txt` |

### r4-verifier — verifier round 4

gate: `{"gate": "pass", "stage": "06-verify-fix-wave", "round": 4, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run by verifier at eb1e320 (branch rebased on main 1e7ef28): 361 passed | pass | `r4-verifier/pytest.txt` |
| integration t_abx.py on the branch: 82 PASS, 0 FAIL, exit 0, incl. the 4 hover checks (items absent before hover; hover no press + CSS menu listed; CSS item click lands buttons 1; JS menu item click lands) | pass | `r4-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt bundleID=com.apple.loginwindow before every run; integration.txt and integration-main.txt report 3 not exercised |
| tests since tests commit a35b797: only abx/tests/test_hover.py changed; removed lines are the import (ruled in loop 2) and the r3 parametrized test, ruled accepted in DECISIONS.md by this verifier; t_abx.py unchanged | pass | `r4-verifier/tests-diff.txt` |
| R3V1 re-check: product card hover (overlay covers the hovered link) exits 0 'ok' 4/4 and the next snapshot lists 'Quick view' 4/4 (r3 verifier saw exit 1 'covered by button' 4/4) | pass | `r4-verifier/e2e-head.txt` |
| R2V1 kept after the fix: nested CSS flyout, 6 trials, both hovers exit 0 every time, click lands 3, refused 'covered by p' 3, 0 silent misclicks (exit 0 iff landed) | pass | `r4-verifier/e2e-head.txt` |
| fix wave diff: only click_node's post-move check branches on press (cover for click, STYLE_JS for hover); no CDP method literal added or removed vs main; allowlist + hover tests 11 passed | pass | `r4-verifier/fix-diff.txt` |
| main-vs-branch regression, same product-card reproduction (origin/main 1e7ef28 via git archive): main has no hover (exit 2) and a plain click on the 'Red shoe' link reports ok 4/4 but lands on 'Quick view' 4/4 (dishonest); branch refuses 'covered by button' 4/4, nothing clicked (0 dishonest). Main does not do better. | pass | `r4-verifier/e2e-main.txt` |
| main-vs-branch integration: main 78 PASS / 0 FAIL, branch 82 PASS / 0 FAIL; check sets differ only by the 4 added hover checks | pass | `r4-verifier/integration-main-vs-branch.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite re-run by reviewer at 486cb05: 361 passed | pass | `r1-review/pytest.txt` |
| tests-untouched diff since tests commit a35b797: the only removed test line is the import already ruled accepted in DECISIONS.md (loop 2); the r3 test change is ruled by the r4 verifier in DECISIONS.md | pass | `r1-review/tests-removed-lines.txt` |
| issue proof (opened raw file): hover lists the CSS :hover menu with no press, click on Laptops lands (buttons 1, 46 moves), JS mouseenter menu Sign out click lands with chosen=True; integration 82 PASS / 0 FAIL | pass | `r1-review/../r4-verifier/integration.txt` |
| main-vs-branch regression (r4 verifier, opened raw file): main 78 PASS, branch 82 PASS, sets differ only by the 4 hover checks; product-card repro main misclicks Quick view 4/4 while reporting ok, branch refuses honestly | pass | `r1-review/../r4-verifier/integration-main-vs-branch.txt` |
| no CDP method literal added in abx/abx by the diff (hover uses only Input.dispatchMouseEvent mouseMoved, DOM.getNodeForLocation already allowlisted) | pass | `r1-review/cdp-literals-added.txt` |
| integration focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked during every integration run: ../r4-verifier/screen-state.txt bundleID=com.apple.loginwindow |
