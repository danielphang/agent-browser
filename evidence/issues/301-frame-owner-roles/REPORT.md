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
- `FRAMES_SEEN_JS` counts the same elements, so `text` and `wait --text` look into a page whose only frame is an
  `<object>` or `<embed>`.
- `OWNERS_JS` leaves out the `<embed type="application/x-google-chrome-pdf">` in which Chrome's PDF viewer shows the
  PDF, so abx still never attaches to the PDF content frame.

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
- The two duck-typed `FakeTab`s in `abx/tests/test_snapshot.py` gained a `frame_owners` that returns `{}`, in the
  tests commit (added lines only).

## Unproven or not exercised

- Focus checks in `t_abx.py`: the screen was locked (`r1-coder/screen-state.txt`), and 23 checks print
  NOT-EXERCISED. The diff touches no launch or focus code.
- A full `t_abx.py` run on main for comparison is left to the verifier.
- An ARIA-role `<iframe>`, `<object>` or `<embed>` inside a closed shadow root is still not listed, as on main
  (finding C1, inferred from the mechanism).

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
