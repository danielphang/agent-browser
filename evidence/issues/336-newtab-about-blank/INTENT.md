# #336: a new tab whose page has not arrived is not an empty about:blank page

**Goal.** A click on a `target=_blank` link to a slow site no longer reports `new tab: about:blank` and
`url=about:blank title=`. Chrome opens the new tab on an empty document and answers abx's reads there at once while
the site's page is on its way, so abx read that empty document as the page. The click now names the URL the tab is
loading (`new tab: <url>`) and ends with `url=? (page still loading; run snapshot)`. `snapshot` and `text` in that tab
exit 1 with `error: the page is still loading …`, the message #235 gives for a page Chrome holds, until the page
arrives. After that they read it as usual. `back` from that tab closes it and names the URL it was loading, not
about:blank.

How abx tells the two documents apart (`r1-coder/repro/probe-main-*.txt`, Chrome 159): the tab's one history entry
has no URL until its first page commits. abx's own fresh window, and a popup its opener writes into, have the entry
`about:blank`. `Tab.location()` already reads history for Chrome's error page. It now reads it for a page that reads
as about:blank too, and an entry with no URL means no page yet.

**Out of scope.**
- Making the click wait for the new tab's page. Today the act settles on the empty document within about a second,
  and it still does. It now says the page is still loading instead of naming about:blank.
- A new tab where nothing ever commits, such as a link to a 204 No Content response (`probe-main-edges.txt`,
  nocontent). Chrome keeps the same empty document and history entry there, so abx says "still loading" until the
  agent leaves with `back` or `open`. Main said about:blank.
- Other reads of a tab with no page yet. `screenshot` still saves the empty tab, and `wait --text` keeps waiting as
  before.

Added during r1: `text` now exits 1 "still loading" whenever `Tab.location` gives no url. That includes a page Chrome
holds for a pending navigation (#235), where main printed `ok` and no text (`r1-coder/red-text-held.txt`).
`snapshot` already exited 1 there, from its AX read. `test_slow_page.py` has a new case for `text`.

**Done when / proof.**
1. Unit tests (`abx/tests/test_new_tab_loading.py`) drive `cli.main` against a fake Chrome that does what the probe
   saw. The click opens a tab whose history entry has no URL and whose reads answer as about:blank. Red on main, green
   on the branch: the click prints `new tab: <slow url>` and `url=?`, and never about:blank; `snapshot` and `text`
   there exit 1 "still loading"; `back` prints `closed tab: <slow url>`. Green on both: once the page arrives,
   snapshot shows it, and abx's own about:blank window still snapshots as `about:blank · `.
2. The issue's flow on a real Chrome, in `t_abx.py` (local page, a site that holds the new tab's page until the check
   lets it go): `click` exits 0 with `new tab: <url>` and `url=?`, never about:blank; `snapshot` exits 1 "still
   loading"; after the site answers, `wait --text` finds the page's text.
3. Full unit suite and `t_abx.py` green, tests-untouched diff empty past the tests commit.

**Tier.** Small: two modules (`page.py`, `cli.py`), no new CDP method (`Page.getNavigationHistory` is on the
allowlist and is browser-side, so the page cannot see it). The coder writes the failing tests first.
