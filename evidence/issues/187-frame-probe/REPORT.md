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
  iframe's url (`r1-coder/mechanism.txt`). Main prints that wrong url= line in 541 of 904 saved t_abx transcripts.
  `_world` now asks `Page.createIsolatedWorld` for the id before every call (Chrome answers with the document's
  existing world); the cache is deleted. New t_abx check: the frames.html open after a cross-site page reports
  frames.html.
- Docs: TELLS B3, B5, B13 (TESTED), C2; DESIGN-abx.md settle; DECISIONS.md #187.

## Proof

The Done-when holds: `r1-coder/integration.txt` (145 PASS, 0 FAIL, 5 not exercised, exit 0) shows 78 rows from frame
documents, and every probe-wide check passes with them. Main vs branch on the same run: main does better on nothing
(`r1-coder/main-vs-branch.txt`).

## Unproven / not exercised

- Focus checks: screen locked in every run (`r1-coder/screen-state.txt`); the diff touches no launch or focus code.
- Residual race (finding C3): a cross-process commit between the id request and its call, one round trip apart.
- Pending ruling: `abx/tests/test_frames.py` world-once test, two lines changed after the tests commit (finding C1).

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
