Loop 5 has six PRs merged on main as of 11:14 (+0800) today, and I need one `t_abx.py` run on main from you with the screen unlocked.

**Why I need it:** #235 merged with 9 focus and frontmost checks not exercised because the screen was locked, so it is still unproven.

**Merged:**
- #197 (PR #367): test that checks SKILL.md's act-command list against the parser
- #313 (PR #368): fixes `type` for a date recipe without a field before it, and for the part lookup after the pacer's wait
- #345 (PR #369): `type --settle` waits for the page after the last key
- #346 (PR #373): `click` now presses a native range input's thumb, so the value stays
- #350 (PR #375): `tabs` lists the agent's own tab chain, with the current tab marked
- #235 (PR #333): abx no longer hands off a page still loading from a slow site as hung

**Deferred at merge:**
- #313: #370 and #371 hold the three nits and the browser proof.
- #345: #372 holds the two verifier nits.
- #350: #377 holds the five nits.
- #235: #378 holds the three nits.

**Lane A2 trial (L5-P1):** I haven't computed the success measures for loop 5 yet, so there is no call yet on keeping it or reverting to a serial lane A.
