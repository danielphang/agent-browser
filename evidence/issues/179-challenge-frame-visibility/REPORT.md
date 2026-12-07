# #179 — challenge detection judges captcha frames by what a person can see

**Outcome.** A captcha frame a person can see, now or by scrolling to it, makes abx hand off (exit 3) even inside an
open or closed shadow root. A vendor frame nobody can see (in a `visibility:hidden` box, or parked wholly above or
left of the page) no longer does. Acts read the AX tree only while an out-of-process vendor frame that page script
cannot list is there.

## What changed
- `abx/abx/page.py`: `FRAME_JS` measures one `<iframe>` (size; rendered and not `visibility:hidden`; where its box ends
  on the page with every scroll undone). `FRAMES_JS` runs it on every `<iframe>` in the document and its open shadow
  roots. `detect_challenge` counts a vendor frame only when it is ≥ 30×30, visible and not wholly above or left of the
  page; a frame given without the new facts counts as seen. `Tab.challenge` also finds an out-of-process vendor frame
  page script did not list: `Target.getTargets` names it with its parent frame, and only then is the AX tree read to
  find its `<iframe>` (`DOM.describeNode` frame id) and measure it. The frame is never attached to or read. No new
  CDP method; `cli.py` is unchanged.
- Docs: `DESIGN-abx.md` (Challenge / block detection), `TELLS.md` B13/B14, `skills/browser/SKILL.md` (one line),
  `abx/tests/CONTRACT.md` (`detect_challenge` row), `DECISIONS.md`.
- Tests (commit 63c8949, before the fix): `test_snapshot.py` (`detect_challenge` cases), `test_frames.py` (the
  issue's case: the vendor `<iframe>` missing from `FRAMES_JS` still gives `captcha (...)`), new
  `test_challenge_frames.py` (`open` and `snapshot` through `Run.main`; AX reads counted), `t_abx.py` checks 137-140 on
  the new local stand-in `stealth-check/www/vendorframe.html`.

## Proof it works
- Real Chrome 158, main vs branch, `Tab.challenge()` on 17 local pages (`r1-coder/main-vs-branch.txt`): the branch
  flags every frame a person can reach that main flags (light DOM, 3000 px down, scrolled out of a scroll box, the
  peeking badge) and the closed- and open-shadow-root frames main misses; it drops main's hidden-box, parked and
  hidden-badge hand-offs. AX reads: 0 on every page without an unlisted vendor frame.
- Integration, lane A (`r1-coder/integration.txt`, `integration-2.txt`): `open` exits 3 for the closed-shadow-root
  captcha (out of process) and the open-shadow-root one, `snapshot` 3 for the closed-root one; `open` and `snapshot`
  exit 0 for the hidden-box and parked frames (in the page and in a closed root); `open` exits 3 below the fold and
  scrolled out of a scroll box. Check 86 (captcha inside an iframe) still passes.
- Cost (`r1-coder/bench.txt`): one look on a 16 000-element page with 12 cross-site iframes takes ~2 ms (main
  ~0.7 ms), with no AX read.

## Unproven or not exercised
- Focus/frontmost checks: screen locked during both integration runs (`screen-state.txt`, `screen-state-2.txt`).
- Real vendor pages: no real site was opened. That Turnstile sits in a closed shadow root is the issue's inference.
- Known limit: a vendor frame of the page's own site inside a closed shadow root (in process) is not seen, as on
  main (`main-vs-branch.txt` row `root=closed&site=same`). Real vendor frames are another site, so out of process.

## Decisions made without you
See DECISIONS.md "Challenge detection judges captcha frames by what a person can see": `size=invisible` deferred to
#252 (the issue's own fallback), "off the page" instead of "off the viewport", one lookup in `Tab.challenge` instead
of `read_frames` handing over skipped frames, frames without the new facts count as seen.

## Deferred
- #252: confirm the reCAPTCHA v3 badge DOM (one acceptance-budget look) before ignoring `size=invisible` anchors.
- #216 (already open): an act does not look into frames.

## Test-change ruling needed
The tests commit changes one existing line, the `abx/tests/CONTRACT.md` `detect_challenge` row (`r1-coder/tests-diff.txt`).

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
