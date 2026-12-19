# #187 — the probe runs inside iframes; abx keeps its own code out of a page's iframe after a cross-site open

## What changed

- `stealth-check/www/frame.html` loads `probe.js`. Both iframes on `frames.html` (same-origin, and cross-site in its
  own process) now post their own probe rows, and every probe-wide check in `t_abx.py` judges them.
- `probe.js`: inside a frame, the `mousedown` that enters it is not counted as unfocused input. Chrome moves focus
  into the frame after that event, for a person's click too. With main's rule each frame logged 2
  (`r1-coder/repro-main-probe.txt`); the `mouseup`, `click` and keys after it still count.
- `t_abx.py`: a gating check that both frame documents post rows with abx's clicks and keys; the ">=10 moves" check
  keeps `buttons == 1` for frame clicks and prints their move count as INFO (the path enters from the page around
  the frame).
- **Found by the new coverage and fixed: an abx B3 tell.** `Tab._world` kept its isolated world's execution context
  id. Chrome numbers contexts per renderer process, so after `open` to another site the kept id named the new page's
  same-origin iframe's main world: `settle` polled there (9 foreign stack frames per open) and `open` printed the
  iframe's url (`r1-coder/mechanism.txt`). Main prints that wrong url= line in 109 of 156 distinct saved t_abx
  transcripts (`r1-verifier/count-frames-url.txt`). `_world` now asks `Page.createIsolatedWorld` for the id before
  every call (Chrome answers with the document's existing world); the cache is deleted.
- New t_abx check 145: `open` of frames.html after a page on another site reports frames.html. Fix wave rf1
  (finding V1): its precondition is page2, about:blank, page2. That gives page2 the abx world id of frames.html's
  same-origin iframe (Chrome 158, `rf1-coder/ctxmap.txt`), so main's abx fails the check. Before this, main passed it.
- Docs: TELLS B3, B5, B13 (TESTED), C2; DESIGN-abx.md settle; DECISIONS.md #187 and its rf1 entry.

## Proof

The Done-when holds. The r2 verifier's run at `25f6225d` (`r2-verifier/integration.txt`: 145 PASS, 0 FAIL, 5 not
exercised, exit 0) has rows from both frame documents, and every probe-wide check passes with them; the verifier
recomputed this from the raw probe log (`r2-verifier/proof-done-when.txt`: "RESULT: Done-when holds"). The same
harness with main's abx FAILs check 145 (`url=…/frame.html?name=same`) and B3, where the same-origin frame logs 9
foreign stack frames (`r2-verifier/main-abx-integration.txt`). Main does better on nothing
(`r2-verifier/main-vs-branch.txt`). The check 145 precondition shows the tell with main's abx from 5 of 5 prior pages,
and with the branch from 0 of 5 (`r2-verifier/precondition-main.txt`, `precondition-branch.txt`; the rf1 coder's own
runs agree). The commits after `25f6225d` add evidence only.

Gatekeeper: every verdict gated (`gates.txt`: r1-coder and r1-verifier pass-with-fixes, their should-fix findings C1
and V1 closed by the r1 ruling and fix wave rf1; rf1-coder, r2-verifier and r1-review pass). Spot-checked against the
raw files: `r2-verifier/unit.txt` (688 passed), `r2-verifier/integration.txt` (SUMMARY 145 PASS, 0 FAIL),
`r2-verifier/main-abx-integration.txt` (FAIL check 145 and B3 foreign 9), `r1-review/tests-untouched.txt` (only the two
ruled `test_frames.py` lines removed). After `git merge origin/main` (already up to date at `5cf7abb8`) the full unit
suite on macOS: 688 passed (`rebased-tests.txt`).

## Test changes

Every removed or changed test line is ruled in DECISIONS.md. `test_frames.py`'s two world-once lines (fix commit
`612e3bf4`): ruled accepted by the r1 verifier. The four lines of t_abx's ">=10 moves, buttons==1" check changed
inside the tests commit `d2c9bb08` itself; the r1 verifier reviewed them (no click main judged is dropped). The rf1
tests commit only adds lines. Nothing is unruled.

## Unproven / not exercised

