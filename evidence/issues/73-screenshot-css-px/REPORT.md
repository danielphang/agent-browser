# #73 — t_abx.py: screenshot PNG is in CSS px and a point click from it lands (TELLS C14)

Closes #73

## What changed

Test-only change. No abx code, CDP method or allowlist change.

- `stealth-check/t_abx.py` (+30 lines, 0 removed vs main): two new gating checks.
  - **"screenshot: PNG size == innerWidth x innerHeight (CSS px, C14)"** opens `www/shot.html` and runs
    `abx screenshot`. `png_size` reads width and height from the IHDR bytes only (16:24). The check compares them
    with the probe's logged `innerWidth`/`innerHeight` (±1 px).
  - **"click x,y: point read off the screenshot lands on that button (C14)"** runs `abx click 380,210`, which is
    shot.html's fixed CSS centre of the magenta button. The probe must log a trusted click on `shottarget` at that
    client point (±2 px, buttons=1).
- `stealth-check/www/shot.html`: a local page with one solid magenta button at a fixed CSS position.
- `TELLS.md` C14: status TODO → TESTED locally, with the r2-verifier evidence paths.
- `DECISIONS.md`: two test-change rulings, for e457b0b and bcf42dd.

Triage (orchestrator, loop 3): the hand-written PNG decoder (`png_bbox`, `import zlib`, about 35 lines) that found the
button in the PNG was dropped. PNG size now comes from the IHDR only.

## Proof

- **Device-px regression is caught.** On the branch the size check PASSes with png=(1200,1459) and
  inner=[1200,1459] (`rvf1-verifier/integration.txt` line 67). Under a device-px mutant (clip scale 1) on this 2x
  display, the same check FAILs with png=(2400,2918) and inner=[1200,1459] (`r2-verifier/mutant-integration.txt:72`).
- **A point read off the screenshot lands.** `abx click 380,210` → the probe logs a click on `shottarget` at x=380,
  y=210, buttons=1 (`rvf1-verifier/integration.txt` line 68). An independent Pillow read of the branch PNG puts the
  magenta box at (300,180)-(459,239) with centre (379.5,209.5) (`r2-verifier/pixel-xcheck.txt`). So the screenshot
  point and the clicked CSS point are the same pixel.
- **No regression.** Main has 101 PASS / 0 FAIL and the branch has 103 PASS / 0 FAIL. The only differences are the two
  new C14 PASS checks, and no check that passes on main fails on the branch (`r2-verifier/main-vs-branch.txt`). The
  latest regression run on the final test code has 103 PASS, 0 FAIL, exit 0 (`rvf1-verifier/integration.txt`).
- **Unit suite.** 474 passed on the branch, which sits on origin/main aac9ab1 (`r2-review/unit.txt`). The run on
  the rebased branch is in `rebased-tests.txt`.
- **Gates.** All verdicts are recorded in `gates.txt`. The last verifier (rvf1-verifier) gate is pass. The last
  reviewer (r2-review) gate is pass-with-fixes. Its only should-fix, R2-1 (stale PR body), is closed by this body.

## Unproven / not-exercised

- **Focus checks.** The 3 integration focus checks (launch restore, no focus steal, restore after new-tab click) were
  not exercised in any run because the screen was locked (`rvf1-verifier/screen-state.txt` =
  com.apple.loginwindow). The diff does not touch launch or focus code.
- **Click check scope.** The click check alone does not discriminate a device-px capture: it clicks a fixed CSS point,
  so it PASSes under the mutant (`r2-verifier/mutant-integration.txt:73`). The size check is the regression gate.
  A clip-origin shift that keeps the PNG size correct would not be caught. This is stated in the t_abx.py comment
  and in TELLS C14.

## Deferred

- **#154** "Follow-up to #73": R2-2/V2-1 check-name wording, V3-2 TELLS C14 mitigation text, V1 size-oracle
  scrollbar, unexercised focus checks.
- **#155**: no test covers `abx click X,Y` outside the viewport being refused.
- **#34 popup-adoption flake**: seen in rf1-coder run 1 and r1-verifier-loop3 mutant run. Added as evidence to the
  existing **#149**.

## Decisions made without you

