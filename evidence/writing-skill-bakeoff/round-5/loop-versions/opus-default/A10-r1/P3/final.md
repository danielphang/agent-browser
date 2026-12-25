### `abx tabs` crashes with `KeyError` if the current tab closes mid-command

`cmd_tabs` (`abx/abx/cli.py:596-597`) indexes `pages[self.tab.target_id]` without checking that the current tab is still in the second `Target.getTargets` target list. The tab can close between attach's target list and `cmd_tabs`'s target list, for example a login popup that closes itself. When that happens, the agent gets `error: KeyError: 'C'` and exit 1, which tells it nothing.

The window is a few milliseconds wide, so this is rare, and it never falsely reports success.

### Reproduction

The repro uses a fake browser whose second target list lacks the current tab `C`.

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
```

Script and output: `evidence/issues/350-tabs-list/r1-review/repro-closed-current.py` and `repro-closed-current.txt`.

### Suggested fix

Choose one:

- When the current tab is not in `pages` (the review states this check as `chain[0]` not in `pages`), raise a `Fail` with a plain message, for example `this tab was closed; run the command again`.
- Fold this into the follow-up issue the review mentions (the review does not give its number).

### Origin

This is finding RV350-1 (severity nit, correctness lens) from code review round 1 of PR #375 for #350. PR #375 merged with this finding deferred. Details: `evidence/issues/350-tabs-list/r1-review/verdict.json`.
