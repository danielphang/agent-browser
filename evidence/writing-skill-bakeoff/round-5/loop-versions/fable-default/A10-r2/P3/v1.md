`cmd_tabs` fails with `error: KeyError: 'C'` and exit 1 when the current tab closes mid-command. The message tells the agent nothing about what happened or what to do next.

`cmd_tabs` at `abx/abx/cli.py:596-597` indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` answer. If the tab closes between attach's target list and `cmd_tabs`'s own, the lookup raises `KeyError`. A login popup that closes itself is one way this happens.

The reproduction script uses a fake browser whose second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
python exit 0
```

The fix is to raise a `Fail` with a plain message, for example `this tab was closed; run the command again`, when the current tab is not in `pages`.

The severity is nit. The window is a few milliseconds wide, so this is rare, and it reports no false success.

This is finding RV350-1 (correctness) from code review round 1 of PR #375 for issue #350, deferred at merge. The finding was reproduced; the full record is in `evidence/issues/350-tabs-list/r1-review/verdict.json` and `repro-closed-current.txt`.