- **Click check uses a fixed point.** The check no longer decodes the PNG to find the button. It clicks shot.html's
  fixed CSS centre (orchestrator triage, fix wave e457b0b). Ruled accepted in DECISIONS.md ("#73 test-change ruling
  on fix wave e457b0b"). The cost is that only the size check fails under the device-px mutant, not both as INTENT.md
  item 3 planned. Undo: restore `png_bbox` from b02fb1f.
- **Explicit check indices.** `ALL_CHECKS[-2]/[-1]` became `ALL_CHECKS[102]/[103]` (R1-1, fix wave bcf42dd). Ruled
  accepted in DECISIONS.md.
- **Nits deferred.** Remaining nits went to #154 instead of another fix round (DECISIONS.md "#73 gatekeeper").

---

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-73-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| PNG decoder self-check: synthetic RGB and RGBA PNGs, filters 0-4, split IDAT -> exact size and magenta bbox | pass | `r1-coder/png-decoder-selfcheck.txt` |
| red: with a device-px mutant (clip scale 1, red-mutant.diff) both new C14 checks FAIL on this 2x display (png 2400x2918 vs inner 1200x1459; point (760,420) clicked, abx said ok, probe logged no click on the button); every other FAIL is lock-forced NOT EXERCISED | pass | `r1-coder/red.txt` |
| integration (unmodified abx): 'screenshot: PNG size == innerWidth x innerHeight (CSS px, C14)' PASS png=(1200,1459) inner=[1200,1459] | pass | `r1-coder/integration.txt` |
| integration (unmodified abx): 'click x,y: point read off the screenshot lands on that button (C14)' PASS box=(300,180,459,239) point=(380,210) probe el=clicked=shottarget x=380 y=210 buttons=1 | pass | `r1-coder/integration.txt` |
| integration: all other non-focus checks pass (51 PASS, only FAILs are the 3 lock-forced focus checks) | pass | `r1-coder/integration.txt` |
| integration focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt FAIL lines say NOT EXERCISED. The C14 checks do not depend on focus. |
| unit suite green (191 passed) | pass | `r1-coder/unit.txt` |
| no test file changed after the tests commit 2d140c2 | pass | `r1-coder/tests-diff.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-73-verifier", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite green on branch HEAD ccb5ab6 (191 passed) | pass | `r1-verifier/unit.txt` |
| tests untouched since tests commit 2d140c2; branch adds test lines only (no removed/changed line vs main, so no DECISIONS.md ruling needed); no abx code or allowlist change | pass | `r1-verifier/tests-diff.txt` |
| integration on branch: 51 PASS incl. both C14 checks (png=(1200,1459) inner=[1200,1459]; box=(300,180,459,239) point=(380,210) probe clicked=shottarget x=380 y=210 buttons=1); only FAILs are the 3 lock-forced focus checks | pass | `r1-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt = com.apple.loginwindow; integration.txt FAIL lines say NOT EXERCISED. C14 checks do not depend on focus. |
| issue proof: independent device-px mutant (clip scale 1) makes both C14 checks FAIL on this 2x display (png 2400x2918 vs inner 1200x1459; click at (760,420) -> abx 'ok', no click on the button) | pass | `r1-verifier/mutant-integration.txt` |
| issue proof: t_abx.py png_size/png_bbox agree with Pillow on the branch, mutant and scrolled screenshots | pass | `r1-verifier/decoder-xcheck.txt` |
| issue proof: TELLS.md C14 marked TESTED with evidence paths that exist | pass | `r1-verifier/tests-diff.txt` |
| main-vs-branch regression: no check PASS on main (origin/main 1ec5375) is not PASS on branch; branch adds 2 PASS checks; same 3 lock-forced FAILs on both | pass | `r1-verifier/main-vs-branch.txt` |

### r1-verifier-loop3 — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-73-verifier", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| branch rebased onto origin/main aac9ab1; conflicts in t_abx.py and TELLS.md resolved by keeping main and adding the branch's lines; no abx code, CDP method or allowlist change (empty abx diff) | pass | `r1-verifier-loop3/rebase.txt` |
| unit suite green on the rebased branch (474 passed) | pass | `r1-verifier-loop3/unit.txt` |
| tests untouched since tests commit (b02fb1f after rebase); vs main the tests diff has only added lines, so no DECISIONS.md ruling is needed | pass | `r1-verifier-loop3/tests-diff.txt` |
| integration on the rebased branch: 103 PASS, 0 FAIL, exit 0, incl. both C14 checks (png=(1200,1459) inner=[1200,1459]; magenta box (300,180,459,239) -> click (380,210) -> probe clicked=shottarget x=380 y=210 buttons=1) | pass | `r1-verifier-loop3/integration.txt` |
| integration focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt = com.apple.loginwindow; integration.txt lines 4,112,115 NOT-EXERCISED. The C14 checks do not depend on focus. |
| issue proof (Done-when): device-px mutant (clip scale 1) fails both C14 checks on this 2x display: png=(2400,2918) vs inner [1200,1459]; click at (760,420) -> abx 'ok', no click on the button | pass | `r1-verifier-loop3/mutant-integration.txt` |
| issue proof: PNG sizes read independently with sips/file match t_abx.py's IHDR reading (1200x1459 branch, 2400x2918 mutant) | pass | `r1-verifier-loop3/png-sizes.txt` |
| main-vs-branch regression (main = git archive origin/main aac9ab1): no check PASS on main is not PASS on the branch; branch adds the 2 C14 PASS; same 3 lock-forced NOT-EXERCISED on both | pass | `r1-verifier-loop3/main-vs-branch.txt` |

Findings:
- **V3-1** (should-fix) The click check carries a 33-line hand-written PNG decoder (png_bbox: IDAT concatenation, zlib, filters 1-4 incl. Paeth) plus a try/except, about 40 lines of test code that exists only to rediscover a box the page already fixes in CSS: the decoder's box (300,180,459,239) is exactly shot.html's left:300 top:180 160x60. Once the size check proves PNG px == CSS px (it alone fails under the device-px mutant), the CSS centre (380,210) is the screenshot point. The orchestrator's triage asks for this deletion. Cost of the deletion: the click check no longer catches a clip-origin bug that keeps the size right but shifts content; say so in the comment. — integration.txt line 68 (box == shot.html geometry); mutant-integration.txt line 72 (size check fails alone under the mutant); stealth-check/www/shot.html

### rf1-coder — coder round 1

gate: `{"gate": "fail", "stage": "issue-73-coder-fix-wave", "round": 1, "role": "coder", "failed_checks": ["integration run 1: 102 PASS, 1 FAIL (#34 wait-popup timing, unrelated to this diff, known flake issue #149), both C14 checks PASS (png=(1200,1459) inner=[1200,1459]; click (380,210) -> probe shottarget x=380 y=210 buttons=1)"], "not_exercised": ["integration focus checks (3)", "tests-untouched: this fix wave removes/changes lines in stealth-check/t_abx.py (png_bbox deleted, click point taken from CSS); needs a verifier ruling in DECISIONS.md, the coder cannot rule"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on the fix commit (branch already rebased on origin/main aac9ab1): 474 passed | pass | `rf1-coder/unit.txt` |
| integration run 1: 102 PASS, 1 FAIL (#34 wait-popup timing, unrelated to this diff, known flake issue #149), both C14 checks PASS (png=(1200,1459) inner=[1200,1459]; click (380,210) -> probe shottarget x=380 y=210 buttons=1) | fail | `rf1-coder/integration.txt` |
| integration rerun: 103 PASS, 0 FAIL, exit 0, both C14 checks PASS, #34 PASS | pass | `rf1-coder/integration-rerun.txt` |
| integration focus checks (3) | not-exercised | screen locked: screen-state.txt and screen-state-rerun.txt = com.apple.loginwindow; integration-rerun.txt lines 4,112,115 |
| tests-untouched: this fix wave removes/changes lines in stealth-check/t_abx.py (png_bbox deleted, click point taken from CSS); needs a verifier ruling in DECISIONS.md, the coder cannot rule | not-exercised | tests-diff.txt |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-73-verifier", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| branch already rebased: merge-base(HEAD 7478feb, origin/main) == origin/main aac9ab1; no abx code change (diff vs main touches only stealth-check/t_abx.py, www/shot.html, TELLS.md, evidence) | pass | `r2-verifier/head.txt` |
| unit suite on HEAD 7478feb: 474 passed | pass | `r2-verifier/unit.txt` |
| integration on branch HEAD: 103 PASS, 0 FAIL, exit 0, both C14 checks PASS (png=(1200,1459) inner=[1200,1459]; click (380,210) -> probe clicked=shottarget x=380 y=210 buttons=1) | pass | `r2-verifier/integration.txt` |
| integration focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state.txt = com.apple.loginwindow; integration.txt NOT-EXERCISED lines. C14 checks do not depend on focus. |
| tests-untouched: vs main the tests diff has 0 removed lines; since tests commit b02fb1f the fix wave removed png_bbox/zlib/try-except and changed the click point — ruled accepted in DECISIONS.md (#73 test-change ruling on fix wave e457b0b) | pass | `r2-verifier/tests-diff.txt` |
| issue proof 1 (size): device-px mutant (clip scale 1) fails the size check on this 2x display: png=(2400,2918) vs inner [1200,1459] | pass | `r2-verifier/mutant-integration.txt` |
| issue proof 2 (point read off the screenshot lands): independent Pillow read of the branch PNG puts the magenta button at (300,180)-(459,239), centre (379.5,209.5), pixel (380,210)=(227,62,249) magenta; t_abx clicks (380,210) and the probe logs a trusted click on shottarget at x=380 y=210; sips/file confirm 1200x1459 | pass | `r2-verifier/pixel-xcheck.txt` |
| main-vs-branch regression (git archive origin/main aac9ab1): main 101 PASS 0 FAIL, branch 103 PASS 0 FAIL; no check PASS on main is not PASS on branch; branch adds the 2 C14 PASS; same 3 lock-forced NOT-EXERCISED on both | pass | `r2-verifier/main-vs-branch.txt` |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-73-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run by this reviewer", "integration focus checks"], "blocking": 0, "should_fix": 2, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| branch rebased: merge-base(HEAD 6a2f1d2, origin/main) == origin/main aac9ab1 | pass | `r1-review/head.txt` |
| unit suite on HEAD 6a2f1d2: 474 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched vs main: 30 added, 0 removed lines in stealth-check/t_abx.py; no abx/abx change (no new CDP method); post-tests-commit changes ruled in DECISIONS.md | pass | `r1-review/tests-diff.txt` |
| issue proof (size + point click) on current code: r2-verifier integration 103 PASS 0 FAIL with both C14 PASS; device-px mutant FAILs the size check png=(2400,2918) vs inner [1200,1459]; Pillow cross-check puts magenta centre at (379.5,209.5) in the branch PNG. Raw files opened by this reviewer. | pass | `r1-review/../r2-verifier/integration.txt` |
| main-vs-branch regression: main 101 PASS 0 FAIL, branch 103 PASS 0 FAIL, no regression (raw file opened) | pass | `r1-review/../r2-verifier/main-vs-branch.txt` |
| integration run by this reviewer | not-exercised | reviewer is not the integration lane; relied on r2-verifier and rf1-coder runs of the same tree (code commits unchanged since 7478feb; 6a2f1d2 adds evidence only) |
| integration focus checks | not-exercised | screen locked in the r2-verifier run (../r2-verifier/screen-state.txt = com.apple.loginwindow); diff touches no launch or focus code |

Findings:
- **R1-1** (should-fix) The two new checks use ALL_CHECKS[-2] and ALL_CHECKS[-1]; all 97 other call sites use explicit indices. Open branches append to ALL_CHECKS too (#104 adds 10 names, #105 2, #72 1). Whichever of those lands after #73 shifts the tail, so the C14 results get reported under another PR's check names (and that PR's own checks lose theirs) with no error, since check() takes any string. — r1-review/positional-index.txt
- **R1-2** (should-fix) C14 is marked TESTED citing r1-coder/integration.txt and red.txt. Those runs exercised the removed png_bbox version: r1-coder/integration.txt:38 still prints 'magenta box in png=(300, 180, 459, 239)'. The row's prose describes the current check, but its evidence is for different code. — evidence/issues/73-screenshot-css-px/r1-coder/integration.txt:38 vs r2-verifier/integration.txt:68

### rvf1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-73-review-fix-wave", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| branch already rebased: merge-base(HEAD, origin/main) == origin/main aac9ab1 (lines 1-3: HEAD before fix, origin/main, merge-base) | pass | `rvf1-coder/head.txt` |
| unit suite: 474 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| integration on the fixed tree: 103 PASS, 0 FAIL, exit 0; both C14 checks PASS under their own names (lines 67-68: png=(1200,1459) inner=[1200,1459]; click lands on shottarget at (380,210)) | pass | `rvf1-coder/integration.txt` |
| tests vs main: 0 removed lines in abx/tests and stealth-check/t_abx.py | pass | `rvf1-coder/tests-diff.txt` |
| integration focus/frontmost checks | not-exercised | screen locked: screen-state.txt = com.apple.loginwindow; integration.txt lines 4, 112, 115 NOT-EXERCISED |

### rvf1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-73-review-fix-wave-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks (3)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| branch rebased on origin/main: merge-base == origin/main aac9ab1, HEAD 5f81aab | pass | `rvf1-verifier/head.txt` |
| unit suite on the rebased branch: 474 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| integration regression run: 103 PASS, 0 FAIL, exit 0; both C14 checks PASS under their own names (lines 67-68) | pass | `rvf1-verifier/integration.txt` |
| tests-untouched vs main: 0 removed lines in abx/tests and stealth-check/t_abx.py; fix-wave test change (2 changed lines) ruled accepted in DECISIONS.md | pass | `rvf1-verifier/tests-diff.txt` |
| R1-1 fixed: no ALL_CHECKS[-n] left; [102]/[103] resolve to the two C14 names; len 104 | pass | `rvf1-verifier/tests-diff.txt` |
| R1-2 fixed: TELLS C14 cites r2-verifier/integration.txt and mutant-integration.txt; neither has png_bbox/magenta; no 73 r1-coder citation left | pass | `rvf1-verifier/tells-c14.txt` |
| triage (decoder dropped): png_size reads IHDR bytes 16:24 only, no hand-written decoder | pass | `rvf1-verifier/tests-diff.txt` |
| integration focus/frontmost checks (3) | not-exercised | screen-state.txt (com.apple.loginwindow); integration.txt NOT-EXERCISED lines |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "issue-73-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run by this reviewer", "integration focus/frontmost checks"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| branch on origin/main: merge-base(HEAD 7b0a5de, origin/main aac9ab1) == aac9ab1 | pass | `r2-review/head.txt` |
| unit suite on HEAD 7b0a5de (macOS): 474 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched vs main: t_abx.py +30/-0, 0 removed lines in abx/tests and t_abx.py, no abx/abx change (no new CDP method); post-tests-commit changes ruled in DECISIONS.md (two #73 rulings) | pass | `r2-review/tests-diff.txt` |
| issue proof on current code (raw file opened by this reviewer): rvf1-verifier integration 103 PASS 0 FAIL exit 0; line 67 png=(1200,1459) inner=[1200,1459] PASS; line 68 point=(380,210) probe clicked shottarget x=380 y=210 buttons=1 PASS; device-px mutant FAILs size check png=(2400,2918) (r2-verifier/mutant-integration.txt:72); Pillow puts magenta centre at (379.5,209.5) in the branch PNG (r2-verifier/pixel-xcheck.txt) | pass | `r2-review/../rvf1-verifier/integration.txt` |
| main-vs-branch regression: main 101 PASS 0 FAIL vs branch 103 PASS 0 FAIL (code unchanged since; rvf1 run is on the same t_abx.py) | pass | `r2-review/../r2-verifier/main-vs-branch.txt` |
| integration run by this reviewer | not-exercised | reviewer is not integration lane A; code tree unchanged since rvf1-verifier's run (HEAD 7b0a5de adds evidence only on top of bcf42dd) |
| integration focus/frontmost checks | not-exercised | screen locked in rvf1-verifier run (../rvf1-verifier/screen-state.txt = com.apple.loginwindow); diff touches no launch or focus code |

Findings:
- **R2-1** (should-fix) The PR body describes the removed design and is wrong about the current code. It says the click check 'decodes the PNG (stdlib zlib + struct), takes the centre of the magenta pixel box', cites r1-coder evidence and a PNG decoder self-check, says the device-px mutant makes 'both C14 checks FAIL' (now only the size check fails: r2-verifier/mutant-integration.txt:73 shows the click check PASS), says 'lines only added; tests commit 2d140c2' (the tests commit is b02fb1f and two test-change rulings exist in DECISIONS.md), and 'Decisions made without you: None'. A reader merging from the PR page would trust a test that no longer exists. — r2-review/pr-body.json vs stealth-check/t_abx.py:1076 and DECISIONS.md '#73 test-change ruling' entries
