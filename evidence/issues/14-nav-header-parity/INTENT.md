# Issue #14 — navigation-header parity (TELLS B8, `hdr.fetch_meta.*`)

**Goal.** Measure, on the local probe server, the request headers Chrome sends for the document request of
(a) `abx open <url>` (CDP `Page.navigate`, transitionType=typed), (b) `abx click` on a link (same-tab and
target=_blank), and compare them with what a person typing the URL would produce (c). Make the comparison a gating
integration check so a regression (e.g. a Chrome update or an abx change that makes `open` stop looking typed) fails.
Then close B8 in TELLS.md / DECISIONS.md with the measured result, or file the fix if `open` is distinguishable.

**Out of scope.** Changing how `open` navigates (unless the measurement shows a tell and the fix is small); real
websites; the agent Chrome (9222); sub-resource / XHR headers (B10 covers side-channel requests).

**Done when / proof.**
- `stealth-check/server.py` can log every GET's request headers (order preserved) to a JSONL file.
- `stealth-check/t_abx.py` gating checks: `open` document request carries the typed-URL profile
  (`Sec-Fetch-Site: none`, `-Mode: navigate`, `-Dest: document`, `-User: ?1`, `Upgrade-Insecure-Requests: 1`, no
  `Referer`); a link click carries the link profile (`Sec-Fetch-Site: same-origin`, `-User: ?1`, `Referer` = the
  page clicked on); and the open and click header *name order* is identical apart from `Referer`.
- Raw evidence: the header log (`headers.jsonl`) and a side-by-side diff of (a) vs (b) in `r1-coder/`.
- (c) hand-typed URL: needs an unlocked screen and a person (or OS keystrokes) at a throwaway Chrome. If the screen is
  locked it is `not-exercised` and a follow-up issue captures it; the reference for (c) until then is the Fetch
  Metadata spec's user-typed navigation profile (site=none, user=?1, no Referer).

**Tier.** small/standard: test-harness + docs only unless a tell is found (no new CDP method, no abx code change).
