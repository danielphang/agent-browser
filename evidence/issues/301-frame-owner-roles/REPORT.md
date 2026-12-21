# Frames whose owner element has an ARIA role, and `<object>`/`<embed>` pages (#301)

## What changed

abx now finds the elements that hold frames in the DOM, so `snapshot`, `text`, `wait --text` and `click` reach a
frame whatever AX role Chrome gives its owner element. An ARIA role on an `<iframe>` replaces its AX role (`region`,
`application`, ...), and `<object>` and `<embed>` get `PluginObject` and `EmbeddedObject`. Main kept only `Iframe` and
`IframePresentational`, so it listed none of these frames.

- `Tab.frame_owners` (`abx/abx/page.py`) evaluates `OWNERS_JS[i]` in the abx isolated world, one index at a time,
  over each `<iframe>`, `<frame>`, `<object>` and `<embed>` of a document and its open shadow roots. `DOM.describeNode`
  on each element gives its backend id and frame id.
- `read_frames` (`abx/abx/cli.py`) lists the AX node with an owner's backend id as that frame, and still lists an AX
  `Iframe` node that page script cannot reach (inside a closed shadow root).
- `FRAMES_SEEN_JS` counts those elements that hold a frame, so `text` and `wait --text` look into a page whose only
  frame is an `<object>` or `<embed>`. An `<object>` counts only with a `contentWindow`. An `<embed>` has no
  `contentWindow`, so it counts only while `window.length` exceeds the frames that the document's `<iframe>`, `<frame>`
  and `<object>` elements hold. An SVG frame has no body for `TEXT_JS` to read, so an element whose `type` starts
  with `image/`, or whose SVG document page script can read, does not count. A page whose `<object>` or `<embed>`
  shows an image or an SVG gets no AX read, as on main (fix wave rf1, the r1 verifier's blocking finding V1).
- `OWNERS_JS` leaves out the `<embed type="application/x-google-chrome-pdf">` in which Chrome's PDF viewer shows the
  PDF, so abx still never attaches to the PDF content frame.
- A `t_abx.py` check opens `doc.pdf`, runs `snapshot` and passes when the agent's state records one frame, the
  viewer's. It fails when that `<embed>` is no longer left out (review fix wave rvf1, the reviewer's should-fix RV1).

## Proof it works

| what | main | branch | evidence |
|---|---|---|---|
| roleframes.html in real Chrome 159: `snapshot` and `text` | only the role=none frame | all five frames, each with its button as an `f<k>e<id>` ref | `r1-coder/repro-main.txt`, `r1-coder/repro-branch.txt` |
| `wait --text` on the region and the object frames' text | timeout, exit 1 | exit 0 | same |
| `click` on each frame's button | (no ref to click) | 5 of 5 show `<name> clicked trusted=true` | `r1-coder/repro-branch.txt` |
| `wait --text` and `text` on a page whose only frame is the `<object>` or the `<embed>` | not run | exit 0, text under its `- iframe` line | `r1-coder/repro-branch.txt` |
| `t_abx.py` checks 282-285 (wait, snapshot, text, click on roleframes.html, headed Chrome) | not run | PASS | `r1-coder/integration.txt` lines 164-167 |
| iframe inside a closed shadow root | listed | still listed | `r1-coder/probe-owners.txt`, `r1-coder/edge-branch.txt` |
| PDF tab (`doc.pdf`): frames recorded | the viewer only | the viewer only; `snapshot` and `text` output identical | `r1-coder/pdf-main-vs-branch.txt` |
| frames nested in a same-origin and a cross-site frame, and a role=group iframe added 1.5 s after load | none listed | all listed, waited on and clicked | `r1-coder/nested-late.txt` |
| `text` on a 16 000-element page whose only `<object>` or `<embed>` shows an image: the page's longest main-thread gap | 12 to 13 ms | before rf1: 607 to 638 ms; after rf1: 12 to 13 ms in 19 of 20 runs, one 48 ms (one `FRAMES_SEEN_JS` evaluation takes at most 3.6 ms in the page, `rf1-coder/seen-cost.txt`) | `rf1-coder/stall-before.txt`, `rf1-coder/stall-after.txt` |
| the same with an SVG in an `<object>` | 12 to 14 ms | at 5fd83845: 653 to 681 ms; after rf1: 12 ms in 10 of 10 runs | `rf1-coder/stall-svg-before.txt`, `rf1-coder/stall-after.txt` |
| `t_abx.py` PDF check, trimmed harness run (the launch check, then this check): frames `snapshot` records on `doc.pdf` | not run | the viewer only, PASS; with the PDF `<embed>` exclusion deleted, the viewer and the PDF content frame, FAIL | `rvf1-coder/pdf-check-trimmed-branch.txt`, `rvf1-coder/mutation-pdf-check-mut.txt` |
| roleframes.html after rf1 (headless Chrome 159): `snapshot`, `text`, `wait --text` and `click` on all five frames, and on the pages whose only frame is the `<object>` or the `<embed>` | (see the first rows) | all 26 commands exit 0, 7 of 7 clicks `trusted=true` | `rf1-coder/proof-branch.txt` |

