# #175 A normal status on another site no longer ends a 429'd site's backoff streak

- **Goal**: when site B answers 429 and the agent goes back (or clicks away) to site A, B's 429 streak keeps
  counting, so B's next 429 waits the doubled 240-288 s (then 480 s ... 30 min) instead of 2 min again. Today
  `Pacer.response(domain, status, landed_domain)` pops the streak of both the paced and the landed domain on any
  normal status. For `back` or a click, the paced domain is the page the act started on (B's error page), which
  answered nothing; only the landed domain answered. Fix at that line: a normal status ends only the streak of the
  domain that answered, `landed_domain or domain`.
- **Out of scope**: which domains a 429/503 holds and escalates (both, unchanged, #13 R2-1); status 0 handling;
  `cli.py` callers; `Pacer.after`/`before`; any CDP method; the gap and cap distributions.
- **Done when / proof**: a FakeTime unit test in `abx/tests/test_pace.py`: 429 on b.com, then
  `response('b.com', 200, 'a.com')`, then another 429 on b.com waits 240-288 s; red on main's `pace.py`, green on
  the branch. Also the issue's click path (a click on a.com lands on b.com's 429, back, click again: 240-288 s). A
  paired test that the landed domain's own streak still ends on its normal status. The existing
  `test_normal_response_resets_backoff` (same domain) passes unchanged. Full unit suite green. A fake-clock repro
  script (`r1-coder/repro.py`) run on main's code and on the branch shows the second wait go from ~130 s to 240-288 s.
  `abx/tests/CONTRACT.md` and `DESIGN-abx.md` describe `Pacer.response` as it now behaves.
- **Tier**: small. One method in `pace.py` (a few lines), no state format change, no CDP method, revert is one
  commit. It only lengthens waits (the D12 stealth direction), never shortens one.
