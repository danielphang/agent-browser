# Notes — acceptance run 05, r1

## Run summary
- abx not on PATH; used `uv run --project abx abx …` from repo root as SKILL.md says (transcript records it as `abx …`).
- Act commands: 8 (open 1, click 2, type 1, press 1, wait 1, scroll 2). Observe: 2 snapshot, 3 text, 4 screenshot.
- No errors, no exit 1/2/3. No challenge page.

## SKILL.md findings
1. **Lazy-loaded result lists aren't covered.** After setting the date, `abx text` showed 20 tee times; the page header
   said "116 tee times". Only after `abx scroll down` did 9 more appear (29 total). SKILL.md mentions `scroll down 20000`
   for "reaching the bottom of a long page" and `wait --text` for render-after-load, but says nothing about infinite
   scroll / lazy loading, or that `text` only returns what has been rendered so far. Suggest: "If a results list may be
   lazy-loaded, scroll to the bottom and re-run `text` until the count stops changing."
2. **`abx screenshot` scope is ambiguous.** SKILL.md says "PNG of the visible page"; the first screenshots looked like they
   covered the whole page (footer visible) because the window is tall. Worth stating explicitly it is viewport-only.
3. **Modal/overlay handling not mentioned.** The home page opens a "2027 Links Card" modal plus a cookie bar on load. I
   closed the modal (`click` on "Close modal") before clicking the nav link. SKILL.md could say: close popups via their
   visible close button; clicks behind overlays fail with `(covered by …)`.
4. **Link target vs. actual destination.** The snapshot showed "BOOK TEE TIMES" -> `/request-tt/`, but clicking opened a
   new tab at `https://baylandsbw.ezlinksgolf.com/search`. abx reported it correctly (`new tab:`), which matched SKILL.md.
   Fine, but noting that `-> <url>` is not necessarily where you end up.
5. **`settle: timeout` on almost every act on the home page** (rotating carousel). SKILL.md explains this; harmless,
   though it made each act take ~10 s.
6. **Date entry guidance missing.** SKILL.md doesn't say how to set dates in date-picker widgets. Typing
   `12/04/2026` with `--clear` into the textbox and pressing Enter worked; a hint ("try typing into the date textbox
   before opening the calendar") would help.
7. **Site notes vs. "read only two files".** SKILL.md tells you to read `sites/<domain>.md`; ACCEPTANCE Part A forbids
   reading other files. `skills/browser/sites/` was empty, so no conflict arose this time, but the instructions conflict.
   Also unclear which domain to write notes for when the booking is on another domain (ezlinksgolf.com subdomain) —
   I wrote one file per domain the task touched.
8. Minor: the 'Players' control is a custom dropdown (not native select) — didn't need to change it.

## Errors
- None.
