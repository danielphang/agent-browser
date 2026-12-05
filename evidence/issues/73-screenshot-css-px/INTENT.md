# #73 — t_abx.py: screenshot PNG is in CSS px and a point click from it lands (TELLS C14)

- **Goal**: the integration test fails if `abx screenshot` ever regresses to device pixels, and proves that a point
  read off the screenshot and passed to `abx click X,Y` hits the element drawn there. Then TELLS C14 can say TESTED.
- **Out of scope**: any change to abx itself (`page.py` already clips at scale 1/devicePixelRatio); full-page
  screenshots; HiDPI handling beyond what the existing capture does; the other TELLS rows.
- **Done when / proof**:
  1. New gating check in `stealth-check/t_abx.py`: the screenshot PNG's IHDR width/height equal the probe page's
     logged `innerWidth`/`innerHeight` (±1 px).
  2. New gating check: on a local page with one solid-colour button (`stealth-check/www/shot.html`), the test finds
     the button's pixels in the PNG, takes their centre, runs `abx click X,Y`, and the probe logs a trusted click on
     that button at that client point (±2 px).
  3. Both pass on the branch (integration run), and both FAIL on a mutant whose capture is in device px
     (clip scale 1), on this 2x display — red run saved, so the checks are shown to discriminate.
  4. TELLS.md C14 marked TESTED with the evidence path.
- **Tier**: small (test-only change, one script + one local page + a docs row; no CDP method, no abx code).
- Screen was locked at start (`com.apple.loginwindow`): focus checks are recorded as not-exercised; the C14 checks do
  not depend on focus.
