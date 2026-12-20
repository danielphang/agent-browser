# #228 intent (coder r1, burn-down loop 5)

**Goal.** `abx type` never prints `ok` when its keys inserted nothing because the click put the caret inside a mention
chip (a `contenteditable=false` span in an editor). In that state `type` exits 1 with `nothing typed (focus is on a
part of the field that takes no text)` and sends no key, as it already does when the click leaves focus on `<body>`.
A click that puts the caret in the editor's own text types as today.

**What the reproduction shows.** On the issue's Chip field, 3 of 10 runs of main's `type` exited 0 with the field
unchanged. In each of the 3, the click landed on the chip and Chrome put the caret inside the chip's text; the end
chord (`Meta+ArrowDown`) left it there and no key produced a `beforeinput`. In the 7 runs that typed, the click put
the caret in `Hi there ` (`r1-coder/repro/main-headed-run.txt`, `main-headed.jsonl`). In an editor inside an open
shadow root, `document.getSelection()` reports the shadow host's parent (`body`), and only the shadow root's own
`getSelection()` shows the caret (`r1-coder/repro/spike-main.jsonl`).

**Out of scope.** Where the click lands (`human.click_point` and `click_node` stay as they are), so `type` does not
retry the click elsewhere; text the page itself rejects after a key arrives (a cancelled `beforeinput`, a full
field); `<input>` and `<textarea>`; real websites; new CDP methods.

**Done when / proof.**

> Superseded in rf1: a refusal now comes after the keys, so the page sees them and the text stays. The "no key" in
> the Goal and below is r1's design. See DECISIONS.md "#228 rf1 coder" and its r2 verifier ruling.

- Integration (`stealth-check/t_abx.py`, new fixture `www/chip.html`, in the tests commit, red on main's code):
  `type` into an editor whose chip spans the band a click lands in, light DOM and open shadow root, exits 1 with
  that message, the page sees no key and the text stays, 3 of 3 fresh loads; an editor whose chip comes first still
  takes ` tomorrow` at its end, light DOM and shadow root, 3 of 3; on the issue's Chip field, 6 of 6 runs either
  append ` yo` or refuse with no key, never `ok` with the field unchanged.
- Main vs branch with the same reproduction (`r1-coder/repro/repro.py`, 10 runs each): main exits 0 with the field
  unchanged in some runs, the branch in none.
- Full unit suite green; one integration run (lane A ports).

**Tier.** small: one JS constant (`FOCUS_JS` in `abx/abx/page.py`) read through the isolated world `type` already
uses, no new CDP method, no new input; the change only withholds keys.
