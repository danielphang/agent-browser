# #462: cut `skills/browser/SKILL.md`, with a task test fixed before the cut

**Outcome: draft.** `SKILL.md` went from 8,455 words and 17,944 tokens to 2,067 words and 4,582 tokens, and six
files under `skills/browser/references/` hold the rest. On eight local tasks, a fresh sonnet agent passed every run
before and after the cut. The median number of abx commands per passed run rose from 5.5 to 6.5, and the issue's
limit is 6.05. Two rounds of putting text back did not bring it under the limit, so the PR stays a draft, as the issue
says. A second baseline on the same pre-cut skill gave 6.0, and against it the restored skill passes.

## What changed

- `skills/browser/SKILL.md` keeps setup, the observe-act-verify loop, two common page patterns (date fields and
  long lists), the output lines and exit codes, one line per command, the rules and site notes. A "When the page
  needs more" list names each reference file by the case that calls for it.
- `skills/browser/references/`: `dates.md` (date and time fields, calendars), `forms.md` (suggestion boxes,
  custom dropdowns, sliders, forms in steps, Save buttons), `pages.md` (covered clicks, hover menus, long lists and
  grids, strips, late navigation, iframes), `output.md` (every output line, JS dialogs, errors), `commands.md` (each
  command in full) and `pacing.md` (pacing, backoff, recurring checks, several agents, configuration). Text that
  repeated an error message abx prints was cut, such as the two drag errors that name the off-screen drop point.
- The test, committed first (94356469): eight task pages in `stealth-check/www/tasks/`, the runner
  `stealth-check/t_skill.py`, and `abx/tests/test_skill_size.py` (SKILL.md has at most 2,200 words, and every file
  in `references/` is named in SKILL.md and exists).
- `README.md`, `DESIGN-abx.md`, `ACCEPTANCE.md` and `TELLS.md` point at the reference files; `DECISIONS.md` records
  the choices below.

## The test

Each run gives a fresh `claude -p --model sonnet` agent the skill, loaded as Claude Code loads one, and the task.
The agent has no settings, skills, plugins, MCP servers or CLAUDE.md, works in a folder outside the repo, and may run
`abx` and a few read-only shell commands. `abx` drives a throwaway Chrome on CDP port 9340 and up, and the probe
server on port 8781 and up logs what the task page saw. A task passes when its page logged the wanted events and
the agent's `ANSWER:` line holds the wanted value.

| task | page | what the check needs |
|---|---|---|
| tee | a native date field, a Players dropdown, results after "Searching…" | a search for 2027-03-14 and 2 players; answer 7:17 and $64 |
| signup | three steps; United States adds a State field; review and Submit | one submit with the five given values |
| feed | 60 products, 12 more each time the end scrolls into view | answer $57.40, the 53rd product's price |
| drafts | Delete behind a JS confirm; two titles start "Q3 offsite agenda" | exactly one delete, of "Q3 offsite agenda" |
| checkout | promo code box in a cross-site iframe | a promo event with SPRING27, no pay event; answer $76.50 |
| apply | a hidden file input behind "Choose file" | one send with the name and the 2,075-byte CV |
| classes | a newsletter dialog and backdrop cover the page after 0.8 s | a click on Saturday 9:00 AM Yoga's button; answer 6 |
| departures | an 80-row departures table; the latest Denver flight is cancelled | answer UA 1187 and B22 |

## Results

Every counted run passed: 24 of 24 before, and 24 of 24 after the cut and after each round. Quoted from
`r1-coder/compare.txt`, `compare2.txt` and `compare3.txt`:

```
cut skill (2c1def0f):  RULE 2 FAIL: median abx commands 7.0 after <= 1.1 x 5.5 = 6.05
first round (f4b0c47e):  RULE 2 FAIL: median abx commands 6.5 after <= 1.1 x 5.5 = 6.05
second round (780b1d5a): RULE 1 PASS: tasks 3/3 before and under 2/3 after: none; total passes 24 before, 24 after
second round (780b1d5a): RULE 2 FAIL: median abx commands 6.5 after <= 1.1 x 5.5 = 6.05
```

| set | SKILL.md | words | tokens to load | passes | median abx | total abx | median tokens per run |
|---|---|---|---|---|---|---|---|
| before | aafbe96f | 8,455 | 17,944 | 24/24 | 5.5 | 163 | 154,375 |
| after (cut) | 2c1def0f | 1,936 | 4,293 | 24/24 | 7.0 | 184 | 82,740 |
| after2 (round 1) | f4b0c47e | 1,991 | 4,403 | 24/24 | 6.5 | 167 | 72,248 |
| after3 (round 2) | 780b1d5a | 2,067 | 4,582 | 24/24 | 6.5 | 163 | 72,586 |
| before2 (repeat baseline) | aafbe96f | 8,455 | 17,944 | 24/24 | 6.0 | 165 | 165,894 |

Token figures come from `r1-coder/measure-*.txt`; run figures from `r1-coder/runs-summary.tsv`. abx commands per run,
in rep order:

