Can you do one `t_abx.py` run on main with the screen unlocked? That's the only thing I need from you. The report says PR #333 (#235) needs this run: the locked screen kept the run from exercising its 9 focus and frontmost checks.

Loop 5 (burn-down), as of 11:14 +0800 today: six PRs merged on main.

- PR #367 (`e1c12349`): a test that checks `SKILL.md`'s act-command list against the parser (#197)
- PR #368 (`2c4ac472`, lane B): date recipe works without a field before it, and part lookup now happens after the pacer's wait (#313)
- PR #369 (`3ca93db0`, lane A): `--settle` waits for the page after the last key (#345)
- PR #373 (`dd3b3f3b`): clicking a native range input presses its thumb, so the value stays (#346)
- PR #375 (`84774172`): `tabs` lists the agent's own tab chain, with the current tab marked (#350)
- PR #333 (`149e4ccf`): a page still loading from a slow site is not handed off as hung (#235)

PR #368 (#313) merged without its browser proof. #370 and #371 now hold that proof and #313's three nits.

Other nits deferred at merge:

- #345: two verifier nits, now in #372
- #350: five nits, now in #377
- #235: three nits, now in #378

I haven't computed the lane A2 trial (L5-P1) measures for loop 5 yet, so the trial's result stays open until I compute them. If the trial misses any measure, lane A goes back to serial.
