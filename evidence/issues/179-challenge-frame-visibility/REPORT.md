# #179 — challenge detection judges captcha frames by what a person can see

**Status: left open, PR #253 back to draft (gatekeeper, loop 4, at the verify-loop cap).** The merge rule does not
hold. (1) The last verifier verdict (`r3-verifier/verdict.json`, gate fail) has one open `blocking` finding and one
failed check, both V2-open: the issue's Done-when says `abx open` exits 3 on its shadow-root stand-in, a same-origin
`/px-cdn/frame.html` in a closed shadow root; it exits 0, as on main (`r3-verifier/cli-table.txt` rows 3-6). Severity
(c) makes that blocking until someone with the authority restates the Done-when item. (2) No reviewer has read the
final diff. The gatekeeper did not restate the Done-when: that would turn a failing check green by changing what it
asks, which is the user's call. The question for the user is below. Everything else holds at ff2d8fa.

**Question for the user (issue labelled `needs-user`).** Accept this restatement of the Done-when item? `abx open`
exits 3 for an out-of-process captcha frame in a closed shadow root (`t_abx.py` 137, passes), and `abx snapshot` exits
3 for an in-process one (`t_abx.py` 141, passes); `abx open` on an in-process one stays at exit 0, as on main. An act
would see it only with an AX read on every look (TELLS B14, ruled blocking in #167 rf1) or `Page.getFrameTree`
(off the allowlist, rejected in #9); rf2 measured that page script has no present-tense signal to gate the AX read on
(`rf2-coder/signals.txt`). If yes: record the ruling in DECISIONS.md, run one reviewer round on the diff, then merge.
If no: the item needs a design for acts (tier high).

**Outcome of the code.** A captcha frame a person can see, now or by scrolling to it, makes abx hand off (exit 3) even
inside an open or closed shadow root: on every look when it is out of process (a vendor's frame is another site), and on
`snapshot` also when it is of the page's own site. A vendor frame nobody can see (in a `visibility:hidden` box, or
parked wholly above or left of the page, in the page or in a `position:fixed` box) no longer does; one in a fixed box
that moves with the page (its containing block is a transformed box) still does (rf2). An act reads the AX tree only
while the page has more out-of-process vendor frames than page script lists `<iframe>`s with a vendor src.

## Final verification (r3 verifier at ff2d8fa; gatekeeper re-checks in `gates.txt`)
- Unit: 667 passed (`r3-verifier/unit.txt`).
- Integration, lane A: 144 PASS, 0 FAIL, 5 focus checks not exercised, screen locked (`r3-verifier/integration.txt`,
  `r3-verifier/screen-state-integration.txt`); every #179 check 137-144 passes.
- Main vs branch, `abx open`/`snapshot` exit codes on 24 local pages under main, r2 head and branch
  (`r3-verifier/cli-main-vs-branch.txt`, tabulated in `cli-table.txt`): no page where main hands off on a frame a
  person can reach and the branch does not; every main 3 / branch 0 row is a hidden or parked frame. R2-1 fixed.
- Tests: no removed or changed test line after the tests commit 63c8949, no merge commits; the one changed line in
  63c8949 (CONTRACT.md `detect_challenge` row) is ruled accepted (DECISIONS.md, r1 verifier). Re-run by the
  gatekeeper in `gates.txt`.
- Failed: the issue's Done-when as written (V2-open, above).

## What changed
- `abx/abx/page.py`: `FRAME_JS` measures one `<iframe>`: size; rendered and not `visibility:hidden`; where its box
  ends on the page with every scroll that moves it undone (a `position:fixed` box moves only with its containing
  block, its `offsetParent`, null for the viewport: rf1, rf2). `FRAMES_JS` runs it on
  every `<iframe>` in the document and its open shadow roots. `detect_challenge` counts a vendor frame only when it is
  ≥ 30×30, visible and not wholly above or left of the page; a frame given without the new facts counts as seen.
  `Tab.challenge` (every act's look and `snapshot`'s): `Target.getTargets` names the document's out-of-process vendor
  frames; only when they outnumber the listed `<iframe>`s with a vendor src is the AX tree read, and each vendor
  frame's `<iframe>`, found by `DOM.describeNode` frame id (never by URL, rf1), is measured. Never attached to or read.
- `abx/abx/cli.py` (rf1): `read_frames` also returns the captcha/vendor frames it skips; `snapshot`'s challenge check
  measures each one's `<iframe>` with `FRAME_JS` (the issue's proposed hand-over). No new CDP method.
- Docs: `DESIGN-abx.md` (Challenge / block detection), `TELLS.md` B13/B14, `skills/browser/SKILL.md` (one line),
  `abx/tests/CONTRACT.md` (`detect_challenge` row), `DECISIONS.md` (r1, rf1 and rf2 entries).
- Tests: r1 commit 63c8949 (`test_snapshot.py`, `test_frames.py`, `test_challenge_frames.py`, `t_abx.py` 137-140,
  `stealth-check/www/vendorframe.html`); rf1 commit 150a02e, added lines only (a hidden copy with the same URL; a listed
  frame whose URL changed reads no AX tree; the in-process closed-root frame measured on `snapshot`; `t_abx.py`
  141-143; `vendorframe.html` `?hide=fixed`, `?dup=1`); rf2 commit 8a8b382, added lines only (`t_abx.py` 144;
  `vendorframe.html?hide=transformed`).

## Proof it works
- rf2, R2-1 (a fixed box inside a transformed box moves with the page): before the fix `cbfixed.html` four ways and
  `vendorframe.html?hide=transformed` exit 0 on `open` and `snapshot`, main 3 (`rf2-coder/repro-before.txt`); after
  it they exit 3, and the frame measures where it ends at scroll 0 (bottom 562, was -2437; `rf2-coder/geometry.txt`).
  Viewport-fixed parked frames stay at 0. `offsetParent` matches whether a fixed box moves with the page on 24 styles
  plus a transformed `<body>` and `<html>` in Chrome 158 (`rf2-coder/offsetparent.txt`).
- rf2, `abx open` / `abx snapshot` on 19 local pages, main vs branch at b9631ba (`rf2-coder/cli-main-vs-branch.txt`):
  every page where main hands off on a frame a person can reach still hands off; the branch differs only on hidden or
  parked frames (0) and closed-root frames (3).
- Integration, lane A, at b9631ba (`rf2-coder/integration.txt`): 143 PASS; checks 137-144 pass (144: a captcha in a
  fixed box inside a transformed box, page scrolled 15 000 px, hands off on `open` and `snapshot`, in the page and in
  a closed root); red at the tests commit 8a8b382: 144 the only FAIL (`rf2-coder/integration-red.txt`). One FAIL at
  b9631ba is the #34 wait-popup check, flaky on main (#149), which passed in the red run. Unit: 667 passed.
- rf1, real Chrome 158, main vs branch, `Tab.challenge()` three times on 30 local pages with AX-read counts and the
  page's own heartbeat gap (`rf1-coder/looks-main-vs-branch.txt`): every frame a person can reach that main flags is
  still flagged; closed- and open-shadow-root frames now are; hidden, parked and fixed-parked frames are not. A shown
  closed-root frame with a hidden same-URL copy hands off (r1 missed it). A listed frame whose URL changed reads no AX
  tree: 13 ms longest gap on 16 000 elements, main 12 ms (r1: 220 ms, `rf1-coder/repro-before.txt`).
- rf1, `abx open` / `abx snapshot` exit codes, main vs branch (`rf1-coder/cli-main-vs-branch.txt`): the issue's
  in-process closed-root stand-in exits 3 on `snapshot` (main 0); same-URL copies 3/3; hidden badge, URL-changed
  hidden frame, fixed-parked frames 0/0 (main 3/3); out-of-process closed root 3/3 (main 0/0).
- Integration, lane A, at 3ac31aa (`rf1-coder/integration.txt`): 143 PASS, 0 FAIL; checks 137-143 pass (141: the
  in-process closed-root frame hands off on `snapshot`; 142: a hidden same-URL copy hides nothing; 143: a frame parked in
  a fixed box stays off the page scrolled 15 000 px down).
- Unit: 667 passed at 3ac31aa (`rf1-coder/unit.txt`); red at the rf1 tests commit: 4 failed (`rf1-coder/red.txt`).

## Unproven or not exercised
- `abx open` on a vendor frame of the page's own site inside a closed shadow root (the issue's in-process stand-in):
  exit 0, as on main. An act sees it only with an AX read on every look (TELLS B14) or a method off the allowlist;
  `snapshot` hands it off. Restating that Done-when item is the user's call (question at the top). rf2
  measured that page script has no present-tense signal of such a frame to gate an AX read on (`rf2-coder/signals.txt`:
  `window.length` 0 with it there; its resource-timing entry outlives it).
