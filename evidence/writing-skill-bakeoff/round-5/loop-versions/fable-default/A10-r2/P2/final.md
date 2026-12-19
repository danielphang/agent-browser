Loop 5 has six PRs merged on main as of 11:14 +0800 today, and the one thing I need is one unlocked `t_abx.py` run on main.

**Why I need the run:** #235 (PR #333) merged unproven. The locked screen kept nine focus and frontmost checks from running. Its report says it needs that one unlocked run.

**Merged:**
- #197 adds a test that checks `SKILL.md`'s act-command list against the parser (PR #367)
- #313 date recipe fix, plus part lookup after the pacer's wait (PR #368)
- #345 adds `--settle` to type, which waits for the page after the last key (PR #369)
- #346 makes a click on a native range input press the thumb, so the value stays (PR #373)
- #350 makes tabs list the agent's own tab chain, with the current tab marked (PR #375)
- #235 slow-loading page not handed off as hung (PR #333)

**Deferred at merge:**
- #313: three nits and the browser proof, now #370 and #371
- #345: two verifier nits, now #372
- #350: five nits, now #377
- #235: three nits, now #378

**Lane A2 trial (L5-P1):** I have not computed the four success measures yet for loop 5, so I can't yet say whether to keep lane A2 or revert to a serial lane A.
