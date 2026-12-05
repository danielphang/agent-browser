# #108 Fail closed: Tab.call on a JS exception, Pacer.after on an active 429 hold

- **Goal**: two guards stop failing open. (1) `Tab.call` raises `CDPError` when the function threw in the page
  (`exceptionDetails`), as `Tab.eval` already does, so `click_node`'s hidden/opacity check (STYLE_JS) can no longer
  read a thrown error as "may be clicked" and go on to click. (2) `Pacer.after` never shortens a later `next` slot it
  finds on the *landed* domain, so an act paced on site A that lands on site B under a 429/503 hold keeps B's
  2-30 min hold instead of replacing it with a ~2.5 s gap (DECISIONS.md, #13).
- **Out of scope**: making text-node (StaticText) refs clickable (#66 / PR #89); changing the paced domain's own
  gap in `after()` (its `next` is the slot `before()` just reserved and waited for; taking max() there would skew the
  lognormal gap distribution of TELLS D1); any new CDP method; t_abx.py integration (lane A only).
- **Done when / proof**: new unit tests, red on main and green on the branch:
  `test_page.py` — `Tab.call` raises on `exceptionDetails`, and `click_node` on a node whose STYLE_JS throws refuses
  without dispatching any mouse event; `test_pace.py` — after a 429 hold on b.com, `after("act", "a.com",
  landed_domain="b.com")` leaves b.com's `next_allowed` at the hold and `before("b.com")` waits it out.
  Full unit suite green; tests-untouched diff shows only added lines.
- **Tier**: small (two modules, a few lines each, easy to revert).
