`cmd_tabs` prints `error: KeyError: 'C'` and exits 1 if the current tab closes while the command runs. The error tells the agent nothing about what happened or what to do next.

This is finding RV350-1 from code review round 1 of PR #375 (issue #350), deferred at merge. The reviewer rated its severity as a nit.

`cmd_tabs` indexes `pages[self.tab.target_id]` at `abx/abx/cli.py:596-597` without checking that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s, the lookup raises `KeyError`. A login popup that closes itself is one way this happens.

The window is a few milliseconds wide, so this is rare. It reports no false success.

The repro uses a fake browser whose second target list lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The output is saved in `evidence/issues/350-tabs-list/r1-review/repro-closed-current.txt`. The reviewer reproduced it.

The suggested fix is to raise a `Fail` with a plain message, for example `this tab was closed; run the command again`, when `chain[0]` is not in `pages`.
