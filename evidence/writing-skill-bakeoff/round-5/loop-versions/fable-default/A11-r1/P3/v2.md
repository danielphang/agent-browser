`cmd_tabs` in `abx/abx/cli.py` prints a bare `KeyError` as its error and exits 1 if the current tab closes while the command runs. The error tells the agent nothing about what happened or what to do next.

`cmd_tabs` indexes `pages[self.tab.target_id]` at `abx/abx/cli.py:596-597` without checking that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s, the lookup raises `KeyError`. A login popup that closes itself is one way this happens.

The window is a few milliseconds wide, so this is rare. `cmd_tabs` reports no false success.

The repro uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The reviewer reproduced it, and `evidence/issues/350-tabs-list/r1-review/repro-closed-current.txt` records the output.

To fix it, raise a `Fail` with a plain message, for example `this tab was closed; run the command again`, when `chain[0]` is not in `pages`. The reviewer also offered folding this into the follow-up issue as an alternative, but the finding does not identify that issue, so make the fix here.

The code reviewer raised this in round 1 of the code review of pull request #375 (for issue #350), and the pull request merged with the finding deferred. `evidence/issues/350-tabs-list/r1-review/verdict.json` records it as finding RV350-1. The reviewer rated its severity as a nit.
