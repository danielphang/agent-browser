# #183 evidence report: pointer paths stay inside the viewport; no moves at rest where the page saw the pointer

PR #264, branch `issue/183-mouse-path-viewport`. Closes #183.

## What changed

- `human.mouse_path(start, end, width, rng, viewport=(w, h))` keeps both Bezier control points inside the viewport.
  The drawn bow side is kept when it fits, else it flips (same size), else the side with more room is shrunk to fit.
  A cubic Bezier stays in the hull of its control points, so a path between two on-screen points never leaves the
  document and the page sees no document mouseleave (what exit-intent overlays listen for). `start == end` returns
  one point, so a move to where the pointer rests sends no `mouseMoved`.
- `Tab.move_to` reads the viewport on every move (`Page.getLayoutMetrics`, already allowlisted) and passes it.
- Fix wave 1 (r1 verifier V1, blocking): `Run.act` compares the document's `performance.timeOrigin` (its existing
  `DOC_JS` read) with the agent state's `mouse_doc`. On a document that has not seen the pointer, a click at the
  resting point arrives from 20-40 px away (`human.approach_start`); in the same document it sends no move.
- Tests (added lines only): `abx/tests/test_human.py`, `abx/tests/test_move.py`, `stealth-check/www/topbar.html`,
  a probe `leaves` log, gating `topbar:` and `rest:` checks in `stealth-check/t_abx.py`.
- Docs: `DESIGN-abx.md` (click path), `TELLS.md` (C2, new C20), `DECISIONS.md`, `abx/tests/CONTRACT.md`.

## Proof

- Document leaves, same scripts on main and the branch: main 63 leave events over alternating top-bar clicks, edges
  and hovers; branch 0 (`r2-verifier/verify-main.txt`, `r2-verifier/verify-branch.txt`). r1: main 15 vs 0
  (`r1-coder/repro-main.txt`, `r1-coder/repro-branch.txt`).
- `click 350,255` three times in one document: moves before mousedown main [57, 25, 19], branch [70, 0, 0]
  (`r2-verifier/verify-*.txt` block B).
- A document loaded under the resting pointer: main 20/23/25 moves all at [350,255]; branch 35/30/25 moves, the
  first 26-35 px away (`r2-verifier/rest-nav-main.txt`, `r2-verifier/rest-nav-branch.txt`).
- Unit: 687 passed after `git merge origin/main` at e3a59ac6 on macOS (`rebased-tests.txt`). The new tests are red
  at main's code (`r1-coder/red.txt`) and without the fix wave (`rf1-coder/red.txt`, `r2-verifier/red-recheck.txt`).
- Integration `t_abx.py`: 143 PASS, 0 FAIL at dc49d80c (`rf1-coder/integration.txt`). At db277e02 (fix wave plus
  evidence), two runs of 142 PASS with one different known main flake each, #164 RV1 (#209) and #34 (#149); neither
  fails in both, and main fails RV1 with the same key list (`r2-verifier/flakes.txt`). `topbar:` and `rest:` pass in
  every run, 0 document leaves over all page loads (`r2-verifier/leaves-all.txt`).
- Tests untouched: no test line removed or changed anywhere on the branch (gatekeeper re-check: `git diff
  bd5117fe..HEAD -- abx/tests stealth-check` has no `-` lines). The one fixture change after the tests commit
  (`topbar.html`, 720a26ee) is ruled in DECISIONS.md by the r1 verifier.
- No new CDP method; allowlist unchanged (`r1-review/cdp-methods.txt`).

## Gatekeeper

- Gates on every verdict (`gates.txt`): r1-coder pass, r1-verifier fail (V1, fixed in fix wave 1), rf1-coder pass,
  r2-verifier pass, r1-review pass (2 nits).
- Spot-checked: `r2-verifier/rest-nav-branch.txt` and `rest-nav-main.txt` (moves and firstMove match the verdict),
  `r2-verifier/unit.txt` (687 passed), `r2-verifier/integration.txt` (`topbar:`/`rest:` PASS, the one FAIL is #164
  RV1), `r1-review/cdp-methods.txt` and `r1-review/tests-untouched.txt` (no CDP method added, no removed test line).
- Commits after the review (e3a59ac6) add evidence only (`git diff --stat c8933bc3..e3a59ac6`).