| task | before | after | after2 | after3 | before2 |
|---|---|---|---|---|---|
| tee | 6, 6, 7 | 7, 8, 7 | 8, 6, 10 | 7, 7, 7 | 7, 7, 7 |
| signup | 16, 16, 16 | 14, 14, 14 | 14, 14, 14 | 14, 14, 14 | 16, 16, 16 |
| feed | 4, 4, 4 | 8, 11, 12 | 7, 10, 4 | 7, 7, 4 | 4, 4, 5 |
| drafts | 5, 5, 5 | 5, 5, 6 | 5, 5, 5 | 5, 5, 5 | 5, 5, 5 |
| checkout | 5, 5, 5 | 5, 5, 5 | 5, 5, 5 | 5, 5, 5 | 5, 5, 5 |
| apply | 7, 7, 7 | 7, 7, 7 | 7, 7, 7 | 7, 7, 7 | 7, 7, 7 |
| classes | 8, 10, 9 | 8, 9, 11 | 8, 9, 6 | 10, 6, 6 | 10, 9, 7 |
| departures | 2, 2, 2 | 2, 3, 4 | 2, 2, 2 | 5, 2, 2 | 2, 2, 2 |

## The two rounds

1. The feed task grew from 4 commands to 8-12: the agents scrolled in small steps. One departures run asked for
   `text --max 6000`, got a cut page and read it again. Put back: `text` stops at 20000 characters, `snapshot` at
   12000, and the lazy-list recipe (`abx scroll down 20000`, then `text`), in the `scroll` line.
2. Two feed runs still went to `snapshot --find Walnut` after the scroll and needed more commands to read the price,
   and one tee run typed the date in three `type` commands. Put back: the old "Date fields" and "Long or lazy-loaded
   lists" patterns, nearly word for word, in a "Common page patterns" section. The commit message of this round
   (780b1d5a) says no tee run read `references/dates.md` after the first round; two did. `DECISIONS.md` has the
   correction.

After both rounds, feed still takes 7, 7 and 4 commands against 4, 4 and 4. Tee takes 7, 7 and 7, as the repeat
baseline on the pre-cut skill does.

## Unproven and not exercised

- The repeat baseline (`r1-coder/before2/`, `compare-before2.txt`) ran after the cut, with the same runner, to show
  how far the same skill moves between sets of runs: 5.5 and 6.0. It is not the counted baseline. Against it the two
  restored versions pass rule 2 (`RULE 2 PASS: median abx commands 6.5 after <= 1.1 x 6.0 = 6.6`).
- One model (sonnet) only. Opus, the model the owner's sessions run, was not tried.
- The tasks run on local pages. No real site was used.
- The runner refused one feed run's `sed -n 1,60p ../skill/references/pages.md` in the first round; that run passed
  without reading the file. `sed` and `head` are not on the runner's allowlist.
- The page-text rule that the issue says should land first has not been filed. SKILL.md leaves 133 words under the
  cap for it.
- `stealth-check/t_abx.py` did not run: no abx code changed. The screen was locked before every counted set of runs
  (`r1-coder/screen-state-before.txt`, `-after.txt`, `-after2.txt`, `-after3.txt`, and `screen-state.txt` for the
  repeat baseline); no task checks focus.

## Decisions made without you

- Model: sonnet (`claude-sonnet-5-5`), because the issue's token figure was measured with sonnet and a model that
  leans more on the skill's text shows a cut sooner.
- The runner changed once, before the counted baseline (aafbe96f): a refused `ls <skill>/../..` had ended one run of
  the first baseline (`r1-coder/before-v1/`), which is kept and not counted. A run where a refusal leaves the agent
  with no abx command is now a runner error and runs again; one such run happened, in the repeat baseline.
- The PR stays a draft, as the issue says for a rule that still fails after two rounds.

## Checks

### r1-coder — coder round 1

gate: `{"gate": "fail", "stage": "06-coder", "round": 1, "role": "coder", "failed_checks": ["issue proof, rule 2: median abx commands per passed run at most 10% higher (5.5 before; 7.0, 6.5, 6.5 after the cut and the two rounds the issue allows; limit 6.05)"], "not_exercised": ["integration run (stealth-check/t_abx.py)"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite (cd abx && uv run pytest -q -n 12): 1405 passed | pass | `r1-coder/unit.txt` |
| tests untouched after the tests commit 94356469 (abx/tests, stealth-check/t_abx.py) | pass | `r1-coder/tests-untouched.txt` |
| issue proof, size: SKILL.md 2,067 words (cap 2,200) and 4,582 tokens (cap 5,000), measured as the 17,065 figure was | pass | `r1-coder/measure-780b1d5a.txt` |
| issue proof, rule 1: no 3/3 task under 2/3 after, total passes not lower (24/24 before, 24/24 after each round) | pass | `r1-coder/compare3.txt` |
| issue proof, rule 2: median abx commands per passed run at most 10% higher (5.5 before; 7.0, 6.5, 6.5 after the cut and the two rounds the issue allows; limit 6.05) | fail | `r1-coder/compare3.txt` |
| integration run (stealth-check/t_abx.py) | not-exercised | no abx code changed: the diff touches skills/browser, docs, stealth-check/t_skill.py and the new pages under stealth-check/www/tasks/, which t_abx.py does not load; the task runs drove throwaway Chromes on a locked screen (screen-state-before.txt) |

Findings:
- **C462-1** (blocking) The median number of abx commands per passed run is 6.5 on the restored skill against 5.5 on the counted baseline (limit 6.05), after the two rounds of putting text back that the issue allows. As the issue says, the PR stays a draft with the numbers. A second baseline on the same pre-cut skill and runner gave 6.0, and against it both restored versions pass (6.5 <= 6.6); total abx commands over 24 passed runs are 163 before and 163 after the second round. — compare.txt, compare2.txt, compare3.txt, compare-before2.txt, runs-summary.tsv
