# #355 A ref from before an in-place redraw refuses, or presses the item it named

The round 1 coder wrote this report at `dab75310`. The fix wave after the round 1 verifier (rf1) updated it at
`df72521a`, and the fix wave after the round 2 verifier (rf2) at `a86e6d56` (tests commit `4cb0acf3`, rf2's added
tests `dc76f690`, base `17418195`, which is `origin/main`).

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
- `Tab.click_node` (`click`, `select`, `upload`, `hover`, and `type` when it clicks the ref's own node) judges the
  name again before any input, and once more when the pointer is on the node, before the press. When the node shows
  another name there, the pointer goes back to the point its move started from and waits up to 1 s for the
  snapshot's name. A redraw stays, and the ref is refused with nothing pressed. A hover label undoes (a "Following"
  button that reads "Unfollow" under the pointer, set by its own hover or by its card's), and the pointer comes back
  and presses the node while it shows the snapshot's name or the label it showed the first time (rf2). This replaced
  the watch from the first fix wave (rf1), which told the two apart by the page's task order and got both wrong.
- `stealth-check/www/rerender.html` lists Product 1 to 10 under a Waterproof filter. After a 500 ms fake fetch the
  filter replaces every row node (`?mode=replace`) or rewrites the row nodes in place (`?mode=reuse`), so the old ref
  of Product 3 names the node that shows Product 6.
- `stealth-check/t_abx.py` gets `check_redraw`, checks 287 to 290: both modes, a new snapshot as the way on, and the
  calendar case found during the popup calendar work (#358): on `calendar.html`, the ref of January 18th after Next
  month. The second fix wave (rf2) adds `check_redraw_pointer`, checks 291 and 292: `follow.html` (the r2 verifier's six
  buttons that relabel under the pointer at different times) and `arrival.html` (a list redraw in a task already due as
  the pointer comes over the old ref's row).
- `skills/browser/SKILL.md` says to snapshot again after a redraw, shows both new errors, says what to do about a
  control whose text changes by itself, and (rf1) says to snapshot again after a `hover` or `type` that changes the
  element's own text. `DESIGN-abx.md`, `TELLS.md` (B14), `DECISIONS.md` and the `format_snapshot` row of
  `abx/tests/CONTRACT.md` follow.

## Proof

- **Red.** At the tests commit, with main's abx, 9 new unit tests fail: abx pressed the rewritten row
  (`r1-coder/red.txt`). Of the first integration checks, the reuse mode presses Product 6 and prints `ok`, and the
  calendar picks 2027-02-22, 3 of 3 loads each (`r1-coder/red-integration.txt`). The unit cases the second fix wave adds
  fail at the rf1 head or at the rf2 commit before each one (`rf2-coder/red.txt`, `rf2-coder/red-press.txt`), and so do
  checks 291 to 293 (`rf2-coder/red-pointer-head.txt`, `rf2-coder/red-press-dc5a8740.txt`).
- **The issue's proof.** `mode=replace`: exit 1 `stale ref`, no mousedown, no link click logged, 3 of 3 fresh
  loads. `mode=reuse`: exit 1 `stale ref, run snapshot (eN no longer shows "Product 3")`, no mousedown, no link
  click logged, 3 of 3. A new snapshot then clicks Product 6 in all 6 loads. The calendar's old ref is refused 3 of 3
  (checks 287 to 290 in `rf2-coder/integration.txt`).
- **Hover labels (rf2, finding V355-r2-1).** On the r2 verifier's `hover.html`, six "Following" buttons read
  "Unfollow" under the pointer, relabelled in the pointer's own event, after a zero timer, a MessageChannel message,
  an animation frame or a 50 ms timer, or by the hover of their card. The fix presses all 18 (6 buttons, 3 loads),
  as main does (`rf2-coder/after3-hover.txt`, `r2-verifier/hover-main.txt`); the rf1 head refused 12 of them
  (`rf2-coder/repro-hover-head.txt`). Check 291 runs the same six on `follow.html`. Each such click takes 3.04 s on
  average against 2.19 s on main: the move back and the return (`rf2-coder/click-times.txt`).
- **A redraw as the pointer arrives (rf2, finding V355-r2-2).** On `arrival.html` the rewrite runs in a task already
  due as the pointer comes over the old ref's row. The rf1 head and main press Product 6 and print `ok` 3 of 3
  (`rf2-coder/repro-arrival-head.txt`, `rf2-coder/repro-arrival-main.txt`); the fix refuses 3 of 3, with no mousedown
  (check 292, `rf2-coder/after3-rf2-checks.txt`).
- **The r2 verifier's race** (`race-over.html`: snapshot, tick Waterproof, at once click the old ref of Product 3;
  fetch 2.2 to 2.28 s). With the fix, 60 loads: 39 refused, 14 pressed Product 3, 7 pressed Product 6 with the redraw
  after the mousedown, and none pressed Product 6 with `ok` after a redraw before the mousedown. One of the 39 is the
  note at work: the redraw landed 2 ms before the mousedown, and abx said it pressed the rewritten row
  (`rf2-coder/after3-raceover.txt`, counted by `rf2-coder/race_summary.py`). The rf1 head pressed Product 6 with `ok`
  after a redraw before the mousedown in 2 of 60 (`r2-verifier/raceover-branch.txt`), main in 8 of 10
  (`r2-verifier/race-main.txt`). The move back alone left 3 of 60 at 1 to 2 ms (`rf2-coder/after-raceover.txt`), and
  a note armed by a separate call left 2 of 60 at 6 to 7 ms (`rf2-coder/after2-raceover.txt`).
- **The press window (rf2).** On `arrival.html?when=press` the page rewrites the row in its own pointerdown listener,
  after abx's last look and before the press reaches the row. The fix exits 1 with `stale ref, run snapshot (eN no
  longer showed "Product 3" when abx pressed it)` 3 of 3, and the page logs the click on Product 6 (check 293,
  `rf2-coder/after3-rf2-checks.txt`); `dc5a8740` and main print `ok` (`rf2-coder/red-press-dc5a8740.txt`,
  `rf2-coder/red-press-main.txt`).
- **Mutations.** Seven mutations of the rf2 code each fail at least one unit case. The eighth, a note that never
  listens, passes the unit fakes and fails check 293 in real Chrome (`rf2-coder/mutations.txt`,
  `rf2-coder/mutation-m8-check293.txt`).
- **Names page script cannot read (rf1, finding V355-1).** The branch clicks every static control main clicks on the
  r1 verifier's page, and a file input uploads twice (`rf1-coder/after-edges.txt`, `rf1-coder/after-upload.txt`).
  rf2 does not change that path.
- **A press that closes its tab (rf2).** The first full run, at `33945d4e`, failed the #146 check of a click whose
  tab closes itself: the read of the note after the press met the closed tab and ended the act with an empty error
  (`rf2-coder/integration-33945d4e.txt`). A closed tab now ends the press as before; the check passes alone
  (`rf2-coder/after-close.txt`) and a unit test pins it (red at `33945d4e`: `rf2-coder/red-close.txt`). The same run's
  settings FAIL passed 3 of 3 alone, a flake, commented on #340 (`rf2-coder/settings-rerun1.txt` to `3`).
- **Full integration run** at `a86e6d56`: 289 PASS, 1 FAIL, 23 not exercised (all forced by the screen
  lock). The FAIL, the wait-popup check (#34), passed 3 of 3 alone, a flake, commented on #340
  (`rf2-coder/waitpopup-rerun1.txt` to `3`); the r2 verifier saw it fail once too (`rf2-coder/integration.txt`).
- **Unit suite** at `a86e6d56`: 1112 passed (`rf2-coder/unit.txt`).
- **Test lines.** The second fix wave adds tests and changes two in `abx/tests/test_stale_ref.py` (`dc5a8740`): the
  `Redrawing` fake loses its model of the deleted watch, and the "Unfollow" button test uses a label that undoes when
  the pointer leaves. The next verifier rules on them (`DECISIONS.md`, `rf2-coder/tests-untouched.txt`).

## Unproven or not exercised

- Focus checks: the screen was locked for every run (`rf2-coder/screen-state*.txt`).
- No real site was used. Frame refs rewritten in place are proven by unit tests only.
- A redraw after the mousedown and before the click still gets the rewritten row clicked with `ok` (7 of 60 loads
  of the race); main does the same.
- A redraw in the press window when the press loads a new page: the new document drops the note, so abx prints
  `ok`. Not reproduced.
- A control whose name changes by itself is refused once it has changed; main presses it. So is a node whose hover
  change stays after the pointer leaves, and a ref after the agent's own `hover` or `type` changed its text (SKILL.md
  says to snapshot again). Extra words never refuse, so a row rewritten from "Product 3" to "Product 3 Pro" is still
  pressed, as on main.
- A page listener for `pointerdown` on the window, added before abx's, that changes the node's name for good makes
  abx report the press as a redraw. Not reproduced.

## Decisions made without you
 The three #355 entries in `DECISIONS.md` record them. The second fix wave's: the move back to the start of the
pointer's move as the test that tells a hover label from a redraw, its cost of about 0.85 s per click on a relabelling
button, the refusal of a hover change that stays, the note of what the press reached (one call with the last look), and
the two test edits.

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

### r2-verifier — verifier (narrowed round after fix wave rf1, burn-down loop 5) round 2

gate: `{"gate": "fail", "stage": "06-verify", "round": 2, "role": "verifier (narrowed round after fix wave rf1, burn-down loop 5)", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run"], "blocking": 2, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at ebbb1033 (code at df72521a): 1098 passed | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at ebbb1033, CDP 9343 / web 8783, screen locked: 286 PASS, 1 FAIL, 23 not exercised (lock). The FAIL (wait popup adopted by the next command, #34) is outside the diff and passed 3 of 3 alone with the same ports (waitpopup-rerun1.txt to 3; load in loadavg*.txt): a flake, commented on #340 | pass | `r2-verifier/integration.txt` |
| focus and frontmost checks of the integration run | not-exercised | screen locked (com.apple.loginwindow) before every run: screen-state.txt, screen-state-*.txt |
| tests-untouched: since tests commit 4cb0acf3 no merge commit; the fix wave adds 120 lines to test_stale_ref.py and removes or changes none; the one changed line since the tests commit (CONTRACT.md format_snapshot row) was ruled by the r1 verifier in DECISIONS.md | pass | `r2-verifier/tests-untouched.txt` |
| issue Done-when on the branch (check_redraw): replace mode refused 3 of 3, reuse mode refused `no longer shows "Product 3"` 3 of 3, a new snapshot then clicks Product 6, calendar old ref refused 3 of 3 | pass | `r2-verifier/redraw-branch.txt` |
| main-vs-branch run of the issue's reproduction: main (4cb0acf3 tree) presses Product 6 and prints ok 3 of 3 and picks 2027-02-22 3 of 3; the branch refuses all 6 | pass | `r2-verifier/redraw-main.txt` |

Findings:
- **V355-r2-1** (blocking) A plain `click` on a button that relabels itself after the pointer arrives, in a task after the mouseover task, is refused on every load where main presses it. On pages/hover.html ("Following X" reads "Unfollow X" under the pointer), main pressed all 6 buttons 3 of 3. The branch refused 4 of them 3 of 3 with `stale ref, run snapshot (eN no longer shows "Following X")`: relabel by setTimeout 0, by a MessageChannel task, by setTimeout 50 ms, and by the mouseenter of the card around the button. The same-task and requestAnimationFrame relabels are pressed. Inferred, not run: React 18 renders a mouseenter state update in a Scheduler (MessageChannel) task, so a React hover relabel would take the refused path. r1's head checked only before the move and would press these; the fix wave added the refusal. SKILL.md's new sentence covers a hover followed by a click, not a single click. — hover-branch.txt vs hover-main.txt (page: pages/hover.html, script: hover_check.py); follow-branch.txt/follow-main.txt show the same-task relabel still pressed
- **V355-r2-2** (blocking) A redraw in a page task that was already due when the pointer came over the node runs before the watch's setTimeout 0 marks it settled, so the watch ignores it and the press goes to the rewritten row with `ok`, tens of ms later. On pages/race-over.html (race.html that also logs over3, when the pointer first came over the old ref's row), 2 of 60 loads pressed Product 6 and printed ok with over3=2201 redrawn=2201 down=2237 and over3=2249 redrawn=2251 down=2324; race2-branch.txt has one more at redrawn=2268 down=2370 (102 ms) and one at 2 ms (redrawn=2241 down=2243). Over 130 branch loads at 1.8-2.3 s fetches: 4 pressed Product 6 with the redraw before the mousedown; race-branch.txt alone had 0 of 30. Main pressed Product 6 in 8 of 10 (race-main.txt). The rf1 DECISIONS entry lists this gap as left uncaught; by the Severity definition it is the issue's own bug (abx presses a node that shows another product and prints ok) and it is not the few-ms check-to-press window. — race-counts.txt (counts per file); raceover-branch.txt (rows with over3), race2-branch.txt, race-branch.txt, race-main.txt; pages/race-over.html, race_over.py

### rf2-coder — coder (fix wave rf2 after the r2 verifier, burn-down loop 5) round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder (fix wave rf2 after the r2 verifier, burn-down loop 5)", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run"], "blocking": 0, "should_fix": 0, "nit": 4, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at a86e6d56: 1112 passed | pass | `rf2-coder/unit.txt` |
| integration t_abx.py at a86e6d56, CDP 9344, web 8784, screen locked: 289 PASS, 1 FAIL, 23 not exercised (all forced by the lock), exit 1. The FAIL (wait popup adopted by the next command, #34) is outside the diff, failed once at df72521a in the r2 verifier run too, and passed 3 of 3 alone with the same ports (waitpopup-rerun1.txt to waitpopup-rerun3.txt; load in loadavg*.txt): a flake, commented on #340. Checks 287 to 293 pass (lines 206 to 212) | pass | `rf2-coder/integration.txt` |
| focus and frontmost checks of the integration run | not-exercised | screen locked (com.apple.loginwindow) before every run: screen-state.txt, screen-state-*.txt |
| tests-untouched: since tests commit 4cb0acf3 no merge commit; rf2 adds lines in dc76f690, 91d7334e, 2cc60ce9 and b250c36b, and dc5a8740 changes two things in abx/tests/test_stale_ref.py (the Redrawing fake loses its model of rf1's deleted watch; the Unfollow button test uses a label that undoes when the pointer leaves, its assertions unchanged), for the next verifier to rule (DECISIONS.md, #355 rf2 entry; finding C355-rf2-1) | pass | `rf2-coder/tests-untouched.txt` |
| issue Done-when in the integration run: checks 287 to 290 (replace and reuse modes refused 3 of 3 with no mousedown, a new snapshot clicks Product 6, the calendar's old ref refused 3 of 3) | pass | `rf2-coder/integration.txt` |
| main-vs-branch, V355-r2-1 (the r2 verifier's hover_check.py on pages/hover.html): the fix presses all 6 relabelling buttons on 3 loads (18 of 18), as main does (../r2-verifier/hover-main.txt); the rf1 head refused 12 of 18 (repro-hover-head.txt) | pass | `rf2-coder/after3-hover.txt` |
| main-vs-branch, V355-r2-2 made certain (arrival.html, a redraw in a task already due as the pointer comes over the old ref's row): the fix refuses 3 of 3 with no mousedown (check 292); the rf1 head and main press Product 6 and print ok 3 of 3 (repro-arrival-head.txt, repro-arrival-main.txt, red-pointer-head.txt, red-pointer-main.txt) | pass | `rf2-coder/after3-rf2-checks.txt` |
| main-vs-branch, V355-r2-2 race (the r2 verifier's race_over.py, delays 2200 to 2280 ms, 60 loads): 0 pressed Product 6 with ok after a redraw before the mousedown (rf1 head 2 of 60, ../r2-verifier/raceover-branch.txt; main 8 of 10, ../r2-verifier/race-main.txt); 39 refused, one of them by the press note (redraw 2 ms before the mousedown); 14 pressed Product 3; 7 pressed Product 6 with the redraw after the mousedown, as main does (counted by race_summary.py) | pass | `rf2-coder/after3-raceover.txt` |
| the press window (arrival.html?when=press, a rewrite in the page's own pointerdown listener after abx's last look): the fix exits 1 `stale ref, run snapshot (eN no longer showed "Product 3" when abx pressed it)` 3 of 3 and the page logs the click on Product 6 (check 293); dc5a8740 and main print ok 3 of 3 (red-press-dc5a8740.txt, red-press-main.txt) | pass | `rf2-coder/after3-rf2-checks.txt` |
| the #146 close check (a click whose tab closes itself) alone at a86e6d56: both close checks pass. It failed in the first full run, at 33945d4e (integration-33945d4e.txt), because this round's read of the note after the press met the closed tab; a86e6d56 returns there, and a unit test of it is red at 33945d4e (red-close.txt) | pass | `rf2-coder/after-close.txt` |
| red first: the new unit cases fail at the rf1 head or at the rf2 commit before each (red.txt, red-press.txt); checks 291 and 292 fail at the rf1 head, 292 with main's abx (red-pointer-head.txt, red-pointer-main.txt); check 293 fails at dc5a8740 and with main's abx | pass | `rf2-coder/red.txt` |
| mutations at 33945d4e: M1 to M7 each fail at least one unit case; M8 (the note never listens) passes the unit fakes and fails check 293 in real Chrome (mutation-m8-check293.txt) | pass | `rf2-coder/mutations.txt` |
