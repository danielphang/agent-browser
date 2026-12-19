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
- The integration run and the main-vs-branch run are `not-exercised`: the branch runs the same abx code as main.

## Checks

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
