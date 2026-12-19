# #285 A page Chrome shows again without asking the site is not an answer from it

**Goal.** After an act, abx reads the new document's HTTP status and hands it to `Pacer.response`. On a 429 or 503
it holds the site and doubles the streak. On any other status it ends the streak. It does this for every new document, even
one Chrome showed without sending a request. Two such documents exist after `back`:

- A page from Chrome's HTTP cache. Its navigation entry has `transferSize` 0.
- A page restored from the back/forward cache. This is the same document as before, older than the page the act
  left, and it still carries its first load's entry.

So `back` to a cached 429 prints `backoff: … waits 241s` and doubles the hold with nothing sent. A `back` (or a page's
own Back button) to a restored 200 page wipes the streak, so the next 429 waits 2 min instead of 4. After this
change only a document fetched from the site for this act moves holds or streaks. A page Chrome showed from its cache
still logs its status, and holds and streaks stay as they were. An error status prints with a note that nothing was sent.

**Design (measured before coding, `r1-coder/repro/`).**
- `transferSize > 0` on the navigation entry means it came from the site. This holds for a fresh load, a
  no-store page on `back`, a cross-origin redirect to a 429, and a service worker that passes the request through.
  A page from the HTTP cache reads 0.
- Exception: Chrome's own error page for an empty-body 429 always reads `transferSize` 0 and `deliveryType` "cache",
  even on a fresh fetch (`repro/empty429.txt`). The issue's rule alone would stop holding the site after a real
  empty-body 429, a new early-retry tell (D12). So Chrome's error page still counts as fetched. The cost is that a
  cached empty-body 429 shown again by `back` still counts, as it does today.
- A back/forward-cache restore keeps its first load's `navigate` entry and `transferSize`. Its
  `performance.timeOrigin` is older than the document the act left (`repro/entries.txt` C, D, H). This holds whether
  `abx back` or the page's own `history.back()` caused it, so the rule compares the two documents instead of asking
  which command ran (the issue proposed `type == "back_forward"` after `back`, which misses the page's own Back
  button). The `back-forward-cache-restoration` entries Chrome 158 reports stay empty, so they cannot be used.
- No new CDP method. One more isolated-world read of the navigation entry (`Runtime.evaluate`, already
  allowlisted), only when the act ended on a new document.

**Out of scope.** Reading `Retry-After` (needs the Network domain). A back/forward-cache restore going *forward*
(page script `history.forward()`) still counts as it does today, since abx has no `forward`. A cached empty-body 429
(Chrome's error page) still counts, as above. Which site `back` paces on (#275) and the landed-domain reset (#175).

**Done when / proof.**
- `abx/tests/test_status.py`, added lines only, red on main and green on the branch:
  - A cached entry (`transferSize` 0) with status 429 leaves `backoff` and `next` as they were and prints no
    `backoff:` line.
  - A restored page (older `timeOrigin`, its first load's 200 entry) after `back` keeps the streak, and so does one
    after a click.
  - A 429 page fetched again on `back` still doubles the streak.
- `stealth-check/t_abx.py`, added in the tests commit, on a new cacheable [::1] 429 route (the existing `Busy` is
  no-store since #275). Check 195 changed after that commit (a9027aa2), and the r1 verifier rules on that change:
  - `back` to the cached 429 page sends nothing, prints no `backoff:` line, and leaves pacing.json's backoff `{::1: 1}`.
  - `back` to a 200 page restored from the back/forward cache sends nothing and keeps the streak. The page's own
    `pageshow` says it was restored. It is cacheable, because the headed Chrome never keeps a no-store page in that
    cache (`r1-coder/repro/replay195-nostore.txt`).
  - A fresh empty-body 429 still prints `backoff:` and holds `::1`, as a regression guard for the error-page exception.
- The real-CLI run `repro/e2e.py` on the branch, against `repro/e2e-main.txt`: S1 to S3 no longer touch pacing.json,
  and S4 still holds.

**Tier.** standard. One function (`Run.check_status`) and one new read. No new CDP method, input or tell. It changes
when the D12 hold is written, so the stealth risk (a missed hold after a real 429) has its own integration check.
