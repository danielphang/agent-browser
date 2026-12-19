# #189 A paced wait longer than the agent's tool timeout is refused, not slept

- **Goal**: an act whose pacing wait (a per-window cap or a 429/503 hold) is longer than the agent can wait out ends at
  once with `error: paced: next act on <domain> allowed in Ns (<cap N per W | backoff after HTTP 429/503>); not
  waiting` (exit 1) and leaves `pacing.json` untouched, so no slot is reserved for an act that never happens and a
  retry is not pushed a full window later. The limit is `ABX_MAX_WAIT` (default 540 s: under Claude Code's 600 s
  foreground cap, leaving time to launch Chrome and run the act). A wait at or under the limit sleeps exactly as today,
  and its `paced: waiting` line now also names a backoff (`(backoff after HTTP 429/503 on <domain>)`), as it already
  names a cap. SKILL.md tells the agent which timeout to give act commands and what to do with the refusal.
- **Out of scope**: the gap distribution, the cap values and the 429/503 backoff schedule (D1, D12); any CDP method;
  what happens to a command killed for reasons other than a pacing wait; making `pace.Pacer` read the environment
  (the CLI passes the limit in, so `Pacer` keeps no limit unless given one).
- **Done when / proof**: FakeTime unit tests in `abx/tests/test_pace.py`, red on main's code: a wait over the limit
  raises `pace.TooLong` naming the domain, the seconds and the reason (cap, backoff), with `pacing.json` byte-identical
  and no sleep; a wait under the limit sleeps as today; the issue's killed-wait reproduction (`{"*": {"1h": 1}}`, the
  agent retrying every 600 s) no longer grows `hist` and the act runs once the window frees. A `cli.main` test against
  a fake Chrome: `abx open` on a held domain prints the refusal on line 1, exits 1, sends nothing to the page, takes no
  screenshot and leaves `pacing.json` unchanged; `ABX_MAX_WAIT` lowers the limit. `r1-coder/killed_wait.py` run on
  main's `pace.py` and the branch's shows main's waits growing (3600, 6600, 9600 s) and the branch's not. Full unit
  suite green.
- **Tier**: small. Two modules (`pace.py`, `cli.py`'s error path), no state format change, no CDP method; revert is
  one commit. Integration (`t_abx.py`) is lane A's and not run here.
