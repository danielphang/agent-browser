# #187 — the probe runs inside iframes, so the probe-wide gates cover input abx sends into frames

**Goal.** Every probe-wide gate in `stealth-check/t_abx.py` (webdriver, CDP probe, untrusted input, globals,
hidden/unfocused input, scroll without wheel, mousedown `buttons`, (0,0) moves, A4, A11, B3) also judges the two
documents abx clicks and types into on `frames.html`: the same-origin iframe and the cross-site (out-of-process) one.
Today `frame.html` loads no `probe.js`, so those documents post nothing and the gates pass without seeing them. A
change that enables a CDP domain on a frame session, or sends untrusted input into a frame, would pass every gate.

**Out of scope.** abx itself (no change to `abx/abx/*.py`, no new CDP method). The other `www/` pages that load no
probe (`fields`, `roles`, `showmodal`, `stackedmodal`, `tabs`, `waitpopup`, `leaveguard`, `dates`): proposed as a
follow-up issue. New probe fields or new probe-wide checks: the existing ones are reused as they are.

**Design.**
- `frame.html` loads `probe.js`, like every other input page.
- `probe.js`: a `mousedown` inside a frame (`window !== top`) does not count as unfocused input. The mousedown that
  enters a frame arrives before Chrome moves focus into it (a person's click does the same); the `mouseup`, `click`
  and keys after it still count, so input into a frame of an unfocused window is still caught.
- `t_abx.py`: "every mousedown preceded by >=10 moves" keeps `buttons == 1` for every click but judges the move count
  only outside frames; frame clicks' move counts print as INFO (the path is planned in the top page, so a frame sees
  only the moves after the pointer crosses its edge, as with a person's pointer).

**Done when / proof.**
- Tests first: a new gating t_abx check, "frames: each iframe's own document posts probe rows with abx's click and
  typed text (same-origin and cross-site)". Red on main's fixtures (no rows from either frame), saved as `red.txt`.
- A t_abx.py run (lane A; a locked screen is fine for these checks) shows probe rows from both frame documents, and
  every probe-wide gate passes with them included (`integration.txt`).
- Unit suite green (`unit.txt`); tests-untouched diff after the tests commit (`tests-untouched.txt`).
- TELLS B13 moves to TESTED.

**Tier.** Small: one fixture line, one probe condition, the harness check. No abx code, no CDP method.

## Update during r1 (coder): the new coverage found an abx tell, fixed here

The first run with frame rows failed B3: `settle`'s poll ran in the same-origin iframe's main world after `open` from
another site, and `open` printed the iframe's url (main does the same: 109 of 156 distinct saved t_abx transcripts).
Cause: `Tab._world` kept the isolated world's execution context id, and Chrome numbers contexts per renderer process, so
after a cross-site navigation the kept id named another context (`r1-coder/mechanism.txt`).

- **Design note.** `Tab._world` asks `Page.createIsolatedWorld` for the id before every call and keeps none. Chrome
  answers with the world the document already has, so nothing new is created. No new CDP method. Residual: a commit
  between the id request and its call (one round trip). Rejected as larger: `uniqueContextId` (needs
  `Runtime.enable`, B1) and object-id calls (every evaluate rewritten).
- **Added proof.** Unit `test_world.py` (red at main's code); t_abx "frames: `open` of frames.html from a page on
  another site reports frames.html's url and title …"; the B3 probe-wide check with the frame rows.
- **Tier.** Raised to high: it changes where abx runs its own code in the page (stealth). One existing test line pair
  changed (`test_frames.py`, world count → (session, frame) pairs), for the verifier to rule in `DECISIONS.md`.
