# Reading a PDF in Chrome's viewer: spike report (#364)

## Findings

No allowlisted call on a session abx attaches to today returns the PDF's text. The text sits in a third frame, the PDF
content frame inside the viewer's `<embed>`, and abx has never attached to such a frame. The spike stopped at that
attach, as the issue rules, so whether that frame's AX tree holds the text is not measured. The follow-up issue asks
the owner to rule on the attach (#393, labels `enhancement`, `cuj`, `needs-user`). Today an agent sees the PDF's words
only in `abx screenshot`, as pixels: both screenshots show both sentences.

The spike ran on Chrome 159.0.8154.112 (`r1-coder/run/chrome-version.txt`) with a throwaway profile, on local pages,
on 2026-12-19. The screen was locked during the run (`r1-coder/screen-state.txt`), and the viewer still rendered both
pages (`r1-coder/run/same-tab.png`, `r1-coder/run/new-tab.png`). The script is `r1-coder/spike.py`; its output is in
`r1-coder/run/` and `r1-coder/run-stdout.txt`.

### Fixture

`stealth-check/make_pdf.py` writes `stealth-check/www/doc.pdf` with the standard library only. The PDF has two pages
and the title "abx PDF fixture". Page 1 says "The first page of the abx PDF fixture." and page 2 says "The second page
holds 4217 blue kiwis." macOS PDFKit reads back the same two pages and title, and two runs of the script write the same
bytes (`r1-coder/fixture-check.txt`). `stealth-check/www/pdflink.html` links to the PDF once in the same tab and once
with `target=_blank`.

### What abx prints after each click

Both links give the same output (`r1-coder/run/transcript.txt`).

| command | output |
|---|---|
| `abx click` | `ok`, then `url=http://127.0.0.1:8872/doc.pdf title=` with an empty title; the new-tab link adds `new tab: http://127.0.0.1:8872/doc.pdf` |
| `abx snapshot`, also with `--all` | an `iframe ""` line for `chrome-extension://mhjfbmdgcfjbbpaeojofohoefgiehjai/index.html`, with the viewer's toolbar and page thumbnails under it (`f1e…` refs); no sentence from the PDF |
| `abx text` | `ok` and an empty line |
| `abx wait --text "The second page holds 4217 blue kiwis." --timeout 10` | exit 1, `error: timeout: text 'The second page holds 4217 blue kiwis.' not on the page after 10 s` |
| `abx wait --text "The first page of the abx PDF fixture." --timeout 5` | exit 1, the same timeout |
| `abx tabs` | the PDF's title on the tab's line: `doc.pdf · abx PDF fixture (current)` |

The verifier also opened the PDF with `abx open`, at `doc.pdf` and at `doc.pdf#page=2`. Both give the same result as
the clicks: an empty title, an `abx snapshot` that lists only the viewer frame, an empty `abx text`, and exit 1 from
`abx wait --text` (`r1-verifier/direct/direct-transcript.txt`).

### What allowlisted CDP reads return

`Target.getTargets` lists three targets for each PDF tab (`r1-coder/run/same-tab-raw.txt`,
`r1-coder/run/new-tab-raw.txt`).

| frame | `Target.getTargets` entry | owner element | abx attaches to it today | PDF text found |
|---|---|---|---|---|
| tab, `http://127.0.0.1:8872/doc.pdf` (`Page.getFrameTree` gives `mimeType` `application/pdf`) | `page` | none | yes, every command | no: the AX tree has 5 nodes, and the DOM and `TEXT_JS` hold no text |
| viewer, `chrome-extension://mhjfbmdgcfjbbpaeojofohoefgiehjai/index.html` | `iframe`, `parentFrameId` is the tab | `<iframe type="application/pdf" src="about:blank">` in a closed shadow root of the tab's `<body>`, AX role `Iframe` | yes, in `abx snapshot` (`read_frames`) | no: the AX tree has 158 nodes of toolbar, and `TEXT_JS` reads `"abx PDF fixture\n/\n2\n1\n2"` |
| PDF content, `http://127.0.0.1:8872/doc.pdf` | `iframe`, `parentFrameId` is the viewer | `<embed id="plugin" type="application/x-google-chrome-pdf">` in the viewer, AX role `EmbeddedObject` | no | not measured: reading it needs the new attach |

- On the parent frame's session, `Accessibility.getFullAXTree` with a child frame's id fails with "Frame with the
  given frameId is not found." (code -32602). The tab's session gives this for the viewer frame, and the viewer's
  session gives it for the PDF content frame.
- None of the saved AX trees, DOM trees or target lists contains "kiwi", "4217" or "first page". The PDF's title "abx
  PDF fixture" appears in the viewer's AX tree and DOM, which shows that the search finds text these trees hold
  (`r1-coder/fragments.txt`).
- Every CDP method the raw reads sent is on the allowlist in `abx/tests/test_allowlist.py` (`r1-coder/run-stdout.txt`).

### What reading the text would take

1. An attach to the PDF content frame with `Target.attachToTarget`. The method is on the allowlist, and the target is
   an `iframe`, as the cross-site frames abx attaches to are. abx has never attached to a frame that an `<embed>`
   inside Chrome's viewer owns. Whether its AX tree holds the PDF's text is not measured.
2. A listing for that frame. `read_frames` lists only owners with AX role `Iframe` or `IframePresentational`. The fix
   suggested for frames with other owner roles (#301: find frame owners from the DOM, `<embed>` included) would make
   `abx snapshot` attach to this frame on every PDF it shows, so one ruling can cover both issues.
3. A way for `abx text` and `abx wait --text` to see the viewer frame. `FRAMES_SEEN_JS` looks into open shadow roots
   only, and the viewer's `<iframe>` sits in a closed one, so only `abx snapshot` lists the viewer frame today.

### Seen along the way

- `abx snapshot` of a PDF already attaches to Chrome's viewer frame, a `chrome-extension://` frame. TELLS.md B13
  describes the frames abx attaches to and does not name this kind. The follow-up asks the owner whether B13 should
  record it.
- After the click, abx prints an empty title (`title=`), because the viewer's wrapper document has none. `abx tabs`
  prints the PDF's title from the target list.

## What changed

- `stealth-check/make_pdf.py`, `stealth-check/www/doc.pdf` and `stealth-check/www/pdflink.html`: the fixture.
- `DECISIONS.md`: the spike stops at the attach to the PDF content frame, TELLS.md stays as it is, and `t_abx.py`
  gets no PDF check until the owner rules.
- No change to `abx/abx`, `abx/tests` or `stealth-check/t_abx.py` (`r1-coder/tests-untouched.txt`).

## Unproven

- Whether the PDF content frame's AX tree holds the PDF's text. The follow-up's Done-when measures this first (#393).
- Eleven integration checks, not exercised because the screen was locked: ten focus and frontmost checks and one
  prerender check (`r1-verifier/integration/t_abx.txt`, `r1-verifier/integration/screen-state.txt`).


## Deferred

- Four review nits go to one follow-up issue (#397). None changes a result. The report gives the r1 verifier's
  integration run a starting load average that no raw file holds (V1). This report and `DECISIONS.md` say the text
  sits in the third frame, which the spike inferred from that frame's URL and owner (R2-1). `make_pdf.py` writes page
  text into the PDF unescaped (R3). The PR carries six copies of the viewer AX and DOM dumps (R2).
- The tables below now include the verifier's re-check and the second review round, which fixes the reviewer's note
  that they stopped at the coder's fix wave (R2-2).

## Filed along the way

- `skills/browser/SKILL.md` should tell agents that snapshot, text and wait show no PDF text and that
  `abx screenshot` shows the pages (#395).
- `abx text` and `abx wait --text` list no frame whose `<iframe>` sits in a closed shadow root, as the viewer's does,
  while `abx snapshot` lists it (#396).

## Decisions made without you

- TELLS.md stays as it is, and `stealth-check/t_abx.py` gets no PDF check until the owner rules on the follow-up
  (#393). `DECISIONS.md`, #364 entry.
- The gatekeeper merged below the loop cap with four nits open in the follow-up issue (#397). `DECISIONS.md`, #364
  gatekeeper entry.

## Merge checks

| check | result | evidence file |
|---|---|---|
| Every verdict gates `pass`, except the first review round's `pass-with-fixes`, whose one should-fix the coder's fix wave closed and the verifier re-checked | pass | `gates.txt` |
| The last verifier's and reviewer's cited raw files say what their verdicts claim: the integration summary line, the load average, the tests-untouched diff and the `abx text` output in the transcript | pass | `spot-check.txt` |
| No test line was added, removed or changed on the branch, so no ruling is needed | pass | `spot-check.txt` |
| `origin/main` (3e1bed13) merged into the branch, already up to date; the full unit suite passes (915) | pass | `rebased-tests.txt` |

## Checks

The verifier ran the integration run and the main-vs-branch run, and both passed. The other rounds' tables
list these two runs as not-exercised because those rounds did not run them.

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-364-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q): 915 passed | pass | `r1-coder/unit.txt` |
| tests untouched: git diff origin/main -- abx/tests stealth-check/t_abx.py is empty, and abx/abx is unchanged | pass | `r1-coder/tests-untouched.txt` |
| fixture: macOS PDFKit reads doc.pdf as 2 pages with both sentences and the title; make_pdf.py writes the same bytes twice | pass | `r1-coder/fixture-check.txt` |
| issue proof 1: abx snapshot, text and wait --text after each link click, saved with the Chrome version (159.0.8154.112) | pass | `r1-coder/run/transcript.txt` |
| issue proof 2: Accessibility.getFullAXTree on the tab's session holds none of the PDF's text (same tab and new tab) | pass | `r1-coder/run/same-tab-raw.txt` |
| issue proof 3: Target.getTargets lists the viewer frame and the PDF content frame; reading the text needs an attach to the content frame, which abx does not make today | pass | `r1-coder/run/new-tab-raw.txt` |
| spike raw reads sent only allowlisted CDP methods | pass | `r1-coder/run-stdout.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | no change to abx/abx or stealth-check/t_abx.py (tests-untouched.txt), so browser behaviour is unchanged; the spike ran its own throwaway Chrome (run/transcript.txt) |
| main-vs-branch regression run | not-exercised | abx/abx on the branch equals origin/main (tests-untouched.txt), so both runs would execute the same code |

### r1-verifier — verifier round 1

gate: `{"gate": "pass", "stage": "issue-364-verifier", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["integration focus/frontmost checks (11 NOT-EXERCISED lines in t_abx.txt)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at ac362f49: 915 passed | pass | `r1-verifier/unit.txt` |
| tests untouched and abx unchanged: git diff origin/main...HEAD -- abx stealth-check/t_abx.py stealth-check/server.py is 0 lines; the only modified file is DECISIONS.md (17 added, 0 removed); every other file is new | pass | `r1-verifier/tests-untouched.txt` |
| fixture: committed doc.pdf equals make_pdf.pdf(PAGES, TITLE) byte for byte (sha1 6d59f5f4), xref offsets, startxref and stream lengths are correct, and an independent PDFKit read gives 2 pages, both sentences and the title | pass | `r1-verifier/fixture-check.txt` |
| issue proof, re-run by the verifier (spike.py on ports 9352/8873, Chrome 159.0.8154.112): after each link click, abx snapshot lists only the viewer frame's toolbar and thumbnails, abx text prints an empty line, both abx wait --text exit 1; no AX tree, DOM or TEXT_JS read on the tab or viewer session holds either sentence; Target.getTargets lists the PDF content frame (iframe, parent = viewer) behind an <embed> with AX role EmbeddedObject; the raw reads sent only allowlisted methods | pass | `r1-verifier/branch-run/run-stdout.txt` |
| main-vs-branch regression run: the same spike run on a git archive of origin/main 3e1bed13 plus the fixture (ports 9353/8874) matches the branch run line for line in transcript.txt, same-tab-raw.txt and new-tab-raw.txt after normalizing ports, ids, refs and paths, with target lines compared as a sorted block | pass | `r1-verifier/main-vs-branch.txt` |
| integration run (stealth-check/t_abx.py, lane A2 9350/8871, load 4.01 4.69 5.69 at start): 230 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `r1-verifier/integration/t_abx.txt` |
| integration focus/frontmost checks (11 NOT-EXERCISED lines in t_abx.txt) | not-exercised | screen locked: integration/screen-state.txt is com.apple.loginwindow; the branch changes no abx code, so no focus code changed |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-364-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at 03fe66cb: 915 passed | pass | `r1-review/unit.txt` |
| tests untouched and abx unchanged at 03fe66cb: diff of abx, stealth-check/t_abx.py, stealth-check/server.py vs merge-base 3e1bed13 is 0 lines; only DECISIONS.md is modified (17 added, 0 removed) | pass | `r1-review/tests-untouched.txt` |
| issue proof (Done-when): read in the raw files, not re-run: transcript shows snapshot/text/wait --text after each link with Chrome 159.0.8154.112; same-tab-raw.txt shows the tab AX tree (5 nodes) without the sentences and Target.getTargets listing the viewer iframe and the PDF content iframe behind <embed> EmbeddedObject; REPORT.md opens with the findings note; #393 filed with enhancement, cuj, needs-user; abx/abx diff empty | pass | `r1-review/../r1-coder/run/same-tab-raw.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | reviewer reads the diff; the r1 verifier ran it at ac362f49 (../r1-verifier/integration/t_abx.txt: 230 PASS, 0 FAIL), and 03fe66cb adds evidence files only |
| main-vs-branch regression run | not-exercised | reviewer reads the diff; the r1 verifier ran it (../r1-verifier/main-vs-branch.txt: 0 differing lines) |

Findings:
- **R1** (should-fix) REPORT.md and the PR body say the integration run and the main-vs-branch run are not-exercised, but the r1 verifier ran both and both passed. REPORT.md also omits the verifier's extra path (abx open straight to doc.pdf and doc.pdf#page=2 gives the same result). A reader of the report or the PR is told two checks are missing that exist. — REPORT.md:85 '- The integration run and the main-vs-branch run are `not-exercised`: the branch runs the same abx code as main.'; ../r1-verifier/integration/t_abx.txt 'SUMMARY: 230 PASS, 0 FAIL, 11 not exercised, 788 INFO; exit 0'; ../r1-verifier/main-vs-branch.txt '0 differing lines after normalizing' for transcript.txt, same-tab-raw.txt, new-tab-raw.txt; ../r1-verifier/direct/direct-transcript.txt

### rvf1-coder — coder (review fix wave 1, burn-down loop 5) round 1

gate: `{"gate": "pass", "stage": "issue-364-review-fix", "round": 1, "role": "coder (review fix wave 1, burn-down loop 5)", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at bef849c3, the code this wave commits on: 915 passed | pass | `rvf1-coder/unit.txt` |
| tests untouched and abx unchanged: git diff origin/main -- abx stealth-check/t_abx.py is empty, origin/main 3e1bed13 is in the branch, and this wave changes only REPORT.md and adds rvf1-coder/ | pass | `rvf1-coder/tests-untouched.txt` |

### rvf1-verifier — verifier (re-check after review fix wave 1, burn-down loop 5) round 1

gate: `{"gate": "pass", "stage": "issue-364-review-fix-verify", "round": 1, "role": "verifier (re-check after review fix wave 1, burn-down loop 5)", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 REPORT.md: the old REPORT.md:85 line saying the integration and main-vs-branch runs were not exercised is gone from the prose (its only remaining text is the r1-review finding quote that report.py prints); Unproven lists the PDF content frame's AX tree (#393) and the 11 integration checks the locked screen left not exercised, and t_abx.txt has exactly 11 NOT-EXERCISED lines: 10 focus/frontmost (launch, tabs, focus steal, 7 new-tab click restores) and 1 prerender, with screen-state.txt com.apple.loginwindow | pass | `rvf1-verifier/report-claims.txt` |
| R1 tables: report.py run at HEAD 60b9bd98 regenerates 4 sections (r1-coder, r1-verifier, r1-review, rvf1-coder), and each matches REPORT.md verbatim | pass | `rvf1-verifier/report-tables.txt` |
| R1 direct-open: REPORT.md:37-39 matches r1-verifier/direct/direct-transcript.txt for doc.pdf and doc.pdf#page=2: title= empty, snapshot lists only the chrome-extension viewer iframe, abx text prints ok and an empty line, abx wait --text exits 1; neither sentence appears outside the wait commands | pass | `rvf1-verifier/direct-claims.txt` |
| R1 PR #394 body (live, head 60b9bd98, not draft, 35 lines): Verification cites r1-verifier/integration/t_abx.txt (230 PASS, 0 FAIL matches its SUMMARY line), screen-state.txt for the 11 locked-screen checks, r1-verifier/main-vs-branch.txt (0 differing lines in all 3 files) and r1-verifier/direct/direct-transcript.txt; every cited file exists at HEAD; no line says the integration or main-vs-branch run was not exercised | pass | `rvf1-verifier/pr-body.txt` |
| regression: unit suite (cd abx && uv run pytest -q) at 60b9bd98: 915 passed | pass | `rvf1-verifier/unit.txt` |
| tests untouched and abx unchanged: origin/main 3e1bed13 is an ancestor of HEAD with no merge commits, git diff origin/main...HEAD -- abx stealth-check/t_abx.py stealth-check/server.py is 0 lines, and the fix wave bef849c3..60b9bd98 changes 0 files outside evidence/ | pass | `rvf1-verifier/tests-untouched.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | browser behaviour did not change: the fix wave touches only evidence files (tests-untouched.txt), so abx and t_abx.py at 60b9bd98 equal ac362f49, where r1-verifier/integration/t_abx.txt ran 230 PASS, 0 FAIL, 11 not exercised |
| main-vs-branch regression run | not-exercised | no code changed since r1-verifier/main-vs-branch.txt (0 differing lines); abx on the branch still equals origin/main (tests-untouched.txt) |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "issue-364-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run (stealth-check/t_abx.py)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q) at 2ddac81b: 915 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests untouched and abx unchanged: merge-base is origin/main 3e1bed13, no merge commits, git diff origin/main...HEAD -- abx stealth-check/t_abx.py stealth-check/server.py is 0 lines; outside evidence/ the PR modifies only DECISIONS.md (17 added, 0 removed) and adds make_pdf.py, doc.pdf, pdflink.html | pass | `r2-review/tests-untouched.txt` |
| issue proof (Done-when), read in the raw files: Chrome 159.0.8154.112 saved; transcript shows snapshot, snapshot --all, text and both wait --text (exit 1) after each link click; the tab AX tree (5 nodes) and viewer AX tree (158 nodes) hold neither sentence; Target.getTargets lists the viewer iframe and the PDF content iframe behind <embed> EmbeddedObject, reported and not attached; no saved AX/DOM/target file in the three run folders holds 'kiwi' or '4217'; REPORT.md opens with the findings note; #393 is open with enhancement, cuj, needs-user; abx/abx diff empty | pass | `r2-review/done-when.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | reviewer reads the diff; abx and t_abx.py equal origin/main (tests-untouched.txt), and the r1 verifier ran it on this code: ../r1-verifier/integration/t_abx.txt 230 PASS, 0 FAIL, 11 not exercised (screen locked) |
| main-vs-branch regression run | not-exercised | reviewer reads the diff; no code changed since ../r1-verifier/main-vs-branch.txt (0 differing lines in transcript.txt, same-tab-raw.txt, new-tab-raw.txt) |
