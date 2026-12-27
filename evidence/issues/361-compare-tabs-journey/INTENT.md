# #361 Compare-in-tabs journey: three deals in new tabs, a slow and a redirecting detail page, a five-deep chain

**Goal.** An agent compares three hotels on a local results page with abx. Each `View deal` link opens its hotel
in a new tab, the agent reads the price and rating there, and `back` closes the tab and returns to the results
list. New fixture pages carry the journey. `stealth-check/www/tabsjourney.html` lists three hotels, each with a
`target=_blank` link to `tabsdetail.html?id=N`. Each detail page shows a fixed price and rating. One draws its
price 2 s after load, and one redirects once with `location.replace` before it shows anything. `chain.html?n=1` to
`n=5` each open the next page in a new tab. A new `stealth-check/t_abx.py` section drives both journeys.
`abx tabs` (#350) is on main, so the chain journey also checks the tab list after each step.

**Out of scope.** abx code, `stealth-check/server.py`, real websites. Popup windows (#131) and a tab opened during
`wait --text` (#130) have their own issues. A defect met on the way gets its own issue and is not fixed here.

**Done when / proof.**
- Red first: the new t_abx.py checks, committed alone, fail with no fixture pages in the tree (`r1-coder/red.txt`).
- For each of the three deals, in 2 of 2 fresh loads of tabsjourney.html: `click` prints `new tab:` with that
  deal's tabsdetail.html URL, `wait --text "per night"` exits 0, `snapshot` reads the price and rating the fixture
  gives that deal, and `back` prints `closed tab:` and then `url=` of tabsjourney.html.
- From chain.html?n=5, reached by four clicks from n=1, four `back`s each print `closed tab:` and `url=` of the
  page before, the last one chain.html?n=1. `abx tabs` after each click and each back lists the chain with the
  current tab marked (2, 3, 4, 5 tabs, then 4, 3, 2, 1).
- The app frontmost before each journey command is frontmost again 0.7 to 1.0 s after it returns, never the test
  Chrome. On a locked screen this check is `not-exercised`.
- The fixture pages post probe rows, so the probe-wide checks of the full run cover them. The full t_abx.py run
  passes and the unit suite is green.

**Tier.** small: three fixture pages and one t_abx.py section, no abx code, no new CDP method. The coder writes the
failing checks first. The screen was locked at start (`r1-coder/screen-state-start.txt`), so the focus checks of
the integration run will be `not-exercised`.
