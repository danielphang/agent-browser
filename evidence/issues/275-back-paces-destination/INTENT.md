# #275 `abx back` paces on the page it loads

**Goal.** `abx back` counts as an act on the site it goes back to, as `abx open` does on its URL. Today `cmd_back`
already reads the history entry it will load but calls `act` with no domain, so it paces on the page it leaves. Two
things go wrong after a 429/503 hold. Leaving a held site for a free one sleeps out the hold (or is refused past
`ABX_MAX_WAIT`) although nothing is sent to the held site. Going back into a held site is not paced at all, so the
site gets a retry inside its hold (TELLS D12), and the site the agent came from is held too. After this change `back`
paces, caps, backs off and logs on the destination entry's site.

**Out of scope.** A link `click` that lands on another site has the same root (an act paces on the page it starts
on), but its destination is not known before the click; that is a follow-up issue, not this PR. `back` with no
previous page (closing an adopted tab, #106) stays unpaced. The gap kind (`act`, median 2.5 s) is unchanged. No new CDP
method.

**Done when / proof.**
- `abx/tests/test_paced_refusal.py`, two `cli.main` tests on a fake Chrome, added lines only:
  (a) `back` from example.com, held for an hour, to example.org prints `ok` and the example.org url line, sends
  `Page.navigateToHistoryEntry`, never sleeps, and leaves the example.com hold and backoff streak as they were;
  (b) `back` into example.com, held for an hour (over the default `ABX_MAX_WAIT`), exits 1 with
  `error: paced: next act on example.com allowed in 3600s (backoff after HTTP 429/503); not waiting`, sends no
  `Page.navigateToHistoryEntry`, and leaves pacing.json byte for byte as it was.
  Both fail on main (red.txt) and pass on the branch (unit.txt).
- `stealth-check/t_abx.py`: inside the [::1] 429 check, after the hold starts, `abx open` a 127.0.0.1 page, then
  `abx back` with pacing on and `ABX_MAX_WAIT=5` exits 1 naming `::1`, and the 429 server sees no second `/first`.
- `DESIGN-abx.md` Pacing says `open` and `back` pace on the page they load.

**Tier.** small: one call site in one module (`cli.cmd_back`), no CDP method, easy to undo.
