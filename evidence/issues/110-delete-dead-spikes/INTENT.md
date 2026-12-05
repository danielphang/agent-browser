# #110 — Subtraction: delete dead spike scripts and PLAN.md

**Goal**: remove files that can no longer run or that describe a superseded design, so a cold reader is not misled:
`stealth-check/t_patchright.py`, `t_pr2.py`, `t_zendriver.py` (import patchright/zendriver, which
`abx/pyproject.toml` does not declare) and `rt_enable.py` (a one-off `Runtime.enable` sender to a hard-coded port 9333;
runnable, but unreferenced) — 41 lines, no reference outside `evidence/` and `PLAN.md` ("CLI on patchright",
replaced by `DESIGN-abx.md`), plus the mentions of `PLAN.md` in `README.md` (layout block), `ACCEPTANCE.md:12`
and `REPORT.md:59` (a dangling "warm-up step from PLAN.md"; now points at the open issue #21).

**Out of scope**: part 3 of the issue (moving raw evidence out of git) — it changes `WORKFLOW.md` and the issue says
it needs the operator's yes; left for the operator. `stealth-check/t_b5.py` and `t_focus2.py` also import
patchright but are cited as evidence by `DECISIONS.md:34` / `TESTS.md:46` / `t_abx.py` comments; not named by the
issue, so proposed as a follow-up instead of deleted here. No code under `abx/` changes; mentions under `evidence/`
are historical records and stay.

**Done when / proof**: (a) the five files are gone; (b) `git grep` for their names outside `evidence/` returns
nothing (saved as `r1-coder/refs-after.txt`, with `refs-before.txt` for contrast); (c) unit suite green
(`r1-coder/unit.txt`); (d) tests untouched (`r1-coder/tests-diff.txt` empty).

**Tier**: small (docs/dead-file deletion, trivially undone with `git revert`). Docs-only: no tests-first commit.
