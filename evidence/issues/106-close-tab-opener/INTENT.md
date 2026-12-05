# #106 — Return to the opener tab: `abx back` closes an adopted tab and goes back to the tab that opened it

**Goal.** A click that opens a new tab (a `target=_blank` link, `window.open`) moves the agent there (`new tab: <url>`).
Today nothing brings it back: in that tab `abx back` fails `error: no previous page in this tab` once its history is
used up, and the tab stays open for good (stale tabs pile up in the agent window). After this change, `abx back` in a
tab with no previous page *and* an opener that is still open does what a person does — closes the tab (Cmd+W) — and
continues in the tab that opened it: prints `closed tab: <url of the closed tab>` and ends with
`url=<opener url> title=<title>`. Later commands act in the opener.

**Design (tier high: one new CDP method).**
- No new command: `back` already fails exactly where a person would close the tab. With history left, `back` is
  unchanged (navigates back in this tab).
- The opener is Chrome's `openerId` for the current tab from `Target.getTargets` (set even for `rel=noopener`,
  DESIGN-abx.md "New tabs"). abx only ever adopts a tab whose opener was its own current tab, so the opener is always
  the agent's. A tab with no opener (the agent's own window, created by `Target.createTarget`) or whose opener is gone
  is never closed: `error: no previous page in this tab`, as today.
- Close with `Target.closeTarget` on the browser connection (new allowlisted method; DECISIONS.md + TELLS.md entry).
  The page sees what a person's Cmd+W makes it see (pagehide/unload in the closed tab, visibilitychange in the one
  Chrome shows next). Frontmost app is recorded before and restored after, like every act.
- Chrome may show a different tab than the opener after the close (e.g. another tab the opener opened earlier). abx
  cannot activate a tab without a tell (`Target.activateTarget` / `Page.bringToFront` are forbidden), so it reads
  the opener's `document.visibilityState` in the isolated world; if the opener stays hidden, the command fails with
  an `error:` that says so (acting there would be input into a hidden tab, TELLS B5) and asks for the user.
- Not paced: closing a tab sends nothing to the site.

**Out of scope.** A separate `abx close` command; closing tabs the agent did not adopt; cleaning up stale tabs from
earlier runs; switching between arbitrary tabs.

**Done when / proof.**
- Unit (`abx/tests/test_back_close.py`, red before the change): back with no history in an adopted tab closes it via
  browser-level `Target.closeTarget` and continues in the opener (state + output); back with history navigates and
  closes nothing; no opener / opener gone → the old error and nothing closed; opener hidden after the close → error.
- Allowlist: `Target.closeTarget` added to `abx/tests/test_allowlist.py` ALLOW (added line only).
- Integration (`stealth-check/t_abx.py`, local probe only): after the existing new-tab and `back` checks, a second
  `abx back` in the adopted page2 tab prints `closed tab:` + `url=…/index.html?tag=it`, the page2 target is gone from
  `/json/list`, and a click on the opener lands visible + focused; the probe-wide tells checks still pass.

**Tier.** high (new CDP method `Target.closeTarget`).

**r1 change (coder).** The opener-visibility check above was dropped after the integration run and a spike showed
`visibilityState` follows focus emulation and window occlusion, not which tab Chrome shows
(`r1-coder/spike-visibility-NOTE.md`). The proof list's "opener hidden after the close → error" becomes "opener
reported hidden still continues there"; that test change awaits the verifier's ruling.