## Decisions made without you

Recorded in DECISIONS.md under "#301: frame owners found in the DOM, read one at a time, with the PDF viewer's own
`<embed>` left out".

- abx does not attach to the PDF content frame. The owner has not ruled on that attach yet (#393), and that issue
  names this fix as one that would make it. A page that holds a PDF in an `<object>` or `<embed>` now gets the PDF
  viewer's frame listed, the kind of frame main attaches to on every PDF tab.
- `frame_owners` reads one index per call, so the walk runs once per owner plus once. A first version read the whole
  array with one by-reference evaluate, and 54 tests failed because their fakes answer every evaluate by value
  (`r1-coder/prototype-suites.txt`). On a scratch page with 16 000 elements and 20 iframes, `snapshot` and `text`
  took about 30 to 50 ms more than on main, against about 0.9 to 1.0 s per command (`r1-coder/timing-big-page.txt`).
  Each index walks the whole document again, so the cost grows with owners × elements: with 100 iframes on 20 000
  elements, `snapshot` takes 1.64 to 1.87 s against 1.46 to 1.55 s on main (`r1-verifier/timing-many.txt`).
  DECISIONS.md now states that cost, and the per-index form stays (the r1 verifier's should-fix V2, fix wave rf1).
- Page script cannot tell an `<embed>` that holds a frame from one that shows an image. With the `window.length` rule,
  `text` and `wait --text` miss a frame that an `<embed>` inside a shadow root holds when the page has no other frame;
  `snapshot` lists it, and main lists it nowhere (`rf1-coder/seen-after.txt`, `_shembed.html`).
- An SVG frame shows no text to `text` or `wait --text`, so they leave out an element with an image `type` and one
  whose SVG document page script can read. A same-origin SVG `<iframe>`, which main counts, so no longer causes an AX
  read there. A cross-site SVG in an `<object>` or `<embed>` with no `type` still counts (`rf1-coder/seen-after.txt`,
  `_svgx.html`). A PDF `<object>` or `<embed>` holds a frame and counts.
- The image `<object>` stub in the rf1 tests now has `type` "", Chrome's value for an `<object>` with no `type`
  attribute (`r2-verifier/contentwindow.txt`). With it, a test fails when `FRAMES_SEEN_JS` counts an `<object>`
  whatever its `contentWindow` (the r2 verifier's should-fix R2-1, fix wave rf2, `rf2-coder/mutations.txt`). The
  change edits one test line that fix wave rf1 added, for the r3 verifier to rule on.
- The PDF check reads the agent's state: `snapshot` prints the same lines with and without the PDF `<embed>`
  exclusion (`rvf1-coder/proto-state-mut.txt`). The PDF spike deferred PDF checks until the owner rules on the attach
  (#364, #393). This check reads no PDF text and holds the behaviour main has today, so DECISIONS.md records it as
  outside that deferral.
- The two duck-typed `FakeTab`s in `abx/tests/test_snapshot.py` gained a `frame_owners` that returns `{}`, in the
  tests commit (added lines only).

## Unproven or not exercised

- Focus checks in `t_abx.py`: the screen was locked in every integration run on this branch (each `screen-state.txt`
  shows `com.apple.loginwindow`), and 23 checks print NOT-EXERCISED in each. The last full run, at 82a8078c, has 283
  PASS and 0 FAIL (`rvf1-verifier/integration.txt`). The diff touches no launch or focus code.
- No full `t_abx.py` run on main was made for comparison. Main was run on the Done-when reproduction
  (`r3-verifier/proof-main.txt`), the big-page stall reproduction (`r3-verifier/stall.txt`), the PDF check
  (`rvf1-verifier/pdf-check-trimmed-main.txt`) and a same-site cross-origin iframe
  (`r2-review/samesite-main-vs-branch.txt`). Main did no better than the branch on the other three. In the stall
  reproduction, the page's longest gap was 11 to 13 ms in all 35 main runs. In 3 of 35 branch runs it was 21 to
  35 ms, under the 100 ms limit the verifier set before the run, and 80 later runs showed none above 13 ms on either
  side (`r3-verifier/stall-reversed.txt`, `r3-verifier/stall-again.txt`).
- `text` and `wait --text` still read the AX tree on a page whose only frame is a cross-site SVG in an untyped
  `<object>` or `<embed>`, and still miss a frame held by an `<embed>` inside a shadow root on a page with no other
  frame (inferred from `rf1-coder/seen-after.txt`; `rf1-coder/edge-after.txt` shows the second). Deferred to #431.
- An ARIA-role `<iframe>`, `<object>` or `<embed>` inside a closed shadow root is still not listed, as on main
  (finding C1, inferred from the mechanism). Added to #396 as a comment.
- One full run (`rf1-coder/integration/integration.txt`) failed the #34 wait-popup check once. Three repeats passed
  (`rf1-coder/flake-wait-popup.txt`), so it counts as a flake and is reported on #340.

## Deferred

The loop ended below its cap, with no blocking or should-fix finding open. The open nits go to follow-up issues, and
DECISIONS.md records the deferral ("#301 gatekeeper: merge with the open nits sent to follow-up issues").

- #431: `text` and `wait --text` misjudge an `<embed>` in a shadow root and a cross-site SVG in an untyped
  `<object>` (coder nits C3 and C4, `rf1-coder/verdict.json`).
- #432: the `frame_owners` docstring does not say why it reads one owner per call, and the `OwnersChrome` fake pins
  that call shape (reviewer nit R2-1, `r2-review/verdict.json`).
- #396 (comment): an ARIA-role frame owner inside a closed shadow root (coder nit C1, `r1-coder/verdict.json`).
- #393: the PDF viewer frame now listed for an `<object>` or `<embed>` PDF (coder nit C2) waits on the owner's
  ruling on the PDF content frame attach.
- The stale line in this report and its missing tables (reviewer nit R2-2) are fixed here.

## Gatekeeper

- Gates: `gates.txt` runs `gate.py` on all ten verdicts. The last verifier (`rvf1-verifier`) and the last reviewer
  (`r2-review`) both gate `pass`.
- Spot check: `rvf1-verifier/integration.txt` ends `SUMMARY: 283 PASS, 0 FAIL, 23 not exercised` with exit 0, and
  lines 165-169 are the four #301 checks and the PDF check, all PASS. `r2-review/samesite-main-vs-branch.txt` shows
  main and the branch each list, print and find the same-site frame with exit 0.
- Test changes: `gatekeeper-tests-untouched.txt` shows no merge commit and removed test lines only in 946ab2f1 and
  ad5511fa. DECISIONS.md rules both ("Ruling: the #301 fix wave's changed lines" and "Ruling: the #301 rf2 fix
  wave's changed line").
- Merge rule: `origin/main` (995b2111) is already in the branch, so `git merge origin/main` was a no-op. The full
  unit suite then passed 1072 tests (`rebased-tests.txt`).

## Checks

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks in t_abx.py (launch frontmost restore, focus steal, new-tab and tabs-journey focus)", "main-vs-branch regression run (full t_abx.py on main)"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests red before the fix: tests commit cbad2941 on main's code, the 15 new owner-role tests fail for the issue's reason (snapshot has no `- iframe "Booking"` line and lists a button-role owner as `- button "Booking" [e14]`; text has no frame sections; click is `stale ref, run snapshot` because no frame was recorded); the closed-shadow-root guard and the two test_snapshot.py FakeTab tests pass | pass | `r1-coder/red.txt` |
| unit suite at f25f2a3c: 1063 passed, exit 0 | pass | `r1-coder/unit.txt` |
| issue proof (unit): for owner AX roles region, application, button, PluginObject and EmbeddedObject, snapshot lists the frames' buttons as f1e9 and f2e3 under `- iframe` lines and records frames FA and FB, text prints both frames' text under those lines, wait --text finds it, click on f1e9 and f2e3 presses inside each frame's button; an <object> with no frame is not listed; an AX Iframe page script cannot reach is still listed | pass | `r1-coder/unit.txt` |
| issue proof (integration, the four #301 checks on roleframes.html: role=region, cross-site role=application, cross-site role=none, <object>, <embed>; and pages whose only frame is the <object> or the <embed>): wait --text, snapshot, text and click all PASS (integration.txt lines 164-167) | pass | `r1-coder/integration.txt` |
| integration t_abx.py at 553e48b8 (lane A, CDP 9335, web 8771, screen locked): 282 PASS, 0 FAIL, 23 not exercised, exit 0; every not-exercised line names the locked screen. Later commits change only a docstring (unit.txt shows that diff) | pass | `r1-coder/integration.txt` |
| issue proof on real Chrome 159 (headless), same fixture: main's snapshot and text show only the role=none frame and wait --text times out for the region and object frames (repro-main.txt); the branch lists all five, prints their text, wait --text finds each, all five clicks show `<name> clicked trusted=true`, and wait finds the <object>/<embed> text on a page with no <iframe> | pass | `r1-coder/repro-branch.txt` |
| tests-untouched at f25f2a3c: git diff cbad2941 -- abx/tests stealth-check/t_abx.py is empty; the tests commit adds 140 lines and removes or changes none | pass | `r1-coder/tests-untouched.txt` |
| focus checks in t_abx.py (launch frontmost restore, focus steal, new-tab and tabs-journey focus) | not-exercised | screen locked: screen-state.txt shows com.apple.loginwindow; integration.txt lists 23 NOT-EXERCISED lines, each naming the locked screen. The diff touches no launch or focus code. |
| main-vs-branch regression run (full t_abx.py on main) | not-exercised | left to the verifier. The coder compared main and the branch on the issue's fixture (repro-main.txt, repro-branch.txt), on PDF pages (pdf-main-vs-branch.txt) and on nested and late frames (nested-late.txt) only. |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks in t_abx.py (launch frontmost restore, focus steal, new-tab and tabs-journey focus)"], "blocking": 1, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 661aff5d: 1063 passed, exit 0 (verifier re-run) | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at 661aff5d (CDP 9341, web 8771-8780, screen locked): 282 PASS, 0 FAIL, 23 not exercised, exit 0; the four #301 checks pass (lines 164-167). A first attempt on web port 8781 stopped with Address already in use because NEWTAB_PORT (web+9 = 8790) collided with the verifier's own ad hoc server; no FAIL there either (integration-branch-try1/NOTE.txt) | pass | `r1-verifier/integration-branch/integration.txt` |
| tests untouched since the tests commit cbad2941: no diff under abx/tests or stealth-check/t_abx.py, no merge commits; the tests commit removes or changes 0 lines, so no DECISIONS.md ruling is needed | pass | `r1-verifier/tests-untouched.txt` |
| issue's Done-when, end to end on stealth-check/www/roleframes.html (headless Chrome 159): snapshot lists each of the role=region, role=application, role=none, <object> and <embed> frames' buttons with f<k>e<id> refs, text prints each frame's text, wait --text finds each, and click on each ref leaves `<name> clicked trusted=true` | pass | `r1-verifier/proof-branch.txt` |
| main-vs-branch run of the same reproduction: main 995b2111 lists only the role=none frame on roleframes.html and times out wait --text for region, app, object and embed (proof-main.txt); on _v301.html (role=document, group, button, img iframes, cross-site <object> and <embed>, an open-shadow role=region iframe and <object>) main lists none and the branch lists, reads, waits on and clicks all 8, and leaves out a display:none <object> and two captcha-URL <object>s (edge-main.txt, edge-branch.txt). PDF tab: same one recorded frame on both sides (pdf-main-vs-branch.txt). The branch does worse than main on one page shape, recorded as finding V1 | pass | `r1-verifier/edge-branch.txt` |
| focus checks in t_abx.py (launch frontmost restore, focus steal, new-tab and tabs-journey focus) | not-exercised | screen locked: integration-branch/screen-state.txt is com.apple.loginwindow; all 23 not-exercised lines in integration-branch/integration.txt name the locked screen. The diff touches no launch or focus code. |

Findings:
- **V1** (blocking) FRAMES_SEEN_JS now counts every visible <object> and <embed>, including ones that hold no frame (an image). On such a page `text`, and each `wait --text` listing, reads the full AX tree, which TELLS B14 limits to pages that show a frame because Chrome builds it on the page's main thread. On a 16 000-element page with one <object data=logo.png>, FRAMES_SEEN_JS is '' on main and '0' on the branch (seen.txt). `abx text` takes 0.88-0.91 s on the branch against 0.14-0.15 s on main, and the page's own 10 ms heartbeat measures a 611-636 ms gap during the branch's `text` against 11-12 ms on main. On the control page with no <object>, both sides measure 11-12 ms (stall-imgobject.txt). The AX read lists nothing there, so the stall buys nothing. — stall-imgobject.txt, seen.txt, pages/_imgobject.html, pages/_imgnone.html, scripts/stall.py
- **V2** (should-fix) frame_owners evaluates `OWNERS_JS[i]` once per index, and each evaluation walks the whole document again (querySelectorAll('*') for shadow roots), so the work grows with owners × elements. On a 20 000-element page with 100 iframes, one walk takes 0.9-1.1 ms in the page and frame_owners takes 158-183 ms in total for 101 walks plus 201 round trips (walk-cost.txt). Across 3 interleaved rounds of 3 runs, `snapshot` takes 1.46-1.55 s on main and 1.64-1.87 s on the branch, and `text` takes 1.42-1.52 s against 1.64-1.72 s (timing-many.txt). The DECISIONS.md entry gives the cost only at 20 iframes (+30 to 50 ms) and does not say how it grows. Each walk runs on the page's main thread in about 1 ms slices, so there is no long task. — walk-cost.txt, timing-many.txt, pages/_many.html, scripts/walk_cost.py, scripts/timing.sh

### rf1-coder — coder (fix wave 1 after verify r1) round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder (fix wave 1 after verify r1)", "failed_checks": [], "not_exercised": ["focus checks in t_abx.py (launch frontmost restore, focus steal, new-tab and tabs-journey focus, abx tabs frontmost) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 257e8c71: 1072 passed, exit 0 (1063 before the fix wave plus 9 new rf1 tests) | pass | `rf1-coder/unit.txt` |
| new tests red before each fix: the first 6 rf1 tests (f89b9ec3) against page.py at 9c9017a2 fail 4 (every page shape with an image <object> or <embed> reads the AX tree), the 2 frame-holding cases pass; the 3 SVG cases (946ab2f1) against page.py at 5fd83845 fail 3, the other 6 pass | pass | `rf1-coder/red.txt` |
| each clause of the final FRAMES_SEEN_JS is pinned by a test: mutations A (window.length > 0 for <embed>), B (<embed> never counts), C (fix reverted), D (SVG counts), E (image type ignored), F (getSVGDocument ignored) each fail 1 to 7 of the 9 rf1 tests; the fix as written passes 9 of 9 (red-svg.txt has the SVG red run) | pass | `rf1-coder/mutations.txt` |
| integration t_abx.py at 257e8c71 (CDP 9347, web 8771-8780, screen locked): 281 PASS, 1 FAIL, 23 not exercised, exit 1; the four #301 checks pass (lines 164-167). The FAIL is the #34 wait-popup check (#149): the server logged no GET for /waitpopup.html?popup=1 (integration/waitpopup-gets.txt), the page has no frame, so FRAMES_SEEN_JS is '' there on main and the branch; 0 of 3 repeats failed (flake-wait-popup.txt). An earlier full run at 5fd83845 (before the SVG change) had 282 PASS, 0 FAIL | pass | `rf1-coder/integration/integration.txt` |
| tests untouched: against the tests commit cbad2941 the branch adds 63 test lines in abx/tests/test_frames.py and removes or changes none; no merge commits. Commit 946ab2f1 edits 8 lines that f89b9ec3 added earlier in this fix wave (noted at the top of the file) | pass | `rf1-coder/tests-untouched.txt` |
| issue's Done-when at 257e8c71 on headless Chrome 159 (roleframes.html and its ?only=object and ?only=embed pages): snapshot lists each frame's button with an f<k>e<id> ref, text prints its text, wait --text finds it, and 7 of 7 clicks leave `<name> clicked trusted=true`; all 26 commands exit 0 | pass | `rf1-coder/proof-branch.txt` |
| main-vs-branch run of V1's reproduction (10 interleaved rounds, 16 000-element pages): `abx text` takes 0.14-0.17 s on both sides, and the page's longest heartbeat gap is 12-15 ms on main and 11-13 ms on the branch in 39 of 40 runs (one 48 ms) on the image <object>, image <embed>, SVG <object> and control pages; before the fix the branch measured 607-638 ms (image, stall-before.txt) and 653-681 ms (SVG at 5fd83845, stall-svg-before.txt). One FRAMES_SEEN_JS evaluation takes at most 3.6 ms in the page on the branch (seen-cost.txt). FRAMES_SEEN_JS on 17 pages for main, the pre-fix branch and the final branch: seen-after.txt | pass | `rf1-coder/stall-after.txt` |
| focus checks in t_abx.py (launch frontmost restore, focus steal, new-tab and tabs-journey focus, abx tabs frontmost) and the #233 prerender check | not-exercised | screen locked: integration/screen-state.txt is com.apple.loginwindow, and all 23 NOT-EXERCISED lines in integration/integration.txt name the locked screen. The fix wave changes FRAMES_SEEN_JS only, no launch or focus code. |

### r2-verifier — verifier round 2

gate: `{"gate": "pass-with-fixes", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks in t_abx.py (launch frontmost restore, focus steal, new-tab and tabs-journey focus, abx tabs frontmost) and the #233 prerender check"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 08f47c56: 1072 passed, exit 0 (verifier re-run) | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at 08f47c56 (CDP 9341, web 8771-8780, screen locked, loadavg 10.61 at start): 282 PASS, 0 FAIL, 23 not exercised, exit 0; the four #301 checks pass (lines 165-168) | pass | `r2-verifier/integration/integration.txt` |
| tests-untouched diff since the tests commit cbad2941: 63 test lines added, 0 removed, no merge commit; within the fix wave, 946ab2f1 changes 8 lines that f89b9ec3 added. Ruled accepted in DECISIONS.md ('Ruling: the #301 fix wave's changed lines in abx/tests/test_frames.py'), with its side effect kept open as R2-1 | pass | `r2-verifier/tests-untouched.txt` |
| issue's Done-when end to end on roleframes.html and its ?only=object / ?only=embed pages (headless Chrome 159): snapshot lists the region, application, none, <object> and <embed> frames' buttons with f<k>e<id> refs, text prints each frame's text, wait --text finds each, and 7 of 7 clicks leave `<name> clicked trusted=true`; 26 of 26 commands exit 0 | pass | `r2-verifier/proof-branch.txt` |
| main-vs-branch regression run. Done-when reproduction on main 995b2111: only the role=none frame is listed, wait --text times out for region, app, object and embed, 1 click of 7 lands (proof-main.txt). V1's reproduction, 5 interleaved rounds on 7 16 000-element pages (typed and untyped image <object>/<embed>, typed and untyped SVG, control): `abx text` takes 0.13-0.17 s on both sides; main's longest gap is 12-14 ms, the branch's 11-12 ms in 30 of 35 runs and 20-49 ms in the other 5, all in round 2 and one of them on the control page with no <object> or <embed>; the pre-fix branch measured 607-638 ms. FRAMES_SEEN_JS is '' on both sides on all 9 pages whose main string is empty (no rendered iframe), and the branch's string covers each frame-holding <object>/<embed> (seen.txt) | pass | `r2-verifier/stall.txt` |
| focus checks in t_abx.py (launch frontmost restore, focus steal, new-tab and tabs-journey focus, abx tabs frontmost) and the #233 prerender check | not-exercised | screen locked: integration/screen-state.txt is com.apple.loginwindow, and all 23 NOT-EXERCISED lines in integration/integration.txt name the locked screen. The fix wave changes FRAMES_SEEN_JS only, no launch or focus code. |

Findings:
- **R2-1** (should-fix) No test pins the V1 fix's own clause. Commit 946ab2f1 gave IMAGE_OBJECT `type: "image/png"`, so the image-type clause alone now keeps the `object` cases out. With `? f.contentWindow` replaced by `? true`, the 9 rf1 tests and all 149 tests in test_frames.py, test_snapshot.py and test_wait_text.py still pass. Chrome gives `type` "" and a null contentWindow for `<object data=_logo.png>` with no type attribute (contentwindow.txt), so on such a page only that clause keeps `text` and `wait --text` from reading the AX tree. The branch's code is right today (seen.txt _uimgobject.html: ''; stall.txt: 11-12 ms), but a later edit could drop the clause and bring V1's 0.6 s stall back with no test failing. — mutation-object-clause.txt, contentwindow.txt, seen.txt

### rf2-coder — coder (fix wave 2 after verify r2) round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder (fix wave 2 after verify r2)", "failed_checks": [], "not_exercised": ["integration t_abx.py", "issue's Done-when end to end and the main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at ad5511fa: 1072 passed, exit 0 | pass | `rf2-coder/unit.txt` |
| tests-untouched diff at ad5511fa against the tests commit cbad2941: 63 test lines added in abx/tests/test_frames.py, no line from cbad2941 or earlier removed or changed, no merge commit. This fix wave's commit ad5511fa changes one line that f89b9ec3 added and 946ab2f1 changed (IMAGE_OBJECT's type, "image/png" to ""), for the r3 verifier to rule | pass | `rf2-coder/tests-untouched.txt` |
| integration t_abx.py | not-exercised | not run: this fix wave changes one stub line in abx/tests/test_frames.py and nothing t_abx.py runs; abx/abx, stealth-check, skills, DESIGN-abx.md and TELLS.md are byte-identical to 08f47c56, where the r2 verifier's run passed 282, failed 0 (unchanged-since-r2.txt; r2-verifier/integration/integration.txt). devel-workflow step 4 asks for it when the change touches browser behaviour |
| issue's Done-when end to end and the main-vs-branch regression run | not-exercised | not run by the coder: the code they exercise is byte-identical to 08f47c56 (unchanged-since-r2.txt), where the r2 verifier's proof-branch.txt, proof-main.txt and stall.txt pass; left to the r3 verifier's regression run |

### r3-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["integration t_abx.py at ef76a62d"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at ef76a62d: 1072 passed, exit 0 (verifier re-run) | pass | `r3-verifier/unit.txt` |
| tests-untouched diff since the tests commit cbad2941: 63 test lines added in abx/tests/test_frames.py, no tests-commit line removed or changed, no merge commit; the rf2 fix wave's ad5511fa changes one line added after the tests commit (IMAGE_OBJECT type "image/png" -> ""), ruled accepted in DECISIONS.md ('Ruling: the #301 rf2 fix wave's changed line'); abx/abx, stealth-check, skills, DESIGN-abx.md and TELLS.md are byte-identical to 08f47c56 | pass | `r3-verifier/tests-untouched.txt` |
| issue's Done-when end to end on roleframes.html and its ?only=object / ?only=embed pages (headless Chrome 159.0.8154.112 on 9343, server.py on 8792): snapshot lists the region, application, none, <object> and <embed> frames' buttons with f<k>e<id> refs, text prints each frame's text, wait --text finds each, and 7 of 7 clicks leave `<name> clicked trusted=true`; 26 of 26 commands exit 0 | pass | `r3-verifier/proof-branch.txt` |
| main-vs-branch regression run, Done-when reproduction on main 995b2111 (origin/main has not moved; abx/ via git archive): only the role=none frame is listed, wait --text times out for region, app, object and embed, 1 click of 7 lands, 14 commands exit 0. Main does no better than the branch on any command | pass | `r3-verifier/proof-main.txt` |
| main-vs-branch regression run, V1's stall reproduction (7 16 000-element pages, 5 interleaved rounds, rule written before the run: a branch gap above 100 ms reopens V1): `abx text` exits 0 in 70 of 70 runs; the page's longest gap is 11-13 ms in all 35 main runs and in 32 of 35 branch runs, and 21, 34 and 35 ms in 3 branch runs, all in round 2. Two follow-up runs on the four pages involved, 5 rounds each, one with the order reversed (stall-reversed.txt) and one in stall.py's own order (stall-again.txt), show 0 of 80 runs above 13 ms on either side, so the round-2 outliers did not repeat (inferred: noise, not the branch's code; FRAMES_SEEN_JS itself costs about 1 ms, rf1-coder/seen-cost.txt) | pass | `r3-verifier/stall.txt` |
| integration t_abx.py at ef76a62d | not-exercised | not rerun: the rf2 fix wave changes one stub line in abx/tests/test_frames.py, which t_abx.py does not run, and abx/abx, stealth-check, skills, DESIGN-abx.md and TELLS.md are byte-identical to 08f47c56 (tests-untouched.txt), where the r2 verifier's run passed 282, failed 0 (../r2-verifier/integration/integration.txt). The screen is also locked (screen-state.txt: com.apple.loginwindow), so its focus checks would be not-exercised in any case |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py at e8b77dca"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at e8b77dca: 1072 passed, exit 0 (reviewer re-run) | pass | `r1-review/unit.txt` |
| tests-untouched diff since tests commit cbad2941: the tests commit adds 140 lines and removes none; later commits change only lines added after it (946ab2f1, ad5511fa), both ruled accepted in DECISIONS.md by the r2 and r3 verifiers; no merge commit | pass | `r1-review/tests-untouched.txt` |
| issue's Done-when proof: read, not rerun. The r3 verifier's run at ef76a62d shows snapshot refs, text, wait --text and trusted clicks for all five frames and the ?only=object / ?only=embed pages (26 of 26 commands exit 0). abx/abx, stealth-check, skills, DESIGN-abx.md and TELLS.md are byte-identical from 08f47c56 to HEAD e8b77dca (unchanged-since-proof.txt) | pass | `r1-review/../r3-verifier/proof-branch.txt` |
| integration t_abx.py at e8b77dca | not-exercised | not rerun by the reviewer: the code t_abx.py runs is byte-identical to 08f47c56 (unchanged-since-proof.txt), where the r2 verifier's run passed 282, failed 0 (../r2-verifier/integration/integration.txt). Screen locked now (screen-state.txt: com.apple.loginwindow) |

Findings:
- **RV1** (should-fix) No test guards the PDF exclusion in OWNERS_JS (`embed:not([type="application/x-google-chrome-pdf"])`). DECISIONS.md (#301, choice 1) says abx must not attach to the PDF content frame until the owner rules on #393 (open, needs-user). With the `:not(...)` clause deleted, the full unit suite still passes 1072 of 1072. SeenChrome's fake querySelectorAll drops everything after ':' in a selector, and t_abx.py has no PDF check (#364 deferred them). A later edit to the selector would make `snapshot` attach to the PDF content frame, the attach #393 has not ruled on, and nothing would fail. — mutation-pdf-embed.txt; r1-coder/pdf-main-vs-branch.txt shows the behaviour today: one recorded frame (the chrome-extension viewer) on a PDF tab, on main and on the branch

### rvf1-coder — coder (review fix wave 1 after review r1) round 1

gate: `{"gate": "pass", "stage": "07-review-fix", "round": 1, "role": "coder (review fix wave 1 after review r1)", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "focus checks in t_abx.py (launch frontmost restore, focus steal, new-tab and tabs-journey focus, abx tabs frontmost) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 12de61fa: 1072 passed, exit 0 | pass | `rvf1-coder/unit.txt` |
| integration t_abx.py at 12de61fa (CDP 9345, web 8780, screen locked, loadavg 3.59 at start): 283 PASS, 0 FAIL, 23 not exercised, exit 0. The new PDF check passes (line 169: one recorded frame, the viewer's chrome-extension:// frame, after the PDF content frame was made) | pass | `rvf1-coder/integration.txt` |
| issue's proof: the four #301 Done-when checks on roleframes.html (wait --text, snapshot, text, click inside the region, application, none, <object> and <embed> frames) pass at 12de61fa (integration.txt lines 165-168) | pass | `rvf1-coder/integration.txt` |
| tests-untouched: commit 12de61fa adds 24 lines to stealth-check/t_abx.py and removes or changes none; no merge commit on the branch; the earlier changed test lines (946ab2f1, ad5511fa) are ruled in DECISIONS.md | pass | `rvf1-coder/tests-untouched.txt` |
| main-vs-branch regression run | not-exercised | not rerun: this round adds one t_abx.py check and no abx code (unchanged-code.txt). The code is byte-identical to 08f47c56, where the r2 and r3 verifiers ran the Done-when reproduction on main and the branch (../r3-verifier/proof-main.txt, proof-branch.txt). Main records the same one frame on a PDF tab (../r1-coder/pdf-main-vs-branch.txt), so the new check is expected to pass on main too (inferred, not run) |
| focus checks in t_abx.py (launch frontmost restore, focus steal, new-tab and tabs-journey focus, abx tabs frontmost) and the #233 prerender check | not-exercised | screen locked: screen-state.txt is com.apple.loginwindow, and all 23 NOT-EXERCISED lines in integration.txt name the locked screen. This round touches no launch or focus code |

### rvf1-verifier — verifier (re-check after review fix wave 1) round 1

gate: `{"gate": "pass", "stage": "07-review-fix-verify", "round": 1, "role": "verifier (re-check after review fix wave 1)", "failed_checks": [], "not_exercised": ["focus checks in t_abx.py (launch frontmost restore, focus steal, tabs and tabs-journey focus) and the #233 prerender check"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 82a8078c: 1072 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| integration t_abx.py at 82a8078c (CDP 9347, web 8792, loadavg 4.52 at start, screen locked): 283 PASS, 0 FAIL, 23 NOT-EXERCISED (each names the locked screen), exit 0. The new PDF check passes at line 169 | pass | `rvf1-verifier/integration.txt` |
| issue's proof: the #301 Done-when checks on roleframes.html (wait --text, snapshot, text, click inside the five frames) pass at 82a8078c (integration.txt lines 165-168) | pass | `rvf1-verifier/integration.txt` |
| tests-untouched for the fix wave b1dc7fc9..HEAD: stealth-check/t_abx.py +24 -0, abx/tests unchanged, 0 removed or changed test lines, no merge commit on the branch (HEAD contains origin/main 995b2111); non-evidence changes are DECISIONS.md and t_abx.py only | pass | `rvf1-verifier/tests-untouched.txt` |
| main-vs-branch regression run of the new check: trimmed harness (launch + check_pdf_frames) with main's abx/abx (995b2111) passes, the same as with the branch's abx/abx; recorded frames are identical, one chrome-extension:// viewer frame | pass | `rvf1-verifier/pdf-check-trimmed-main.txt` |
| focus checks in t_abx.py (launch frontmost restore, focus steal, tabs and tabs-journey focus) and the #233 prerender check | not-exercised | screen locked: screen-state.txt is com.apple.loginwindow; all 23 NOT-EXERCISED lines in integration.txt name the lock. The fix wave touches no launch or focus code (tests-untouched.txt, non-evidence files) |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration t_abx.py at 8e1cc038"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 8e1cc038: 1072 passed, exit 0 (reviewer re-run) | pass | `r2-review/unit.txt` |
| tests-untouched since tests commit cbad2941: cbad2941..HEAD adds 87 test lines and removes none; the lines 946ab2f1 and ad5511fa remove were all added after cbad2941 (in f89b9ec3) and both changes are ruled accepted in DECISIONS.md; 12de61fa only adds lines; no merge commit | pass | `r2-review/tests-untouched.txt` |
| issue's Done-when proof: read, not rerun. rvf1-verifier's full t_abx.py run at 82a8078c passes checks 282-285 (wait --text, snapshot f<k>e<id> refs, text sections and trusted clicks for the region, application, none, <object> and <embed> frames, plus the ?only=object / ?only=embed pages) and the PDF check 286; summary 283 PASS, 0 FAIL, 23 not exercised. Since 12de61fa only DECISIONS.md and evidence changed, and abx/abx is byte-identical to 08f47c56 | pass | `r2-review/../rvf1-verifier/integration.txt` |
| main-vs-branch regression run on a same-site, cross-origin (in-process) iframe, a case no earlier round ran: FRAMES_SEEN_JS now calls getSVGDocument() on each owner; main and branch both list the frame in snapshot, print its text and find it with wait --text (exit 0 for all 8 commands) | pass | `r2-review/samesite-main-vs-branch.txt` |
| integration t_abx.py at 8e1cc038 | not-exercised | not rerun by the reviewer: the code t_abx.py runs is unchanged since 12de61fa (unchanged-since-proof.txt), where rvf1-verifier's run at 82a8078c passed 283, failed 0 (../rvf1-verifier/integration.txt). Screen locked now (screen-state.txt: com.apple.loginwindow), so its focus checks would be not-exercised anyway |
