# Issue #13 — honour 429/503 and back off per domain (TELLS D12)

**Goal.** When a page an act lands on was served with HTTP 429 or 503 (and is not a challenge page), abx stops that
domain from being hit again too early: it records a per-domain backoff in the shared pacing state
(`$ABX_HOME/pacing.json`), says so on stdout (`backoff: HTTP 429 from <domain> …`), and the next act on that domain
waits it out (`paced: waiting Ns` on stderr *before* the sleep, `waited_s` and `status` in the action log). Repeated
429/503 on the domain double the wait; a normal response resets it.

**How the status is read.** No Network domain (by design): after an act, abx reads
`performance.getEntriesByType('navigation')[0].responseStatus` in its isolated world, only when the act loaded a new
document (`performance.timeOrigin` changed), so the same 429 page is never counted twice. No new CDP method.

**Retry-After.** A document's response headers are not readable from page JS, and the only other ways (Network domain,
or re-requesting the URL) are a tell or exactly the early retry D12 warns about. So abx cannot read `Retry-After`; it
applies a conservative backoff instead: 120 s × 2^(n-1) for the n-th consecutive 429/503 on the domain, capped at
30 min, +0–20 % jitter. This is recorded in DECISIONS.md and TELLS D12 (status: partial — an explicit Retry-After above
the backoff is still undercut).

**Out of scope.** Reading Retry-After via the Network domain; per-window caps (D1); 429s on subresources/XHR; changing
localhost / `ABX_PACE=0` skipping (both still never wait).

**Done when / proof.**
- Unit (`abx/tests/test_pace.py`, fake clock): a 429/503 sets the domain's next slot ≥ 120 s ahead and the next
  `before()` sleeps that long; consecutive ones double up to the cap; a 200 resets; other domains unaffected;
  localhost / ABX_PACE=0 never wait; the wait is announced before sleeping. Red before (`r1-coder/red.txt`), green
  after (`r1-coder/unit.txt`).
- Integration (`stealth-check/t_abx.py`, throwaway Chrome on 9335, a local server on `[::1]` that always answers
  429 + `Retry-After: 120`): `abx open` prints `backoff: HTTP 429`, logs `status: 429`; a second `abx open` on that
  domain is still waiting after 6 s, has printed `paced: waiting`, and the server received no second request.
  (`r1-coder/integration.txt`, `r1-coder/integration/transcript.txt`).

**Tier.** high (stealth/pacing behaviour, persisted state) — but no new CDP method and no real site; no acceptance run.
