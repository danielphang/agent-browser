# Issue #179 — challenge detection judges captcha frames by what a person can see, wherever they sit

**Goal.** A captcha frame a person can see makes abx hand off (exit 3) even when it sits in a shadow root, and one
nobody can see does not. Today the check lists frames with `document.querySelectorAll('iframe')` and their size
alone: a captcha iframe inside a closed shadow root (as Cloudflare Turnstile is believed to embed one) gives no
hand-off, and a 256x60 vendor frame in a `visibility:hidden` box, or parked off the page, gives one on every command
and raises the pacing multiplier.

**Smallest change that meets it.**
- `FRAMES_JS` also walks open shadow roots, and each frame reports whether it is rendered and not
  `visibility:hidden` (`checkVisibility`, as `FRAMES_SEEN_JS` counts frames) and where its box ends with every scroll
  undone. `detect_challenge` drops a vendor frame that is hidden, or wholly above or left of the page. A frame further
  down the page, or scrolled out of a scroll box, still counts: a person scrolls to it (main counts it too).
- Frames page script cannot reach (a closed shadow root): `snapshot`'s frame listing (`read_frames`) already finds
  every captcha/vendor frame by its AX node and skips it; it now hands each `<iframe>` element to the challenge check,
  which measures it like the rest. An act's look has no AX read today and must not gain one on every page (TELLS
  B14, #167 rf1 blocking): it asks `Target.getTargets` (already used per act, not page-visible) for an
  out-of-process vendor frame of the page whose URL page script did not list, and only then reads the AX tree to find
  and measure its `<iframe>`. No new CDP method; vendor frames are still never attached to or read.

**Out of scope.** The `size=invisible` anchor rule. The issue says to confirm the real reCAPTCHA v3 badge DOM first
(Google's docs or one acceptance-budget look) and otherwise keep this part to hidden or off-page frames; this lane
may not open a real site, so a badge that peeks 70 px into the viewport still hands off, as on main (recorded in
DECISIONS.md, follow-up issue). Also out: opacity, clipping by `overflow:hidden`, nested frames on acts (an act
still looks only at the page), in-process vendor frames in a closed shadow root on acts (real vendor frames are
another site, so out of process under site isolation; `snapshot` still finds them).

**Done when / proof.**
- `detect_challenge` unit cases: a vendor frame in a hidden box, one parked above the page and one left of it are
  not flagged; a visible 300x80 anchor is, and so is one 3000 px down the page.
- `test_frames.py`: a captcha frame whose `<iframe>` page script does not list (absent from `FRAMES_JS`) still gives
  `captcha (...)` on `snapshot`, without attaching to or reading the captcha frame.
- Unit, act path: `open` on a page whose only captcha frame is out of process and unlisted by page script exits 3;
  hidden, it exits 0; with no unlisted vendor frame the act reads no AX tree.
- Integration (`t_abx.py`, lane A), local stand-in `stealth-check/www/vendorframe.html`: `abx open` exits 3 for the
  closed-shadow-root captcha (out of process, like a vendor's) and for one in an open shadow root; `snapshot` exits
  3 for the closed-root one in process too; `open` and `snapshot` exit 0 for the hidden-box and parked frames; `open`
  exits 3 for the frame below the fold and the one scrolled out of a scroll box.
- Unit suite green; tests-untouched diff shows only added test lines apart from the `CONTRACT.md` `detect_challenge`
  row, which describes the new frame facts (verifier's ruling).

**Tier.** standard: `page.py` and `cli.py`, the hand-off (TELLS D7) and when an act reads the AX tree (TELLS B14);
no new CDP method; undone by one revert.
