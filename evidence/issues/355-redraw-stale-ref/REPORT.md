# #355 A ref from before an in-place redraw refuses, or presses the item it named

The round 1 coder wrote this report at `dab75310`; the fix wave after the round 1 verifier (rf1) updated it at
`df72521a` (tests commit `4cb0acf3`, base `17418195`, which is `origin/main`).

## What changed

An old ref no longer presses a node that the page redrew to show another item.

- `abx snapshot` keeps the name it printed for each ref in the agent state (`snapshot.names`: every line with a
  name, those `--find` and `--max` leave out included).
- Before a ref act's pacing wait and again after it, `check_ref` runs `Tab.check_name` on the ref's node. It runs
  `MISSING_WORDS_JS` in the abx isolated world. The node shows the words of its text, its name attributes, its labels
  and aria-labelledby elements, the quoted strings of its CSS content and its open shadow roots. A node that shows no
  word at all is not judged. When a word is missing, `check_name` reads the frame's AX tree and refuses only if
  Chrome now names the node otherwise: `error: stale ref, run snapshot (<ref> no longer shows "<name>")`, before any
  input. The AX read replaced r1's closed shadow root rule (rf1).
- `Tab.click_node` (`click`, `select`, `upload`, `hover`, and `type` when it clicks the ref's own node) starts a
  watch on the node in the abx isolated world (`WATCH_JS`) and judges the name again before any input. Before the
  press, it judges the name once more if the page changed the node, its shadow roots, labels or aria-labelledby
  elements in a task other than the one in which the pointer first came over the node (rf1). A redraw while the
  pointer moves is refused; a button that reads "Unfollow" under the pointer is still pressed.
- `stealth-check/www/rerender.html` lists Product 1 to 10 under a Waterproof filter. After a 500 ms fake fetch the
  filter replaces every row node (`?mode=replace`) or rewrites the row nodes in place (`?mode=reuse`), so the old ref
  of Product 3 names the node that shows Product 6.
- `stealth-check/t_abx.py` gets `check_redraw`, checks 287 to 290: both modes, a new snapshot as the way on, and the
  calendar case found during the popup calendar work (#358): on `calendar.html`, the ref of
  January 18th after Next month.
- `skills/browser/SKILL.md` says to snapshot again after a redraw, shows the new error, says what to do about a
  control whose text changes by itself, and (rf1) says to snapshot again after a `hover` or `type` that changes the
  element's own text. `DESIGN-abx.md`, `TELLS.md` (B14), `DECISIONS.md` and the `format_snapshot` row of
  `abx/tests/CONTRACT.md` follow.

## Proof

- **Red.** At the tests commit, with main's abx, 9 new unit tests fail: abx pressed the rewritten row
  (`r1-coder/red.txt`). Of the new integration checks, the reuse mode presses Product 6 and prints `ok`, and the
  calendar picks 2027-02-22, 3 of 3 loads each; the replace mode already refuses on main
  (`r1-coder/red-integration.txt`). The 12 cases rf1 adds to `test_stale_ref.py` run against r1's abx: 10 fail for
  their behaviour, and the 2 cases of the "Unfollow" button pass there, as r1 presses it (`rf1-coder/red-r1.txt`).
  Four mutations of the rf1 fix each fail at least one case (`rf1-coder/mutations.txt`).
- **The issue's proof.** `mode=replace`: exit 1 `stale ref`, no mousedown, no link click logged, 3 of 3 fresh
  loads. `mode=reuse`: exit 1 `stale ref, run snapshot (eN no longer shows "Product 3")`, no mousedown, no link
  click logged, 3 of 3. A new snapshot then clicks Product 6 in all 6 loads. The calendar's old ref is refused 3 of 3
  (`rf1-coder/integration.txt` lines 206 to 209).
- **Names page script cannot read (rf1, finding V355-1).** On the r1 verifier's page, the branch now clicks every
  control main clicks: the value-less Submit and Reset buttons with a title, the ElementInternals and
  element-reflection labels, and the word joined from CSS `::after` (`rf1-coder/after-edges.txt`,
  `rf1-coder/repro-edges-main.txt`; at r1's head, `rf1-coder/repro-edges-r1.txt`). A file input uploads twice, with
  the old ref and with a new snapshot's (`rf1-coder/after-upload.txt`). On r1's own page of 27 controls, the fix
  clicks 26, its closed shadow root links among them, and refuses only the countdown `Ends in 8s`
  (`rf1-coder/names-after.txt`). Clicks whose point lands on a CSS pseudo-element fail on both trees with
  `COVER_JS`'s TypeError, an open bug on main (#124): main on `Cart (3)`, the fix on `Cart (3)` and `. Shipping`
  in `after-edges.txt`.
- **Redraw while the pointer moves (rf1, finding V355-2).** On the r1 verifier's `race.html` (rerender.html with a
  1.8 to 2.3 s fetch), snapshot, tick Waterproof, then at once click the old ref of Product 3. With the fix, 30 loads:
  26 refused, 3 pressed Product 3, and 1 pressed Product 6 with the redraw 5 ms before the mousedown
  (`rf1-coder/after-race.txt`). At r1's head, 10 of 12 loads pressed Product 6 with the redraw before the mousedown
  (`rf1-coder/repro-race-r1.txt`); main did so in 12 of 12 (`r1-verifier/race-main.txt`). `rf1-coder/race_summary.py`
  counts the loads.
- **A button that reads "Unfollow" under the pointer** is pressed by a plain click, 3 of 3 loads, as on main and r1
  (`rf1-coder/after-follow.txt`, `repro-follow-main.txt`, `repro-follow-r1.txt`).
- **Full integration run** at `df72521a`, CDP 9341, web 8781, screen locked: 287 PASS, 0 FAIL, 23 not exercised (all
  forced by the lock), exit 0 (`rf1-coder/integration.txt`).
- **Page cost.** On the r1 verifier's page with a 12 000-element editor, `click` on the editor shows no long task
  before the first mousemove in 3 loads, as on r1 and main (`rf1-coder/big-after.txt`, `r1-verifier/big-*.txt`).
- **Unit suite** at the rf1 change: 1098 passed (`rf1-coder/unit.txt`).
- **Tests untouched.** rf1 adds 120 lines to `abx/tests/test_stale_ref.py` and removes or changes none
  (`rf1-coder/tests-untouched.txt`). The r1 verifier ruled on r1's CONTRACT.md row (DECISIONS.md).

## Unproven or not exercised

- Focus checks: the screen was locked for every run (`r1-coder/screen-state*.txt`, `rf1-coder/screen-state*.txt`).
- No real site was used. Frame refs rewritten in place are proven by unit tests only.
- A control whose name changes by itself is refused once it has changed; main presses it. So is a ref after the
  agent's own `hover` or `type` changed its text (SKILL.md says to snapshot again). Extra words never refuse, so a row
  rewritten from "Product 3" to "Product 3 Pro" is still pressed, as on main.
- A redraw after the last check and before Chrome handles the mousedown is not caught (1 of 30 loads above, 5 ms).
  A hover effect that the page applies in a later task, or one that an ancestor's hover drives, is not told apart
  from a redraw (not reproduced).

## Decisions made without you

The two #355 entries in `DECISIONS.md` record them: the word match and what it reads, the countdown tradeoff, the AX
read that replaced the closed shadow root rule, the watch chosen over judging the name at every press (which would
refuse a button that reads "Unfollow" under the pointer), the first rf1 version that read the name around the
pointer's entering move and still pressed Product 6 once in 20 loads (`rf1-coder/midpath-race.txt`), the test lines
added after the tests commit, and the CONTRACT.md row.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks in the integration run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red at the tests commit 4cb0acf3 with main's abx: 9 new unit tests fail because abx pressed the rewritten row (1077 passed) | pass | `r1-coder/red.txt` |
| red at the tests commit, new integration checks only: reuse mode (288) presses Product 6 and prints ok, calendar (290) picks 2027-02-22, 3 of 3 loads each; replace mode (287) and the way on (289) already pass on main | pass | `r1-coder/red-integration.txt` |
| full unit suite with the fix (content of dab75310): 1086 passed | pass | `r1-coder/unit.txt` |
| integration t_abx.py, lane A (CDP 9335, web 8771) with the fix, screen locked: 287 PASS, 0 FAIL, 23 not exercised (all lock-forced), exit 0; the probe-wide checks read the 6 rerender.html loads | pass | `r1-coder/integration.txt` |
| issue proof, mode=replace (check 287, integration.txt line 210): snapshot, click Waterproof, wait for 5 results, click the old ref of Product 3: exit 1 `stale ref, run snapshot`, no mousedown, the page logs no link click, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| issue proof, mode=reuse (check 288, line 211): the same steps exit 1 `stale ref, run snapshot (eN no longer shows "Product 3")`, no mousedown, no link click logged, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| the way on (check 289, line 212): in those 6 loads a new snapshot's ref of Product 6 clicks Product 6, every command exits 0 | pass | `r1-coder/integration.txt` |
| the calendar's old ref, found during the calendar work (#358) (check 290, line 213): on calendar.html the ref of `Choose Monday, January 18th, 2027` from before Next month is refused, the page takes no date, 3 of 3 fresh loads | pass | `r1-coder/integration.txt` |
| redraw checks alone on the branch: checks 287 to 290 pass | pass | `r1-coder/redraw-branch.txt` |
| main-vs-branch regression run on a scratch page of 27 controls named from aria-label, alt, labels, aria-labelledby, CSS content, hidden and aria-hidden text, uppercase, inline-block and block parts, open and closed shadow roots, title, soft hyphen, value and placeholder: the branch clicks every control main clicks except the countdown `Ends in 8s` (decision, finding C355-2); both fail `Step 2: Pay` with the COVER_JS TypeError main already has (#124) | pass | `r1-coder/names-branch.txt` |
| tests-untouched: after the tests commit, test_snapshot.py gains 2 lines and loses none, t_abx.py and every other test file are unchanged, no merge commits; the CONTRACT.md format_snapshot row changes (finding C355-1) | pass | `r1-coder/tests-untouched.txt` |
| focus and frontmost checks in the integration run | not-exercised | screen locked (com.apple.loginwindow) for every run: screen-state.txt, screen-state-red.txt, screen-state-names.txt, screen-state-redraw.txt |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run"], "blocking": 2, "should_fix": 2, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at e7fb0ed4: 1086 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at e7fb0ed4, lane A (9335/8771), screen locked: 286 PASS, 1 FAIL, 23 not exercised (lock). The FAIL (wheel, sidenav.html, #287, 1 of 3 loads off-screen) is a flake: check_wheel_point alone passed 3 of 3 times with the same ports (wheel-rerun1.txt to wheel-rerun3.txt; load in loadavg*.txt); commented on #340 | pass | `r1-verifier/integration.txt` |
| focus and frontmost checks of the integration run | not-exercised | screen locked (com.apple.loginwindow) before every run: screen-state.txt, screen-state-*.txt |
| tests-untouched: after tests commit 4cb0acf3, test_snapshot.py gains 2 lines, CONTRACT.md's format_snapshot row changes (ruled accepted in DECISIONS.md by this verifier), t_abx.py and other test files unchanged, no merge commit | pass | `r1-verifier/tests-untouched.txt` |
| issue Done-when on the branch: replace mode refused, no mousedown, 3 of 3; reuse mode refused `no longer shows "Product 3"`, no mousedown, 3 of 3; a new snapshot then clicks Product 6; calendar old ref refused 3 of 3 (also integration.txt lines 206-209); SKILL.md step 4 says to snapshot after a redraw | pass | `r1-verifier/redraw-branch.txt` |
| main-vs-branch run of the issue's reproduction (check_redraw): main presses Product 6 and prints ok 3 of 3 and picks 2027-02-22 3 of 3; the branch refuses all 6; replace mode refused on both | pass | `r1-verifier/redraw-main.txt` |

Findings:
- **V355-1** (blocking) Controls whose name never changes are refused on every ref act, and a new snapshot does not help, where main acts. MISSING_WORDS_JS reads only some name sources, so a node that shows other words but not the words of its Chrome-computed name is judged stale. Reproduced on static local pages, main vs branch: (1) an unlabelled <input type=file> after one upload: Chrome names it "Choose File", its value then shows "C:\fakepath\upload.txt", and the second upload is refused with the old ref and with the ref of a snapshot taken after the first upload; main uploads both times. (2) <input type=submit title=...> and <input type=reset title=...> with no value (Chrome names them "Submit"/"Reset"; the title adds other words). (3) a custom element named by ElementInternals ariaLabel ("Play video") with visible text. (4) a button named through element.ariaLabelledByElements ("Delete row"). (5) a word joined from text and CSS ::after ("Item" + "s" = "Items"). The coder's claim that the branch clicks every control main clicks apart from the countdown does not hold beyond its 27-control page. — upload-branch.txt vs upload-main.txt; edges-branch.txt vs edges-main.txt (page: pages/edges.html, script: edges_check.py)
- **V355-2** (blocking) The name is checked only before and after the pacing wait, before the pointer moves. A redraw that lands during the pointer path (about 0.4-0.5 s from first mousemove to mousedown) makes abx press the rewritten row and print ok. On a copy of rerender.html?mode=reuse whose fake fetch takes 1.8-2.2 s (snapshot, click Waterproof, click the old ref of Product 3 at once), the branch pressed Product 6 and printed ok in 11 of 12 loads (the page logs redraw at ~1800-2210 ms, first move ~1810-1840 ms, mousedown ~2180-2360 ms); main did so 12 of 12. This is the issue's own bug (an old ref presses a node that now shows another product and prints ok) on a slower fetch. — race-branch.txt vs race-main.txt (page: pages/race.html, script: edges_check.py:race); race-probe-branch.txt (delays 1000-4000 ms)
- **V355-3** (should-fix) No committed test pins the closed-shadow rule: with closed_shadow returning False the full unit suite still passes 1086, and no t_abx.py page has a closed shadow root. Only the coder's scratch page (evidence, not a test) exercised it. — mutation-closed-shadow.txt
- **V355-4** (should-fix) An act that changes the ref's own text makes the next act on that ref refuse, where main acts: `hover` on a button that shows "Unfollow" while the pointer is on it, then `click` the same ref, is refused; `type` twice into a field whose aria-labelledby names itself (its name includes its value) refuses the second. Refusing matches the issue's rule, but SKILL.md names only a countdown, so an agent does not expect a refusal after its own hover or type. — edges-branch.txt vs edges-main.txt (rows hover-then-click and type-twice)

### rf1-coder — coder (fix wave rf1 after the r1 verifier, burn-down loop 5) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave rf1 after the r1 verifier, burn-down loop 5)", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite with the rf1 change: 1098 passed | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at df72521a, CDP 9341, web 8781, screen locked: 287 PASS, 0 FAIL, 23 not exercised (all lock-forced), exit 0 | pass | `rf1-coder/integration.txt` |
| focus and frontmost checks of the integration run | not-exercised | screen locked (com.apple.loginwindow) before every run: screen-state.txt, screen-state-*.txt |
| tests-untouched: rf1 adds 120 lines to abx/tests/test_stale_ref.py and removes or changes no test line; t_abx.py unchanged; no merge commit (r1's CONTRACT.md row was ruled by the r1 verifier) | pass | `rf1-coder/tests-untouched.txt` |
| issue Done-when in the integration run: checks 287 to 290 (replace and reuse modes refused 3 of 3 with no mousedown, a new snapshot clicks Product 6, the calendar's old ref refused 3 of 3) | pass | `rf1-coder/integration.txt` |
| main-vs-branch, V355-1 page (r1-verifier/pages/edges.html): the fix clicks every control main clicks (value-less Submit and Reset with a title, ElementInternals and element-reflection labels, a word joined from CSS ::after); r1 refused 5 of them; clicks whose point lands on a CSS pseudo-element fail on both trees with COVER_JS's TypeError (#124) | pass | `rf1-coder/after-edges.txt` |
| main-vs-branch, V355-1 upload: a file input uploads twice with the old ref and with a new snapshot's ref, as on main (repro-upload-main.txt); r1 refused the second upload (repro-upload-r1.txt) | pass | `rf1-coder/after-upload.txt` |
| main-vs-branch, V355-2 race (race.html, fetch 1.8 to 2.3 s, click the old ref at once): 30 loads, 26 refused, 3 pressed Product 3, 1 pressed Product 6 with the redraw 5 ms before the mousedown; r1 pressed Product 6 in 10 of 12 (repro-race-r1.txt), main in 12 of 12 (r1-verifier/race-main.txt) | pass | `rf1-coder/after-race.txt` |
| main-vs-branch, plain click on a button that reads Unfollow under the pointer: pressed 3 of 3, as main and r1 (repro-follow-main.txt, repro-follow-r1.txt) | pass | `rf1-coder/after-follow.txt` |
| r1 coder's names page (27 controls named from aria-label, alt, labels, CSS content, hidden text, open and closed shadow roots, title, value, placeholder): the fix clicks 26 and refuses only the countdown Ends in 8s (the r1 tradeoff); main clicks the countdown and fails Step 2: Pay on COVER_JS (#124) (r1-coder/names-main.txt) | pass | `rf1-coder/names-after.txt` |
| the 12 new unit cases against r1's abx: 10 fail for their behaviour, the 2 Unfollow cases pass as r1 presses that button | pass | `rf1-coder/red-r1.txt` |
| four mutations of the fix (no AX read, watch never read, name judged at every press, no check when the watch starts) each fail at least one new case | pass | `rf1-coder/mutations.txt` |