## Unproven or not exercised

- Focus checks (front restored after launch, no focus steal, front restored after new-tab clicks): not exercised,
  the screen was locked (`com.apple.loginwindow`) in every run (`*/screen-state.txt`). The diff adds two lines in
  `Run.act` around `chrome.restore_front` (an agent-state write after it in `finally`), so this PR belongs in the
  unlocked `t_abx.py` run on main.
- Whether Chrome sends a mousemove to a document loaded under a physical resting mouse (no physical mouse here).
- Out of scope by decision: sub-pixel moves, endpoints outside the viewport (best effort), an iframe that navigates
  under the resting pointer while its page stays.

## Deferred

- #265: reviewer nits R1 (`mouse_path` side tie-break and reused `s`) and R2 (`new_doc` written in cli.py, cleared in
  page.py). Behaviour is correct in both.

## Decisions made without the user

- Near an edge the bow side is no longer 50/50 (a top-bar move always bows inward); one extra
  `Page.getLayoutMetrics` per move.
- A document whose identity cannot be read counts as new (a 20-40 px approach rather than a click with no move);
  only the top document's identity is tracked.
- `topbar.html` fixture changed after the tests commit so one snapshot's refs survive a click (ruled accepted).
- Merged before the loop cap with two nits deferred to #265. All in `DECISIONS.md` (#183 entries).