- A slotted fixed box whose containing block is inside the host's closed shadow root: `offsetParent` gives `<body>`,
  so a scroll box between them is not undone (`rf2-coder/offsetparent.txt`). No such captcha seen.
- Focus/frontmost checks: screen locked during every integration run (`screen-state*.txt`). The diff does not touch
  launch or focus code.
- Code review: no reviewer round ran on the final diff (merge rule 2 not met).
- Real vendor pages: no real site was opened. That Turnstile sits in a closed shadow root is the issue's inference.
- Count residual (TELLS B14): a listed frame whose src is no vendor's but whose page is one costs an AX read per act
  while it is there; a listed vendor-src frame that is in process or left the vendor's URL can hide an unlisted one.

## Decisions made without you
See DECISIONS.md, "Challenge detection judges captcha frames by what a person can see", "#179 rf1 coder" and
"#179 rf2 coder" (a fixed box's containing block from `offsetParent`, not a list of CSS properties):
`size=invisible` deferred to #252 (the issue's own fallback); "off the page" instead of "off the viewport"; frames
without the new facts count as seen; vendor frames counted against listed vendor srcs, not every out-of-process frame
(measured: `rf1-coder/looks-allframes-count.txt`).

- Gatekeeper (loop 4): did not restate the Done-when item V2-open; left the PR as draft, labelled #179 `needs-user`
  with the question above (DECISIONS.md, "#179 gatekeeper"). Undo: remove the label and record the ruling.

## Deferred
- #252: confirm the reCAPTCHA v3 badge DOM (one acceptance-budget look) before ignoring `size=invisible` anchors.
- #254: vendor frames wholly right/below the viewport in a fixed box, and `opacity:0` vendor frames, still hand off
  as on main (r1 verifier nits V4, V5).
- #216 (already open): an act does not look into frames.

## Test changes
- r1: one changed line, the `abx/tests/CONTRACT.md` `detect_challenge` row, ruled accepted by the r1 verifier
  (DECISIONS.md). rf1 and rf2: added lines only (`rf1-coder/tests-diff.txt`, `rf2-coder/tests-diff.txt`,
  `r3-verifier/tests-diff.txt`).

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks in t_abx.py (5)"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: at the tests commit 63c8949 with main's page.py the new behaviour tests fail (5 failed, 658 passed): hidden/parked vendor frames flagged, unlisted captcha frame not handed off on open or snapshot, the issue's test_frames case | pass | `r1-coder/red.txt` |
| unit suite green at ad588db (663 passed) | pass | `r1-coder/unit.txt` |
| tests untouched after the tests commit (git diff 63c8949 -- abx/tests stealth-check/t_abx.py is empty); vs main the tests commit changes one line, the CONTRACT.md detect_challenge row (finding C1) | pass | `r1-coder/tests-diff.txt` |
| issue proof (unit): detect_challenge drops a hidden-box, a parked-above and a parked-left vendor frame and keeps a visible 300x80 anchor, one below the fold and one partly on the page; test_frames.py: a vendor <iframe> missing from FRAMES_JS still gives captcha (google.com/recaptcha), measured in its own frame, never attached; open/snapshot hand off an unlisted out-of-process captcha frame, not a hidden or parked one, and an act reads no AX tree without one | pass | `r1-coder/unit.txt` |
| issue proof (integration, both runs): t_abx.py 137-140 on vendorframe.html: closed shadow root (out of process) open+snapshot exit 3; open shadow root open exit 3; hidden box / parked (page and closed root) open+snapshot exit 0; below the fold / scrolled out of a scroll box open exit 3 | pass | `r1-coder/integration-2.txt` |
| integration run t_abx.py at ad588db: 139 PASS, 1 FAIL (#164 V1, the open flake #209, which passed in run 1); run 1 139 PASS, 1 FAIL (#164 RV1, same flake, passed in run 2); every gating check passed in at least one run | pass | `r1-coder/flakes.txt` |
| focus/frontmost checks in t_abx.py (5) | not-exercised | Screen locked during both runs: screen-state.txt and screen-state-2.txt show com.apple.loginwindow frontmost; t_abx.py printed them NOT-EXERCISED. |
| main-vs-branch regression run: Tab.challenge() on 17 local pages in real Chrome 158 under main 53960da and the branch: every frame a person can reach that main flags is still flagged; added: closed/open shadow root; dropped: hidden box, parked, hidden badge; AX reads 0 except where an unlisted out-of-process vendor frame is | pass | `r1-coder/main-vs-branch.txt` |
| cost of one look on a 16 000-element page with 12 cross-site iframes: ~2 ms on the branch vs ~0.7 ms on main, no AX read (two alternating runs) | pass | `r1-coder/bench.txt` |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": ["issue proof: `abx open` exits 3 on the issue's own shadow-root captcha stand-in (same-origin /px-cdn/frame.html in a closed shadow root); INTENT.md also promises `snapshot` exits 3 for it. Branch: open exit 0, snapshot exit 0 (V2)", "main-vs-branch regression run, same pages and commands (abx open/snapshot exit codes, 10 pages; Tab.challenge looks with AX-read counts, 22 pages): dupurl.html main exit 3, branch exit 0 with a shown captcha (V1)"], "not_exercised": ["focus/frontmost checks in t_abx.py (5)"], "blocking": 2, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at 8e81a69: 663 passed | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at 8e81a69 (screen locked): 139 PASS incl. #179 checks 137-140, 5 NOT-EXERCISED (focus, lock-forced), 1 FAIL = #164 V1 key-window flake, open on main as #209 (also failed once in the coder's runs); no FAIL attributable to this diff | pass | `r1-verifier/integration.txt` |
| focus/frontmost checks in t_abx.py (5) | not-exercised | screen-state-integration.txt: com.apple.loginwindow frontmost; t_abx.py printed them NOT-EXERCISED |
| tests untouched: git diff 63c8949 HEAD -- abx/tests stealth-check/t_abx.py empty, no merges; the tests commit changes one existing line (CONTRACT.md detect_challenge row), ruled accepted in DECISIONS.md by this verifier | pass | `r1-verifier/tests-diff.txt` |
| issue proof, holding part: detect_challenge unit cases (hidden box, parked above/left not flagged; visible 300x80 anchor flagged), test_frames.py unlisted-vendor case, abx open exit 0 on the issue's hidden-badge stand-in (main 3), abx open+snapshot exit 3 on an out-of-process closed-shadow-root captcha (main 0); size=invisible part deferred to #252 under the issue's own fallback | pass | `r1-verifier/cli-main-vs-branch.txt` |
| issue proof: `abx open` exits 3 on the issue's own shadow-root captcha stand-in (same-origin /px-cdn/frame.html in a closed shadow root); INTENT.md also promises `snapshot` exits 3 for it. Branch: open exit 0, snapshot exit 0 (V2) | fail | `r1-verifier/cli-main-vs-branch.txt` |
| main-vs-branch regression run, same pages and commands (abx open/snapshot exit codes, 10 pages; Tab.challenge looks with AX-read counts, 22 pages): dupurl.html main exit 3, branch exit 0 with a shown captcha (V1) | fail | `r1-verifier/cli-main-vs-branch.txt` |

Findings:
- **V1** (blocking) Tab.challenge decides a vendor frame is 'unlisted' by string equality between the frame target's current URL and the src of every listed <iframe>. (a) Two frames with one vendor URL, a hidden copy in the light DOM and a shown one in a closed shadow root: the shown captcha is never measured, so the branch gives exit 0 where main gives exit 3 (main does better on the same reproduction). (b) A light-DOM vendor frame whose URL changed after load (redirect, in-frame navigation, history.replaceState): the branch reads the page's AX tree on every act's look (3/3 looks, main 0/3). Hidden, it gives no hand-off, so the agent keeps acting and every act stalls the page's main thread: page-measured longest heartbeat gap 217-224 ms on a 16 000-element page and 56-64 ms on a 4 000-element page, vs 11-13 ms on main (3 runs; 10 ms heartbeat floor; describeNode 0, so the AX read is the limiter). TELLS B14 as amended records AX reads on acts only for a frame inside a closed shadow root; this path is unrecorded, and #167 rf1 ruled an AX stall on acts blocking. The PR body and REPORT.md claim 'AX reads 0 without an unlisted vendor frame', which these pages contradict. Realism of either page on real vendor frames is unproven (no real site opened). — cli-main-vs-branch.txt (dupurl.html, navvendor.html?hide=visibility), looks-main-vs-branch.txt (dupurl.html, navvendor.html*), looks-stall-repeat.txt, www/dupurl.html, www/navvendor.html, www/navframe.html
- **V2** (blocking) The issue's Done-when: 'On the two local stand-in pages, abx open exits ... 3 for the shadow-root captcha'. The issue's stand-in is a 300x80 /px-cdn/frame.html (same origin, in process) in a closed shadow root (r1-coder/spike/www/shadow-inproc.html). On the branch `abx open` exits 0 and `abx snapshot` exits 0, as on main. INTENT.md's restated Done-when also says '`snapshot` exits 3 for the closed-root one in process too'; REPORT.md and the coder verdict dropped that line and call it a known limit instead. The issue's own mechanism would cover snapshot at no extra AX read: read_frames already reads the in-process vendor frame's AX tree and skips it, so it knows the <iframe> owner to measure. — cli-main-vs-branch.txt (shadow-inproc.html rows: main 0/0, branch 0/0), looks-main-vs-branch.txt (shadow-inproc.html: ax_reads 0/3, challenge None)
- **V3** (should-fix) FRAME_JS adds the page's scroll offset back even when the frame sits in a position:fixed box, which never moves with the page. A vendor frame parked at top:-10000px in a fixed box counts as on the page once the page is scrolled past ~10 000 px (a long feed): branch flags it at y=15000, not at y=0. Not a regression (main flags it at any scroll), but it is the false hand-off the fix exists to remove. — looks-fixedparked.txt, www/fixedparked.html

### rf1-coder — coder (fix wave rf1) round 1

gate: `{"gate": "fail", "stage": "06-code", "round": 1, "role": "coder (fix wave rf1)", "failed_checks": ["issue Done-when as written: `abx open` exits 3 for the issue's own shadow-root stand-in (same-origin /px-cdn/frame.html in a closed shadow root, in process). Branch: open exit 0, as on main; snapshot exit 3"], "not_exercised": ["focus/frontmost checks in t_abx.py"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: at the rf1 tests commit 150a02e (added lines only) with r1's abx/abx, the new tests fail for the findings' reasons (4 failed, 663 passed): no hand-off with a hidden same-URL copy (V1a), an AX read for a listed frame whose URL changed (V1b), the in-process closed-root frame not measured on snapshot (V2) | pass | `rf1-coder/red.txt` |
| unit suite green at 3ac31aa (667 passed) | pass | `rf1-coder/unit.txt` |
| tests untouched: git diff 63c8949 HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines (67 added), no merge commits | pass | `rf1-coder/tests-diff.txt` |
| integration run t_abx.py at 3ac31aa, lane A: 143 PASS, 0 FAIL, 5 not exercised (focus, screen locked); #179 checks 137-143 pass (141: in-process closed-root snapshot exit 3; 142: same-URL hidden copy, open+snapshot exit 3; 143: fixed-parked frame on a page scrolled 15 000 px, open+snapshot exit 0) | pass | `rf1-coder/integration.txt` |
| focus/frontmost checks in t_abx.py | not-exercised | Screen locked: screen-state-integration.txt shows com.apple.loginwindow frontmost; t_abx.py printed them NOT-EXERCISED. |
| main-vs-branch regression run, Tab.challenge() x3 on 30 local pages in real Chrome 158 with AX-read counts and the page's heartbeat gap, at 3ac31aa: every frame a person can reach that main flags is still flagged; dupurl.html and vendorframe.html?root=closed&dup=1 hand off (r1 missed dupurl); navvendor.html?hide=visibility&big=16000 0/3 AX reads, 13 ms longest page gap, main 12 ms (r1 3/3, 220 ms); fixedparked.html?y=15000 and vendorframe.html?hide=fixed no hand-off (main and r1 flag them); mixed.html 0 AX reads | pass | `rf1-coder/looks-main-vs-branch.txt` |
| issue proof (CLI, main vs branch at 3ac31aa): snapshot exits 3 for the issue's in-process closed-root stand-in (shadow-inproc.html, vendorframe.html?root=closed&site=same; main 0); open+snapshot exit 3 for the out-of-process closed-root captcha and the same-URL pair; 0 for the hidden badge, the URL-changed hidden frame and fixed-parked frames (main 3) | pass | `rf1-coder/cli-main-vs-branch.txt` |
| issue Done-when as written: `abx open` exits 3 for the issue's own shadow-root stand-in (same-origin /px-cdn/frame.html in a closed shadow root, in process). Branch: open exit 0, as on main; snapshot exit 3 | fail | `rf1-coder/cli-main-vs-branch.txt` |

Findings:
- **V2-open** (blocking) Not changed, needs the orchestrator's ruling: `abx open` on a vendor frame of the page's own site inside a closed shadow root exits 0, as on main. No target names an in-process frame and page script cannot reach a closed root, so an act sees it only with an AX read on every look (TELLS B14, ruled blocking in #167 rf1) or a method off the allowlist (Page.getFrameTree, rejected in #9). snapshot now hands it off. Restating the Done-when item to the out-of-process stand-in for open (exit 3) plus snapshot for the in-process one is the orchestrator's call (DECISIONS.md, #179 rf1). — cli-main-vs-branch.txt (shadow-inproc.html and vendorframe.html?root=closed&site=same rows)

### r2-verifier — verifier round 2

gate: `{"gate": "fail", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": ["issue Done-when as written: `abx open` exits 3 on the issue's own shadow-root stand-in (same-origin /px-cdn/frame.html in a closed shadow root). Branch: open exit 0 (as on main), snapshot exit 3. No ruling restating this item is in DECISIONS.md or on the PR (rows shadow-inproc.html, vendorframe.html?root=closed&site=same)", "main-vs-branch regression run, same pages and commands under main 53960da, r1 9d8d039 and branch a9a18f6 (36 pages for looks, 16 for the CLI): cbfixed.html?cb=transform|filter|contain|will-change&y=3000 main 3 / r1 3 / branch 0 (R2-1); every other page matches rf1-coder's run; the same verdicts from Tab.challenge looks in looks-main-vs-branch.txt (tabulated in looks-table.txt)"], "not_exercised": ["focus/frontmost checks in t_abx.py (5)"], "blocking": 2, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at a9a18f6: 667 passed | pass | `r2-verifier/unit.txt` |
| integration t_abx.py at a9a18f6 (screen locked): 142 PASS incl. every #179 check (the 7 lines at integration.txt:119-125, rf1's 141-143 among them), 5 NOT-EXERCISED (focus, lock-forced), 1 FAIL = the #164 V1 key-window check, a flake open on main as #209 and not touched by this diff | pass | `r2-verifier/integration.txt` |
| focus/frontmost checks in t_abx.py (5) | not-exercised | screen-state-integration.txt: com.apple.loginwindow frontmost; t_abx.py printed them NOT-EXERCISED |
| tests untouched since the tests commit 63c8949: 0 removed or changed lines in abx/tests and stealth-check/t_abx.py (67 added, all in the rf1 tests commit 150a02e), no merge commits; no ruling needed this round | pass | `r2-verifier/tests-diff.txt` |
| rf1 fixes, main vs branch (abx open/snapshot exit codes; Tab.challenge x3 with AX-read counts and page heartbeat gap): V1 dupurl.html and vendorframe.html?root=closed&dup=1 exit 3 on open and snapshot (r1 0, main 3); navvendor.html?hide=visibility&big=16000 0/3 AX reads, 12 ms longest gap (main 12 ms, r1 3/3 and 206 ms); V2 snapshot half: shadow-inproc.html and vendorframe.html?root=closed&site=same snapshot exit 3 (main 0); V3: fixedparked.html?y=15000 and vendorframe.html?hide=fixed exit 0 (main 3, r1 3) | pass | `r2-verifier/cli-main-vs-branch.txt` |
| issue Done-when as written: `abx open` exits 3 on the issue's own shadow-root stand-in (same-origin /px-cdn/frame.html in a closed shadow root). Branch: open exit 0 (as on main), snapshot exit 3. No ruling restating this item is in DECISIONS.md or on the PR (rows shadow-inproc.html, vendorframe.html?root=closed&site=same) | fail | `r2-verifier/cli-main-vs-branch.txt` |
| main-vs-branch regression run, same pages and commands under main 53960da, r1 9d8d039 and branch a9a18f6 (36 pages for looks, 16 for the CLI): cbfixed.html?cb=transform|filter|contain|will-change&y=3000 main 3 / r1 3 / branch 0 (R2-1); every other page matches rf1-coder's run; the same verdicts from Tab.challenge looks in looks-main-vs-branch.txt (tabulated in looks-table.txt) | fail | `r2-verifier/cli-main-vs-branch.txt` |

Findings:
- **R2-1** (blocking) rf1's V3 fix stops undoing scroll at any position:fixed box, but a fixed box whose containing block is an ancestor with transform, filter, contain:paint or will-change:transform is not fixed to the viewport: it moves with the page. A 300x80 captcha frame in such a box at the page's top, on a page scrolled 3000 px down, measures bottom -2437 on the branch (page bottom 562, as at scroll 0; r1 measures 562), so it reads as above the page and gives no hand-off. A person scrolls back up and sees it, the same case as vendorframe.html?hide=scrolled, which the design counts. main and r1 exit 3 on open and snapshot; the branch exits 0 on all four containing-block variants; the viewport-fixed control (cb=none) still exits 3. The agent is not told to stop and keeps acting past a shown captcha. Realism on real sites unproven (no real site opened): fixed overlays inside a transformed wrapper are a common CSS pattern, but a captcha in one was not seen here. — cli-main-vs-branch.txt (cbfixed.html rows: main 3/3, r1 3/3, branch 0/0 for cb=transform|filter|contain at y=3000; 3/3 for cb=none&y=3000 and cb=transform&y=0), looks-table.txt (cbfixed rows incl. will-change), geometry.txt (FRAMES_JS bottom r1 562.4375 vs branch -2437.5625 at scrollY 3000), www/cbfixed.html
- **V2-open** (blocking) Carried from r1 V2 / rf1 V2-open, still unruled: the issue's Done-when says `abx open` exits 3 for the shadow-root captcha stand-in, which the issue describes as a same-origin /px-cdn/frame.html in a closed shadow root. On the branch open exits 0 (as on main); snapshot now exits 3. The out-of-process closed-root stand-in exits 3 on both. rf1 left this for an orchestrator ruling; there is none in DECISIONS.md or on PR 253, so the Done-when proof as written fails. — cli-main-vs-branch.txt (shadow-inproc.html and vendorframe.html?root=closed&site=same rows: branch open 0, snapshot 3; vendorframe.html?root=closed: open 3, snapshot 3)

### rf2-coder — coder (fix wave rf2) round 2

gate: `{"gate": "fail", "stage": "06-code", "round": 2, "role": "coder (fix wave rf2)", "failed_checks": ["issue Done-when as written: `abx open` exits 3 for the issue's own shadow-root stand-in (same-origin /px-cdn/frame.html in a closed shadow root, in process). Branch: open exit 0, as on main; snapshot exit 3. Pending the orchestrator's ruling (V2-open)"], "not_exercised": ["focus/frontmost checks in t_abx.py (5)"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: at the rf2 tests commit 8a8b382 (t_abx.py check 144 and vendorframe.html?hide=transformed; added lines only in t_abx.py) with rf1's abx, t_abx.py gives 143 PASS, 1 FAIL, the new check alone: open and snapshot exit 0 on hide=transformed in the page and in a closed shadow root (R2-1) | pass | `rf2-coder/integration-red.txt` |
| unit suite at b9631ba: 667 passed | pass | `rf2-coder/unit.txt` |
| tests untouched: this round adds 6 lines to t_abx.py and changes none; 0 removed or changed lines in abx/tests and stealth-check/t_abx.py since the first tests commit 63c8949; no merge commits | pass | `rf2-coder/tests-diff.txt` |
| integration t_abx.py at b9631ba, lane A (screen locked): 143 PASS incl. every #179 check 137-144; 5 NOT-EXERCISED (focus, lock-forced); 1 FAIL = the #34 wait-popup adoption check, a flake open on main as #149, which passed in the red run at 8a8b382 (this round's only code change is FRAME_JS's walk, which that check does not reach) | pass | `rf2-coder/integration.txt` |
| focus/frontmost checks in t_abx.py (5) | not-exercised | screen-state-integration.txt and screen-state-red.txt: com.apple.loginwindow frontmost; t_abx.py printed them NOT-EXERCISED |
| main-vs-branch regression run, abx open + snapshot exit codes on 19 local pages (r2-verifier's 16 plus cbfixed will-change and vendorframe.html?hide=transformed in the page and a closed root), main 53960da vs branch b9631ba: every page where main hands off on a frame a person can reach still hands off (cbfixed 6 variants, hide=transformed, badge-shown, dupurl, root=closed&dup=1); branch differs only where intended: hidden or parked frames 0 (main 3), closed-root frames 3 (main 0), the in-process closed-root stand-in on snapshot 3 (main 0) | pass | `rf2-coder/cli-main-vs-branch.txt` |
| issue Done-when as written: `abx open` exits 3 for the issue's own shadow-root stand-in (same-origin /px-cdn/frame.html in a closed shadow root, in process). Branch: open exit 0, as on main; snapshot exit 3. Pending the orchestrator's ruling (V2-open) | fail | `rf2-coder/cli-main-vs-branch.txt` |

Findings:
- **V2-open** (blocking) Not changed; needs the orchestrator's ruling. `abx open` on a vendor frame of the page's own site inside a closed shadow root exits 0, as on main; snapshot exits 3. Measured this round: script has no present-tense signal that such a frame is there, which an act could use to read the AX tree only then. window.length is 0 with the issue's stand-in present (frames in shadow trees are not counted), and resource timing keeps the frame's entry after the frame is removed, so it would read the AX tree on every act once a captcha frame is gone (TELLS B14, ruled blocking in #167 rf1). The other routes stay as rf1 recorded: an AX read on every look, or Page.getFrameTree (rejected in #9). — signals.txt (window.length 0, rt entry kept after removal), cli-main-vs-branch.txt (shadow-inproc.html, vendorframe.html?root=closed&site=same rows)

### r3-verifier — verifier round 3

gate: `{"gate": "fail", "stage": "06-verify", "round": 3, "role": "verifier", "failed_checks": ["issue Done-when as written: detect_challenge cases (test_snapshot.py) and test_frames.py hand-off case pass in the suite; badge-hidden.html open exit 0; out-of-process closed-root stand-in open 3. But the issue's own shadow-root stand-in (same-origin /px-cdn/frame.html in a closed root, shadow-inproc.html and vendorframe.html?root=closed&site=same) gives open exit 0 (as on main), snapshot 3; no ruling restating that item in DECISIONS.md or on PR 253 (rows in cli-table.txt; unit case names in donewhen-unit.txt)"], "not_exercised": ["focus/frontmost checks in t_abx.py (5)"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at ff2d8fa: 667 passed, exit 0 | pass | `r3-verifier/unit.txt` |
| integration t_abx.py at ff2d8fa, lane A (screen locked): 144 PASS, 0 FAIL, 5 NOT-EXERCISED (focus, lock-forced), exit 0; every #179 check 137-144 passes, rf2's check 144 (transformed containing block, in the page and a closed root) among them (integration.txt:119-126) | pass | `r3-verifier/integration.txt` |
| focus/frontmost checks in t_abx.py (5) | not-exercised | screen-state-integration.txt: com.apple.loginwindow frontmost; t_abx.py printed them NOT-EXERCISED |
| tests untouched since the tests commit 63c8949: 73 added lines, 0 removed or changed in abx/tests and stealth-check/t_abx.py (commits 150a02e, 8a8b382); no merge commits; this wave adds 6 lines to t_abx.py; no ruling needed | pass | `r3-verifier/tests-diff.txt` |
| R2-1 re-check and main-vs-branch regression run: abx open + snapshot exit codes on 24 local pages under main 53960da, r2 head f554e6a and branch ff2d8fa (48 rows each). R2-1 fixed: cbfixed.html cb=transform|filter|contain|will-change at y=3000 and vendorframe.html?hide=transformed main 3 / r2head 0 / branch 3. My own probes of the offsetParent walk: fixedcb.html?case=inscroller (transformed box scrolled out of a scroll box) and case=nested (fixed in fixed in transformed) main 3 / r2head 0 / branch 3; closed-root inscroller and hide=transformed main 0 / branch 3; case=parkedskip (fixed box parked at -10000 with a 15000 px-scrolled scroll box between it and its containing block) branch 0, as intended for a parked frame. No page where main hands off on a frame a person can reach and the branch does not: every main 3 / branch 0 row is a hidden or parked frame (navvendor hide=visibility, fixedparked, hide=fixed, badge-hidden, mixed, parkedskip) (tabulated in cli-table.txt; FRAMES_JS bottoms in geometry.txt, r2head vs branch: cbfixed -2437.6 vs 562.4, hide=transformed -14832 vs 168, inscroller -1336 vs 164, nested -2836 vs 164, parkedskip -9836 both; probe page www/fixedcb.html) | pass | `r3-verifier/cli-main-vs-branch.txt` |
| issue Done-when as written: detect_challenge cases (test_snapshot.py) and test_frames.py hand-off case pass in the suite; badge-hidden.html open exit 0; out-of-process closed-root stand-in open 3. But the issue's own shadow-root stand-in (same-origin /px-cdn/frame.html in a closed root, shadow-inproc.html and vendorframe.html?root=closed&site=same) gives open exit 0 (as on main), snapshot 3; no ruling restating that item in DECISIONS.md or on PR 253 (rows in cli-table.txt; unit case names in donewhen-unit.txt) | fail | `r3-verifier/cli-table.txt` |

Findings:
- **V2-open** (blocking) Carried from r1 V2 / r2, unchanged in rf2 and still unruled: the Done-when says `abx open` exits 3 for the shadow-root captcha stand-in, which the issue describes as a same-origin /px-cdn/frame.html in a closed shadow root. On ff2d8fa `abx open` exits 0 there (as on main); `abx snapshot` exits 3. The out-of-process closed-root stand-in exits 3 on both. rf2 measured that page script has no present-tense signal of such a frame (rf2-coder/signals.txt). No ruling in DECISIONS.md or on PR 253, so the Done-when proof as written fails. — cli-table.txt (shadow-inproc.html open main 0 / branch 0, snapshot main 0 / branch 3; vendorframe.html?root=closed&site=same same; vendorframe.html?root=closed open 3 / snapshot 3), cli-main-vs-branch.txt
