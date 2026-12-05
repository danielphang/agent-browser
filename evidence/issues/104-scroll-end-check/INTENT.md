# #104 — scroll: stop at the end of the page and report how far it went

**Goal.** `abx scroll down|up <px>` stops wheeling once the page under the pointer has stopped moving (two
screenfuls in a row that moved nothing), and prints `scrolled: <N>px`, plus `(at bottom)` / `(at top)` when it
stopped at the end. `abx scroll down 20000` on a page with nothing below then takes ~1-2 s instead of ~15 s
(~/.abx/runs/2026-12-03/actions.jsonl: 14.6-15.2 s), and the agent learns "is there more" from the command itself.
Lazy lists must still load: a page that grows during the scroll keeps being scrolled.

**How.** `Tab.scroll` wheels a screenful (viewport height) at a time with the same human step shape
(`human.scroll_steps`, 80-120 px every 30-90 ms). After each screenful one isolated-world `Runtime.evaluate`
(already allowlisted, already used every command) reads how far the scroll offsets of the element under the
pointer and all its ancestors (plus `document.scrollingElement`) changed since the last read; so a scroll
container under the pointer counts, not just the page. A frame under the pointer cannot be measured: then abx
never stops early and prints `scrolled: ? (a frame is under the pointer)`.

**Out of scope.** `click`'s own wheel-into-view (`_wheel_toward`), pointer placement for `scroll`, a horizontal
scroll, any new CDP method, iframes' inner scroll position.

**Done when / proof.**
- Unit: `abx/tests/test_scroll.py` (fake Chrome): stops after two still screenfuls; keeps going while the page moves
  and after a single still screenful (lazy load); a frame never stops it; output line format.
- Integration (lane A, `stealth-check/t_abx.py`, new local page `stealth-check/www/longlist.html` with a lazy
  loader and probe.js): `scroll down 20000` loads every lazy batch, prints `(at bottom)` and finishes well under the
  old ~12 s+; a second one at the bottom prints `scrolled: 0px (at bottom)` in under 5 s; `scroll up 20000` prints
  `(at top)` with the page back at scrollY 0; probe-wide "no scroll without wheel" (C7/C11) still holds.
- Main-vs-branch: the same `scroll down 20000` at the bottom on main takes >= 12 s with no `scrolled:` line.

**Tier.** standard: no new CDP method, the wheel events keep their shape (only fewer of them when nothing moves),
one more isolated-world read per screenful. Touches input behaviour, so the verifier should check the probe's
C7/C11 counters on the new page.