## Tables
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: b9314fc4 (insertions only) adds 5 unit tests (2000 edge-hugging paths stay inside the viewport, a top-bar move still curves, a zero-length move is one point, Tab.move_to between two links 12 px from the top sends no mouseMoved outside the reported viewport, click_at where the pointer rests sends only press/release), the topbar.html fixture, a probe `leaves` log and the gating t_abx `topbar:` check. Red at main's code: the 5 fail (main's move_to sends mouseMoved at y -2.8..-23; 20-24 mouseMoved for a click at rest), 678 others pass. b7dba9da adds 2 tests for the two mutants r1 left alive, red at main too | pass | `r1-coder/red.txt` |
| full unit suite (cd abx && uv run pytest -q) at 76cbbbaf: 685 passed | pass | `r1-coder/unit.txt` |
| issue proof (Done-when), real abx CLI on stealth-check/www/topbar.html, throwaway Chrome 9335: ten clicks alternating between two top-bar links all land with 0 document mouseleave / mouseout-to-nothing (main: 15 at y -2..-6, 5 of 10 moves); `click 350,255` three times: 0 and 0 mousemoves before the 2nd and 3rd mousedown (main: 18 and 22) | pass | `r1-coder/repro-branch.txt` |
| main-vs-branch regression run: same repro.py, same page and probe, abx from origin/main bd5117fe (git archive) vs the branch; main does better on nothing | pass | `r1-coder/repro-main.txt` |
| pure-function simulation of the issue's top-bar moves (y 15-45, 400-1100 px apart, 1280x800) through mouse_path as each Tab.move_to calls it: main 896/2000 leave the viewport (lowest y -112.5), branch 0/2000 | pass | `r1-coder/sim.txt` |
| mutants: each of 7 rules broken alone (no zero-length rule, move_to passes no viewport, bow always dropped, flip only, flatten only, only the first control point bounded, x only) fails at least one test; unmutated 121 passed | pass | `r1-coder/mutants.txt` |
| tests-untouched diff: git diff b9314fc4 -- abx/tests stealth-check/t_abx.py = 15 added lines (b7dba9da), 0 removed or changed; the tests commit itself is insertions only against main | pass | `r1-coder/tests-untouched.txt` |
| integration t_abx.py (lane A, screen locked) at 720a26ee: 142 PASS, 0 FAIL, 5 not exercised, exit 0. The new gating `topbar:` check passes (10/10 clicks land, 0 document leaves, line 111); `probe: every mousedown preceded by >=10 moves` and `never a mousemove at (0,0)` still pass | pass | `r1-coder/integration.txt` |
| focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before the repro and the integration run; t_abx.py printed NOT-EXERCISED for these checks. The diff does not touch launch or focus code. |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at 804b491d: 685 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at 804b491d (screen locked): 142 PASS, 0 FAIL, 5 not exercised, exit 0; gating `topbar:` check passes (line 111: 10/10 clicks land, leaves=0); probe C2 `every mousedown preceded by >=10 moves` min 21. Across all 28 probe page loads of the run: 0 document leave events (leaves-all.txt) | pass | `r1-verifier/integration.txt` |
| tests-untouched diff: after tests commit b9314fc4, abx/tests + t_abx.py have 0 removed/changed lines (added only), no merge commits; fixture topbar.html changed 2 lines in 720a26ee, ruled accepted in DECISIONS.md (#183 r1 verifier ruling) | pass | `r1-verifier/tests-untouched.txt` |
| issue Done-when proof, real abx CLI on stealth-check/www/topbar.html, throwaway Chrome 9335, 1200x1459 viewport: A ten alternating top-bar link clicks all land, 0 document mouseleave / mouseout-to-nothing; B `click 350,255` x3: moves before mousedown [69, 0, 0]; unit tests for 2000 edge-hugging paths and the zero-length move pass (unit.txt) | pass | `r1-verifier/verify-branch.txt` |
| main-vs-branch regression run, same verify.py (abx from origin/main bd5117fe via git archive vs the branch; same page, probe, Chrome flags): main 57 document leave events over A + edges + hovers (A 18, top 12, bottom 6, left 9, right 6, anti-diagonal 0, hover 6) and [81, 25, 24] moves for B; branch 0 leaves in every block and [69, 0, 0]; all exits 0 on both. Extra edge hunt 1 px in from the bottom and right edges on the branch: 0 leaves over 20 clicks (edge1-branch.txt) | pass | `r1-verifier/verify-main.txt` |
| focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before the repro runs and the integration run; t_abx.py printed NOT-EXERCISED for these 5 checks. The diff does not touch launch or focus code. |

Findings:
- **V1** (blocking) Severity (d) new automation tell, and (a) main does better on the same reproduction by the project's own C2 criterion. A click where the pointer rests on a document that loaded under the resting pointer (`click x,y`, then any navigation, then `click x,y` at the same point; e.g. paging with a fixed-position Next button) now reaches the page as a trusted mousedown with NO mousemove ever in that document: probe firstMove=None, mmEv=0, moves before mousedown 0, three rounds out of three. That is TELLS C2 (`beh.pointer.teleport`, click without preceding mouse movement) and fails the t_abx C2 criterion `every mousedown preceded by >=10 moves`. Main sends 20-23 moves at that point, so the page sees the pointer arrive. Chrome dispatched no synthetic mousemove to the new document (measured). TELLS C2's new text, 'a mouse at rest sends no move; that is no teleport', holds within one document only. Not measured: whether Chrome sends a mousemove to a document loaded under a physical resting mouse (locked screen, no physical mouse). t_abx passes only because none of its commands clicks at rest. — rest-nav-branch.txt ([nav1..3] moves before mousedown=[0] firstMove=None mousemove events in document=0) vs rest-nav-main.txt ([nav1..3] moves 20/23/22, firstMove=[350, 255]); script rest_nav.py

### rf1-coder — coder (fix wave 1 after verify r1) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave 1 after verify r1)", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at dc49d80c: 687 passed (685 + 2 added), exit 0 | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at dc49d80c (screen locked): 143 PASS, 0 FAIL, 5 not exercised, exit 0. New gating `rest:` check (ALL_CHECKS[143]) passes: mousedowns=[('rest', 350, 255, 26)] firstMove=[330, 240]; topbar: leaves=0; probe C2 `every mousedown preceded by >=10 moves`: 52 clicks, min 19 | pass | `rf1-coder/integration.txt` |
| tests-untouched diff since tests commit b9314fc4: no merge commits; 0 removed or changed lines in abx/tests and stealth-check/t_abx.py (285de1ab adds 113 lines: test_move.py +94, t_abx.py +19), so no ruling needed | pass | `rf1-coder/tests-untouched.txt` |
| issue Done-when on the real CLI after the fix (verifier's verify.py): A ten alternating top-bar link clicks land, 0 document leaves; B `click 350,255` x3 in one document: moves before mousedown [67, 0, 0]; C four edges, anti-diagonal and hovers: 0 leaves; all exits 0 | pass | `rf1-coder/verify-after.txt` |
| main-vs-branch regression on V1's reproduction (verifier's rest_nav.py, `click 350,255`, `open` new document, `click 350,255`, x3): main bd5117fe 23/23/22 moves all at [350,255] (repro-main.txt); branch before the fix 0/0/0, firstMove=None (repro-before.txt); branch after 26/29/36 moves, firstMove [337,283]/[330,284]/[341,282] (repro-after.txt) | pass | `rf1-coder/repro-after.txt` |
| new unit test red without the fix: production code stashed at 70609b8d, test_move.py from the working tree: test_click_where_pointer_rests_on_a_page_loaded_under_it_arrives_first fails (no mouseMoved on the new page, IndexError on moves[-1]); the 3 others pass | pass | `rf1-coder/red.txt` |
| focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every run; t_abx.py printed NOT-EXERCISED for these 5 checks (integration.txt lines 4, 152, 157-159). The diff does not touch launch or focus code. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, front restored after new-tab clicks)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite (cd abx && uv run pytest -q) at db277e02: 687 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at db277e02, two runs (screen locked): each 142 PASS, 1 FAIL, 5 not exercised. The FAILs differ and each passes in the other run: run 1 #164 RV1 (key window caught the previous command's keyup ('u','e','latefield2'); main fails it with the identical key list in 173-lsof-timeout/r1-verifier/integration-main-1.txt; mechanism open #209), run 2 #34 wait-popup (open main flake #149). No check fails in both. Both runs: `topbar:` (leaves=0), `rest:` (31 and 33 moves, firstMove [377,250] / [382,261]) and probe C2 (52 clicks, min 19 moves) pass; 0 document leave events across all 30 page loads of each run (leaves-all.txt) | pass | `r2-verifier/integration.txt` |
| tests-untouched: no merge commits since tests commit b9314fc4; git log -p --first-parent --no-merges b9314fc4..HEAD -- abx/tests stealth-check/t_abx.py has 0 removed/changed lines; the fix wave (70609b8d..HEAD) adds 113 lines (test_move.py +94, t_abx.py +19), removes none, so no ruling is needed | pass | `r2-verifier/tests-untouched.txt` |
| issue Done-when on the real CLI (r1-verifier/verify.py, topbar.html, throwaway Chrome 9335, 1200x1459): A ten alternating top-bar link clicks all land, 0 document mouseleave / mouseout-to-nothing; B `click 350,255` x3 in one document: moves before mousedown [70, 0, 0]; unit tests for the 2000 edge-hugging paths and the one-point zero-length move pass (unit.txt) | pass | `r2-verifier/verify-branch.txt` |
| main-vs-branch regression, same scripts on both (main bd5117fe via git archive vs branch db277e02). verify.py: main 63 document leaves over A, edges and hovers (A 21) and B [57, 25, 19]; branch 0 leaves in every block and B [70, 0, 0]. V1 repro rest_nav.py (click 350,255, open a new document, click 350,255, x3): main 20/23/25 moves all at [350,255]; branch 35/30/25 moves, firstMove [376,232] / [363,280] / [326,244] (26-35 px away). rest_more.py: new document then same point twice main [22, 22] branch [33, 0]; #fragment same-document nav main [24, 21] branch [34, 0]; corner 2,2 on a new document branch 24 moves from [15,17], 0 leaves; all exits 0 both sides | pass | `r2-verifier/verify-main.txt` |
| focus checks (front restored after launch, no focus steal, front restored after new-tab clicks) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every run; t_abx.py printed NOT-EXERCISED for these 5 checks (integration.txt lines 4, 152, 157-159). The fix wave touches no launch or focus code. |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at c8933bc3 (cd abx && uv run pytest -q): 687 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-untouched since tests commit b9314fc4: no merge commits, 0 removed or changed lines in abx/tests and stealth-check/t_abx.py (added only: b7dba9da +15, 285de1ab +113); the topbar.html fixture change is ruled in DECISIONS.md (#183 r1 verifier ruling) | pass | `r1-review/tests-untouched.txt` |
| no CDP method on any added line of abx/abx; test_allowlist.py unchanged; Page.getLayoutMetrics (now read on every move) is already allowlisted | pass | `r1-review/cdp-methods.txt` |
