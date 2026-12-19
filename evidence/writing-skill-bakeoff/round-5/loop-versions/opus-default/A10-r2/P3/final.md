### `tabs` fails with an unhelpful `KeyError` if the current tab closes mid-command

Fix `cmd_tabs` so that it raises a `Fail` with a plain message (for example `this tab was closed; run the command again`) instead of `error: KeyError: 'C'` when the current tab disappears from the second `Target.getTargets` result. The reviewer suggests raising it when `chain[0]` is not in `pages`. The finding does not say how `chain[0]` relates to `self.tab.target_id`; reading `abx/abx/cli.py` near lines 596-597 would resolve this.

Decision for the project owner: fix this here, or fold it into the follow-up issue? The finding does not name the follow-up issue, so if you choose to fold it in, please name that issue.

Source: finding RV350-1 from code review round 1 of PR #375 (issue #350). Severity: nit. PR #375 merged with this finding deferred.

### Where

`abx/abx/cli.py:596-597`

### Problem

Attach gets the first target list, and `cmd_tabs` gets the second. If the current tab closes between the two (for example, a login popup that closes itself), the agent running `abx` gets `error: KeyError: 'C'` and exit 1. That message tells the agent nothing.

The reviewer estimates that the window is a few milliseconds wide and that this is rare.

The failure does not report false success.

### Reproduction

The repro uses a fake browser whose second `Target.getTargets` result lacks the current tab `C`:

```
$ cd abx && uv run python ../evidence/issues/350-tabs-list/r1-review/repro-closed-current.py
error: KeyError: 'C'
exit 1
```

Script and output: `evidence/issues/350-tabs-list/r1-review/repro-closed-current.py` and `repro-closed-current.txt`.
