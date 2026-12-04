# #8 File upload (`abx upload <ref> <file>...`): report

**Outcome: left open as a draft (not merged).** The verifier failed its gate in each of the 3 coder/verifier rounds,
and the loop cap is now reached. Round 3's fix added a new should-fix (V3-1, below). The reviewer stage never ran.
No `blocking` finding was raised in any round, so this is "left open", not "abandoned". Gate outputs for every
verdict are in `gates.txt`.

## What changed (branch `issue/8-file-upload`, PR #65)
- `abx/abx/cli.py`: new `upload` subcommand and `cmd_upload`. abx clicks the ref with a human click while
  `Page.setInterceptFileChooserDialog` is on. When Chrome sends `Page.fileChooserOpened`, abx waits 1–3 s and then
  sets the files with `DOM.setFileInputFiles` on the input Chrome names. abx refuses with an error when:
  - no chooser opens
  - two or more files go into a single-file input
  - the input is a folder (webkitdirectory) input (r2)
  - a file does not exist (usage error, exit 2)
- `abx/abx/cdp.py`: added `CDP.event()`. `send()` now keeps the events it reads past.
- `abx/abx/page.py`: added `Tab.event`. Added `file_ok` (r3) for `upload` only: a transparent file input counts as
  visible, and a file input lying over the ref does not count as covering it.
- Allowlist: `Page.enable`, `Page.disable`, `Page.setInterceptFileChooserDialog`, `DOM.setFileInputFiles` and the
  event `Page.fileChooserOpened`. All are recorded in DECISIONS.md D-8 and TELLS.md B11 / C16.
- Docs: `skills/browser/SKILL.md`, README.md, DESIGN-abx.md.
- Tests: `abx/tests/test_upload.py`, `test_cdp.py` and `test_allowlist.py`. Integration:
  `stealth-check/t_upload.py` with `stealth-check/www/upload.html`.

## Proof
| check | result | evidence file |
|---|---|---|
| red run on the tests commit 552fead | 9 fail, each for the right reason | r1-coder/red.txt |
| spike: DOM.setFileInputFiles alone gives a trusted change with no click or user activation | confirmed, so this approach was rejected | r1-coder/spike-probe.jsonl |
| spike: Page.fileChooserOpened arrives only with Page.enable | confirmed | r1-coder/spike-intercept.txt, r1-coder/spike-intercept-2.txt |
| unit suite (round 3) | 205 passed | r3-verifier/unit.txt |
| t_upload.py on a throwaway Chrome (9339), round 3 | 21 PASS / 0 FAIL | r3-verifier/integration-upload.txt |
| human click (41 moves), then trusted click → input → change, clean probe | pass | r3-verifier/integration-upload.txt, r3-verifier/t_upload-run/probe.jsonl |
| screenshot after upload shows `chosen: resume.txt` | pass | r3-verifier/t_upload-run/after-upload.png |
| folder input refused, no false "uploaded" (r1 V-1 fixed) | pass | r2-coder/integration-upload.txt |
| opacity:0 file input laid over a button, via both refs (r2 V2-1 fixed) | pass | r3-verifier/extra-run.txt CASE A/B |
| `click` (not upload) still refuses overlay and hidden cases | pass | r3-verifier/extra-run.txt CASE K1/K2/D click |
| tests not weakened (only an ALLOW entry and FakeCDP answers added, covered by D-8) | pass | r3-verifier/test-diff.txt |
| **visible file-input ref with a transparent file input over it: the file lands in the overlay (#decoy), yet abx prints `uploaded: a.txt`** | **FAIL (V3-1)** | r3-verifier/extra-run.txt CASE E |

## Open finding that blocks the merge
- **V3-1 (should-fix, correctness), new in round 3.** With `file_ok`, a hit inside *any* file input passes the
  cover check. Case E reproduces it: the ref is a visible `<input type=file>` and a different transparent file input
  lies over it. The page's change fires on the overlay (#decoy) and the ref stays empty, yet abx exits 0 with
  `uploaded: a.txt`. Before round 3, abx refused this case.
  - Suggested fix (small): in COVER_JS, accept a covering file input only when the ref is not itself a file input.
    Alternatively, in `cmd_upload`, refuse when the ref is a file input and `chooser.backendNodeId != ref`.
  - Add case E to upload.html and t_upload.py.

## Unproven / not-exercised
- Full `stealth-check/t_abx.py` regression. Only lane A runs it, and it did not run. This matters because
  `CDP.send` now keeps events and the click guard gained `file_ok`. The verifier covered the click path in part with
  CASE K1/K2 and t_upload's `a later click works normally`.
- Focus: whether the frontmost app stays unchanged during an upload. This was not measured because the screen was
  locked.
- Residual tells (TELLS C16):
  - no window blur/focus around the choice, while a real file sheet probably takes focus
  - a refused upload after the chooser opened leaves a trusted click with no `cancel` (r2 V2-2)
- Code review (reviewer stage) has not run.

## Deferred items (should-fix / nits, not fixed here)
- V3-2 (nit, stealth): `file_ok` ignores the opacity of ancestors too. A file input inside an opacity:0 section can
  be uploaded into (r3-verifier/extra-run.txt CASE D). D-8 does not record this case.
- V3-3 (nit): on a button only partly covered by a transparent input, the result depends on the random click
  point. 3 of 6 runs got `no file chooser opened` (CASE F). The error message points the agent to the input ref.
- r1 V-2 / r2 V2-3 (nit): a file that does not match the input's `accept=` is set with no warning. Filed as a new
  issue.
- Folder (webkitdirectory) uploads are refused rather than supported. Filed as a new issue.
- A StaticText ref can never be clicked ("covered by <parent>"). Seen in r1-coder/integration-upload-try1.txt. Filed
  as a new issue.
- r1 V-5 (nit): `CDP.send` keeps events with no bound for the life of the process. abx runs one process per
  command, so the list stays small.

## Decisions made without the user
- D-8: the upload flow is a click with the chooser intercepted, then `DOM.setFileInputFiles`. Setting the files with
  no click was rejected.
- `Page.enable` is added to the allowlist, used only inside `cmd_upload`, and undone in `finally` (TELLS B11).
- Folder inputs are refused instead of supported (round 2).
- Round 3: for `upload` only, a transparent file input counts as visible and clickable. As a result, an opacity:0
  honeypot file input is no longer refused (recorded in D-8). This change also caused V3-1.
- Gatekeeper: not merged, because the verifier's final gate is `fail` at the loop cap and no review has run. The PR
  is returned to draft for a fourth round (fresh coder, V3-1 fix) or a user decision.
