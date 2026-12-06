# #166 One challenge page counts again on every look

**Goal.** A challenge doubles the pacing multiplier (every gap on every site, for 24 h, capped at 4x). Today
`Run.check_challenge` doubles it each time it sees a challenge, after every act and on every snapshot. The skill
tells the agent to `abx snapshot` after the user says they solved it, so a check that is still showing counts twice
and every site runs at 4x for a day although the site was sent nothing new. When this is done, one challenge
document counts once, however many times abx looks at it; a new challenge document (a reload, another page) counts
again; and a challenge on a domain pacing skips (localhost, 127.0.0.1, `ABX_PACE=0`) never touches the shared
multiplier. The `challenge:` hand-off line and exit 3 stay on every look.

**Smallest change.** In `check_challenge` (`abx/abx/cli.py`), when a challenge is seen, read the document's identity
with the existing `DOC_JS` (`performance.timeOrigin`, isolated world, no new CDP method) and call
`Pacer.challenge()` only if it differs from the one kept in the agent's state file and the page's domain is not
pace-skipped. `pace.py` stays as it is.

**Out of scope.** Making the multiplier per-domain (it stays global; recorded in DECISIONS.md as kept on purpose,
the conservative choice). The challenge detector itself, the 429/503 backoff, the 24 h decay, the cap of 4.

**Done when / proof.**
- Unit (`abx/tests/test_challenge_count.py`, a fake Chrome driving whole commands through `Run.main` + `Run.close`):
  `open` then `snapshot` of one challenge document both exit 3 with the `challenge:` line and leave
  `multiplier() == 2.0`; a new challenge document on the next snapshot gives 4.0; a challenge on localhost or with
  `ABX_PACE=0` leaves 1.0. Red at the tests commit, green with the fix.
- Integration (`stealth-check/t_abx.py`, throwaway Chrome on 9335): the 127.0.0.1 block page, opened and looked at
  again, hands off twice and leaves the multiplier at 1; a block page on `[::1]` (paced, like the 429 server),
  opened and then snapshotted twice, hands off three times and leaves `"mult": 2.0` in `pacing.json`. The existing
  "challenge: multiplier bumped + screenshot" check (2.0) now reads the multiplier after those looks.

**Tier.** small: one module (`cli.py`, a few lines), easy to undo; no new CDP method or tell. The agent-state key
it adds is a cache (losing it at most counts one document a second time). It lowers pacing compared with main only
in the double-count case the issue measured.
