# #276 A block page served with 429/503 gets its backoff hold and its logged status

**Goal.** When an act lands on a new document that is both a block page (title `Just a moment...`, `Access denied`,
…) and an HTTP 429/503, abx still hands off to the user (exit 3, `challenge:` line first) and now also holds the site
(`backoff: HTTP 429 from <site>; …`, `pacing.json` `backoff {<site>: 1}`, next act there ≥ 2 min away) and logs the
status in `actions.jsonl`. Today `Run.act` runs `check_challenge()`, which raises, before `check_status(doc)`, so the
status of a block page is never read: no hold (next slot ~10 s away), `status: null` in the log, and a 403 block is
indistinguishable from a 429 one. The fix reads the status first, then looks for the challenge.

**Out of scope.** Challenge detection itself (titles, frames), the hold lengths and streak rule (`Pacer.response`),
`snapshot`'s challenge look (not an act; it reads no status), Retry-After (unreadable without the Network domain,
TELLS D12). No new CDP method, no new tell.

**Done when / proof.**
- Unit (`abx/tests/test_challenge_count.py`, added lines only): `cli.main(["open", …])` on a fake Chrome whose
  navigation loads a new document titled `Just a moment...` with status 429 (and 503) exits 3, line 1 `error:
  challenge`, line 2 the `challenge:` hand-off, prints `backoff: HTTP <status> from shop.test`, leaves
  `pacing.json` `backoff == {"shop.test": 1}` with the next slot ≥ 115 s away, and logs `status: <status>` on the one
  `actions.jsonl` row. A 403 block page logs `status: 403`. Main fails them (red.txt), the branch passes (unit.txt).
- Integration (`stealth-check/t_abx.py`, added lines only): a [::1] server answering 429 with title
  `Just a moment...`, opened with pacing on under its own agent and ABX_HOME: exit 3, the backoff line,
  `backoff {"::1": 1}`, ::1 held ≥ 115 s after exit, log row status 429.
- Docs: DESIGN-abx.md 429/503 bullet and skills/browser/SKILL.md backoff paragraph say a block page's status is
  read too.

**Tier.** small: one call order in one function (`Run.act`), no CDP method, easy to undo.