- Focus checks (front restored after launch, no focus steal, front restored after new-tab clicks): the screen was
  locked in every run (`r2-verifier/screen-state.txt`, `com.apple.loginwindow`). The diff touches no launch or focus
  code (`chrome.py` and `cli.py` are unchanged; only `page.py`'s `Tab._world`).
- Residual race (finding C3): a cross-process commit can land between the id request and its call, one round trip
  apart. Not observed. Closing it needs `Runtime.enable` (B1) or calls by object id (DECISIONS.md #187).
- Check 145's precondition depends on Chrome 158's context numbering and process reuse. If a later Chrome numbers
  contexts differently, the check could pass with an abx that keeps the id. Unit `test_world.py` does not depend on
  Chrome (DECISIONS.md, #187 rf1).

## Deferred

- The other `www/` pages t_abx drives that load no `probe.js` (`frames.html`'s top page, `fields`, `roles`,
  `showmodal`, `stackedmodal`, `tabs`, `waitpopup`, `leaveguard`): out of scope, filed as #267.
- Reviewer nit R1 (open, not filed; the loop was not at its cap): `test_frames.py`'s world-once test keeps "once" in
  its name while its set-based assertion no longer counts calls. Fix is a one-line docstring.

## Decisions made without the user

- Fixed the abx kept-context-id tell in this PR rather than filing it, because #187's Done-when cannot hold without it;
  tier raised to high (DECISIONS.md #187).
- `probe.js` exempts a frame's `mousedown` per event type, not "the first mousedown after the frame lost focus"
  (DECISIONS.md #187).
- Check 145's precondition is page2, about:blank, page2 so that main's abx fails it on Chrome 158 (DECISIONS.md #187
  rf1).
- Merged with the focus checks not exercised (locked screen); the diff touches no launch or focus code.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 1, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: d2c9bb08 adds the gating t_abx check 'frames: the same-origin and the cross-site iframe documents each post probe rows ...' (red on main's fixtures: {'same': None, 'cross': None}, 0 /frame.html rows in the probe log). eb8f97e6 adds abx/tests/test_world.py (red at main's code: url=https://b.test/frame.html title=Frame). eec52ded adds t_abx check 145 (frames.html open after a cross-site page reports its own url; main prints the iframe's url there, repro-main.txt) | pass | `r1-coder/red.txt` |
| full unit suite (cd abx && uv run pytest -q) at 612e3bf4: 688 passed | pass | `r1-coder/unit.txt` |
| integration t_abx.py (lane A, screen locked) at 612e3bf4: 145 PASS, 0 FAIL, 5 not exercised, exit 0 | pass | `r1-coder/integration.txt` |
| issue proof (Done-when): the t_abx run shows probe rows from both frame documents (78 /frame.html rows; the same-origin and the cross-site frame each with clicks on b and f and 10/11 keydowns) and every probe-wide gate passes with them included: webdriver, cdpNow/cdpEver, untrusted, globals, hidden/unfocused (frames 0/0), scroll without wheel, mousedown buttons==1, (0,0) moves, A4 (cross-site frame notif denied/denied, same-origin default/prompt), A11 (ctx diff []), B3 (foreign 0); frame move counts INFO [35, 55, 8, 12] | pass | `r1-coder/integration.txt` |
| main-vs-branch regression run: the same t_abx.py run on main's abx and www (red-full.txt) vs the branch (integration.txt): 3 checks differ, all main FAIL/absent -> branch PASS (the two #187 checks; #164 V1 is main's known flake #209); main does better on none. Same repro.py on the same local pages: main's abx prints url=.../frame.html?tag=same&name=same for the frames.html open after a cross-site page and the same-origin frame logs 9 foreign B3 frames; the branch prints frames.html and 0 | pass | `r1-coder/main-vs-branch.txt` |
| branch repro: after a cross-site page, open of frames.html reports frames.html, both frames log foreign 0 through open, snapshot, click, type, wait --text and text, inputUnfocused 0 | pass | `r1-coder/repro-branch.txt` |
| probe rule needed: the same run with main's probe.js rule put back (--main-probe) logs inputUnfocused 2 in each frame, one per mousedown that entered it; with the branch rule 0 | pass | `r1-coder/repro-main-probe.txt` |
| tests-untouched diff vs d2c9bb08: added lines only (test_world.py, t_abx check 145) except abx/tests/test_frames.py's last two lines of the world-once test, changed in 612e3bf4: needs the r1 verifier's ruling (DECISIONS.md #187, finding C1). The tests commit itself changes the four lines of t_abx's >=10-moves check (frame clicks: buttons gated, moves INFO) | pass | `r1-coder/tests-untouched.txt` |
| focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every run; t_abx.py printed NOT-EXERCISED for these checks. The diff does not touch launch or focus code. |

Findings:
- **C1** (should-fix) Two test lines changed after the tests commit, for the r1 verifier to rule (never the coder). test_wait_attaches_to_a_frame_and_makes_its_world_once_however_often_it_lists counted Page.createIsolatedWorld calls (['FA','FB','T']), which pinned the id cache this PR deletes; it now asserts the set of (session, frame) pairs the calls went to, [('S','FA'),('S','T'),('S-FB','FB')], plus the unchanged attached == ['FB']. Chrome keeps one world per frame per session (mechanism.txt step 5: 9, 9, 9), so one pair per frame is still one world per frame. Unruled at the gatekeeper it is blocking (Severity e) — tests-untouched.txt; DECISIONS.md '## The probe runs inside frames; abx asks for its isolated world's id ...' Tests bullet

### r1-verifier — verifier round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 1, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at fb22ef69: 688 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at fb22ef69 (lane A, screen locked): 145 PASS, 0 FAIL, 5 not exercised, exit 0 | pass | `r1-verifier/integration.txt` |
| issue proof (Done-when), recomputed from the run's raw probe log by proof_frames.py: rows from both frame documents (same-origin f=sameTyped, cross-site f=crossTyped, each with clicks on b and f and 10/11 field keydowns; 8 frame.html loads, 79 lines), every probe-wide predicate of section 13 holds on each frame row (A1, B1, C1, B2, B5 hidden/unfocused 0, C7/C11, buttons==1, C10, A4, A11 ctx diff [], B3 foreign 0), and every probe-wide gating check of that run is PASS | pass | `r1-verifier/proof-done-when.txt` |
| main-vs-branch: the same t_abx harness with main's abx code (abx/abx at origin/main 5cf7abb8) vs the branch: 0 checks differ, main better on none; the same B3 reproduction (repro.py --cross-site-first, fresh Chrome): main prints url=.../frame.html?tag=same&name=same and the same-origin frame logs foreign=9, the branch prints frames.html and foreign=0 | pass | `r1-verifier/main-vs-branch.txt` |
| tests-untouched diff since tests commit d2c9bb08: only removed lines are test_frames.py's two world-once lines (changed in 612e3bf4), ruled accepted by this verifier in DECISIONS.md '### #187 r1 verifier ruling on the test changes'; test_world.py and t_abx check 145 are additions | pass | `r1-verifier/tests-untouched.txt` |
| focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before both integration runs; t_abx.py printed NOT-EXERCISED for them. The diff touches no launch or focus code. |

Findings:
- **V1** (should-fix) The new t_abx check 145 ('open of frames.html from a page on another site reports frames.html's url') does not catch the tell it is named for: with main's abx code it PASSes (main-abx-integration.txt, check line 123: url=.../frames.html?tag=frames title=Frames), and so does the probe-wide B3 check, so in that run the whole integration suite passed main's B3 tell (0 checks differ, main-vs-branch.txt). The coder never ran check 145 against main's abx (r1-coder/main-vs-branch.txt: main=None); DECISIONS.md says the localhost page2.html open makes the precondition independent of check order, which the raw run does not support. The tell is real and fixed: the fresh-Chrome reproduction shows it on main and not on the branch (repro-main.txt vs repro-branch.txt), and unit test_world.py fails at main's page.py (mutation-main-page.txt). If it ships as is, the only guard against a return of the kept-id bug is the unit fake; the integration check would stay green. — main-abx-integration.txt (check 145 and B3 PASS with main's abx/abx), main-vs-branch.txt, repro-main.txt, mutation-main-page.txt

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at 75abc6ba: 688 passed | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at 75abc6ba (lane A, screen locked): 145 PASS, 0 FAIL, 5 not exercised, exit 0; check 145 PASS (url=.../frames.html?tag=frames) after the new page2, about:blank, page2 precondition | pass | `rf1-coder/integration.txt` |
| issue proof (Done-when): the same run shows probe rows from both frame documents ('frames: the same-origin and the cross-site iframe documents each post probe rows ...' PASS) and every probe-wide gate passes with them (B1, C1, B2, B5, C7/C11, buttons/moves, C10, A4, A11, B3) | pass | `rf1-coder/integration.txt` |
| main-vs-branch: the branch's t_abx.py and www at 75abc6ba with abx/abx at origin/main 5cf7abb8 FAILs check 145 (url=.../frame.html?name=same) and B3 (same-origin frame row foreign 9), plus the known flakes #209 and #149; the branch passes all four; main better on none. Focused reproduction from five prior pages (a 429 page on [::1], a 404, two index pages, frames.html): main's abx shows the tell 5/5 with the new precondition and 0/5 with page2 alone; the branch 0/5 for every precondition | pass | `rf1-coder/main-vs-branch.txt` |
| tests-untouched: this round adds 3 lines and a 2-line comment to t_abx.py check_frames and removes or changes no test line; the only removed lines since the tests commit d2c9bb08 are test_frames.py's two lines, ruled accepted by the r1 verifier | pass | `rf1-coder/tests-untouched.txt` |
| focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before both integration runs; t_abx.py printed NOT-EXERCISED for them. This round changes only t_abx.py's frames precondition and docs. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at 25f6225d: 688 passed | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at 25f6225d (lane A, screen locked): 145 PASS, 0 FAIL, 5 not exercised, exit 0; check 145 PASS (url=.../frames.html?tag=frames title=Frames) after the rf1 page2, about:blank, page2 precondition | pass | `r2-verifier/integration.txt` |
| issue proof (Done-when), recomputed from this run's raw probe log by r1-verifier/proof_frames.py: rows from both frame documents (same-origin f=sameTyped, clicks b/f, 10 field keydowns; cross-site f=crossTyped, clicks b/f, 11 keydowns; 8 frame.html loads, 80 lines), every probe-wide predicate (A1, B1, C1, B2, B5, C7/C11, buttons==1, C10, A4, A11, B3 foreign 0) holds on every frame row, and every probe-wide gating check of the run is PASS: 'RESULT: Done-when holds' | pass | `r2-verifier/proof-done-when.txt` |
| V1 re-check and main-vs-branch regression run: the same harness at 25f6225d with abx/abx at origin/main 5cf7abb8 (only page.py differs) FAILs check 145 (url=.../frame.html?name=same) and B3 (same-origin frame row foreign 9), plus the main-side #164 V1 flake (#209) and RV1, whose key list starts with V1's leftover keyup; the branch passes all four; main better on 0 checks. Focused reproduction, fresh Chrome, 5 prior pages each: main's abx shows the tell 5/5 with page2+blank+page2, 3/5 with blank+page2, 0/5 with page2 alone; the branch 0/5 for all three. Matches the coder's tallies exactly (rf1-coder/precondition-main.txt) | pass | `r2-verifier/main-vs-branch.txt` |
| tests-untouched: the fix wave adds 4 lines to t_abx.py check_frames (2 abx opens, 2 comment lines) and removes or changes 0 test lines; no merge commits on the branch; the only removed test lines since d2c9bb08 are test_frames.py's two lines from 612e3bf4, already ruled accepted in DECISIONS.md:2161. No new ruling needed this round. The fix wave touches no abx/abx code (DECISIONS.md, TELLS.md, t_abx.py only) | pass | `r2-verifier/tests-untouched.txt` |
| focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before both integration runs; t_abx.py printed NOT-EXERCISED for them. The fix wave changes only t_abx.py's frames precondition and docs; the PR touches no launch or focus code. |

### r1-review — correctness-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at a0d1a7a8: 688 passed | pass | `r1-review/unit.txt` |
| tests-untouched since tests commit d2c9bb08 (no merge commits on the branch): the only removed test lines are test_frames.py's two world-once lines from 612e3bf4, ruled accepted by the r1 verifier in DECISIONS.md '### #187 r1 verifier ruling on the test changes' | pass | `r1-review/tests-untouched.txt` |
