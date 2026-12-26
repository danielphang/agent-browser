# Remove forward, tabs, wait --url, wait --value and the sorted mark (#461)

**Goal.** abx loses five things no agent has used on a real site: the `forward` and `tabs` commands, the
`wait --url` and `wait --ref --value` options, and the `sorted <value>` state that `snapshot` prints on a sorted
column or row header. Each has another route to the same result (the issue's table). Their code, tests, integration
checks, fixtures, skill text, `--help` lines, README rows and design entries go with them, and `DECISIONS.md` records
the removal with the issue's reason.

**Out of scope.** Named profiles (a separate issue: they touch `chrome.py` launch settings and `t_profiles.py`). The
kept features: `wait --gone`, `wait --ref --state`, `drag`, `type --settle`, and the grid row range with `HOLDER_JS`,
`_holder` and `_attrs`. No new behaviour, no new CDP method.

**Done when / proof.**

- `abx forward`, `abx tabs`, `abx wait --url …` and `abx wait --ref … --value …` each exit 2 with argparse's own
  message, before abx touches Chrome (new unit test, red on main, green on the branch). No handler code for any of
  them remains (a grep of `abx/abx/`, saved).
- The unit suite and `stealth-check/t_abx.py` pass. The PR lists every deleted test and check, each with "covers
  removed behaviour" or "moved to <test>". Kept behaviour checked through a removed command is rewritten and stays:
  the `back` case from `test_forward.py`, the tabs-journey chain check (reads the act lines), the `--gone` and
  `--state` halves of the wait checks, the table-sort rows check, and the form-shadowing check (reads the row range).
- A regression run on the same local pages, main against the branch, shows `back`, `wait --text`, `wait --gone`,
  `wait --ref --state` and `snapshot` on a sortable table behaving as on main, apart from the missing `sorted` mark.
- The PR closes the follow-ups that concern only removed behaviour (#377, #441, #443; #439 is already closed) and
  names the findings in #436, #449 and #429 that the removal makes moot.

**Tier.** Standard: several modules (cli.py, page.py, tests, t_abx.py, fixtures, docs), no new CDP method, easy to
undo with a revert.
