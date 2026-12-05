# #106 — `abx back` closes an adopted tab and returns to its opener

Closes #106

## What changed

- `abx back` in a tab with no previous page, whose opener (Chrome's `openerId` from `Target.getTargets`) is still an
  open page, now closes that tab the way a person's Cmd+W does and continues in the opener: it prints
  `closed tab: <url>` and then `url=<opener url> title=<title>`. With history left, `back` navigates back as before.
  The agent's own window (no opener) or a tab whose opener is gone is never closed: `error: no previous page in this tab`.
- The close uses **`Page.close`** on the tab's own session, which runs the page's `beforeunload` first (round 1 used
  `Target.closeTarget`, which skipped it — finding V106-1, a new automation tell; fixed in rf1). abx then waits up to
  2 s for the target to leave `Target.getTargets` before saying `closed tab:`.
- If the page keeps itself open with "Leave site?", abx exits 3 (`this tab asks before leaving ("Leave site?") — ask
  the user …`), stays on that tab and skips the error screenshot (the page cannot answer while the dialog is up).
- Frontmost app recorded before the close and restored after. Not paced (nothing is sent to the site).
- Allowlist: `Page.close` added (DECISIONS.md, TELLS.md B11); `Target.closeTarget` added to the NEVER list.
- Docs: `skills/browser/SKILL.md`, `README.md`, `DESIGN-abx.md`, `TELLS.md`. Local test pages
  `stealth-check/www/tabs.html`, `leaveguard.html`; unit tests `abx/tests/test_back_close.py`; integration checks 75–78.

## Proof

- Issue proof on local pages (`r2-verifier/repro-proof-branch.txt`): a `target=_blank` click from the probe page,
  then `back` closes the adopted tab (gone from `/json/list`), prints the opener as `url=`, and the next snapshot is
  the opener; a grand → child → opener chain unwinds; the agent window refuses and closes nothing.
- Integration `t_abx.py` on the code head 79b3835: 78 PASS, 0 FAIL, 3 not exercised (screen lock only); all four #106
  checks pass, including "beforeunload first" and "'Leave site?' handed to the user (exit 3)"; probe-wide tell checks
  pass (`r2-verifier/it-branch.txt`).
- Main vs branch on the same reproductions: main fails every no-history `back` and leaves tabs open; the branch
  closes or hands off truthfully; no case where main does better (`r2-verifier/repro-proof-main.txt`,
  `repro-leaveguard-main.txt`).
- Unit suite: 354 passed on the PR head (`r1-review/unit.txt`) and on the rebased branch
  (`r2-gatekeeper/rebased-tests.txt`).
- Every changed test line is ruled in DECISIONS.md (r1 verifier ruling, r2 verifier ruling;
  `r1-review/tests-removed-lines.txt`).

## Unproven / not exercised

- **Focus/frontmost checks** (launch restore, no focus steal incl. the closing `back`, restore after a new-tab click):
  not exercised — the screen was locked (`com.apple.loginwindow`) in every integration run
  (`r2-verifier/screen-state-it.txt`, `r2-gatekeeper/screen-state.txt`). This diff **touches focus code**
  (`frontmost()`/`restore_front()` around the close in `cli.py` `close_to_opener`), so one unlocked `t_abx.py` run on
  main is needed to clear it.
- Chrome running `beforeunload` on a real user Cmd+W is documented Chrome behaviour, not reproduced here (no allowed
  way to send a browser Cmd+W); `Page.close` is documented by Chrome's own protocol to run the hooks
  (`r2-verifier/protocol-close-methods.txt`) and the reproductions show `beforeunload` then `pagehide`.
- Which tab Chrome shows after the close is Chrome's choice; abx cannot bring the opener forward without a forbidden
  method. Residual recorded in TELLS.md B11.
- A close slower than the 2 s wait would be reported as "Leave site?" (assumption, not reproduced) — #146.

## Deferred

Follow-up issue **#146** (Follow-up to #106):
- verifier r2 / C106-rf1-1: after the user picks "Leave" (or a slow close) the agent's state still names the closed
  tab, so the next command opens a fresh agent window instead of the opener;
- R106-1 (nit): `cmd_back` reads history before the pacer wait;
- R106-2 (nit): leftover visibility scaffolding in `test_back_close.py`.

R106-3 (stale DECISIONS.md heading) was fixed before merge. Also filed: #145 (`back` in the agent window lands on
`about:blank`; pre-existing, not changed by this PR).

## Decisions made without you

- `back` closes the tab instead of adding a new `abx close` command (DECISIONS.md "#106").
- The `visibilityState` check on the opener was dropped (unsound signal) and its committed test changed; ruled
  accepted by the r1 verifier (DECISIONS.md "#106 r1 verifier ruling").
- `Page.close` replaces `Target.closeTarget`; on "Leave site?" the choice is handed to the user rather than switching
  to the opener (DECISIONS.md "#106 rf1 coder", ruled by the r2 verifier).
- Merged with nits and the hand-off gap deferred to #146, focus checks not exercised (DECISIONS.md
  "#106 gatekeeper").

## Gates

`r2-gatekeeper/gates.txt`: r1-coder pass-with-fixes, r1-verifier fail (V106-1, fixed in rf1), rf1-coder pass,
r2-verifier pass, r1-review pass (3 nits). Spot-checked: `r2-verifier/it-branch.txt` (78 PASS, 0 FAIL, four #106
PASS lines incl. exit 3 on "Leave site?"), `r2-verifier/unit.txt` (354 passed), `r2-verifier/screen-state-it.txt`
(loginwindow), `r1-review/head-vs-verified-sha.txt` (only DECISIONS.md changed after 79b3835).

---

### r1-coder — coder round 1

gate: `{"gate": "pass-with-fixes", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (no focus steal, incl. the closing back; frontmost restore)"], "blocking": 0, "should_fix": 1, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run of the tests commit 007b520 (3 new behaviours fail for the right reason: 'no previous page in this tab') | pass | `r1-coder/red.txt` |
| unit suite (353 passed) | pass | `r1-coder/unit.txt` |
| integration t_abx.py on the branch: 76 PASS, 0 FAIL, both #106 checks PASS, probe-wide tells (B1, B5, C1, ...) PASS | pass | `r1-coder/integration.txt` |
| issue proof: back in the adopted page2 tab closes it (gone from /json/list), url= is the opener, a click there lands visible+focused | pass | `r1-coder/integration.txt` |
| focus checks (no focus steal, incl. the closing back; frontmost restore) | not-exercised | screen locked: screen-state.txt = com.apple.loginwindow |
| tests-untouched diff vs 007b520: one committed unit test changed (needs verifier ruling, DECISIONS.md #106); t_abx.py additions only | pass | `r1-coder/tests-diff.txt` |

Findings:
- **C106-1** (should-fix) The committed test required an error when the opener reports visibilityState=hidden after the close. On the real path that check failed the correct case twice on a locked screen; a spike shows visibilityState follows focus emulation and window occlusion, not which tab Chrome shows. The check was removed and the test changed to require that a hidden-reporting opener still continues there. Changed test lines need the r1 verifier's ruling in DECISIONS.md. — spike-visibility-NOTE.md; spike-visibility.txt; integration-try1-visibility-timeout.txt; integration-try2-visibility-5s.txt; tests-diff.txt

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks incl. the closing back"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch 99732cc (353 passed) | pass | `r1-verifier/unit.txt` |
| integration t_abx.py on branch: 76 PASS, 0 FAIL, 3 not exercised (lock), both #106 checks PASS, probe-wide tell checks PASS | pass | `r1-verifier/it-branch.txt` |
| focus/frontmost checks incl. the closing back | not-exercised | screen locked: screen-state-it-branch.txt = com.apple.loginwindow |
| tests-untouched diff vs 007b520: t_abx.py additions only; one unit test changed, ruled accepted in DECISIONS.md (#106 r1 verifier ruling) | pass | `r1-verifier/tests-diff.txt` |
| issue proof: target=_blank from the local probe page, then back closes the adopted tab (gone from /json/list), url= is the opener, next snapshot is the opener; chain grand->child->opener; agent window refuses and closes nothing | pass | `r1-verifier/repro-branch.txt` |
| main-vs-branch regression run of the same reproduction (main 62fcc99 fails every back with 'no previous page', branch does better; no case where main does better) | pass | `r1-verifier/repro-main.txt` |

Findings:
- **V106-1** (blocking) Target.closeTarget closes the adopted tab WITHOUT dispatching beforeunload: the closing page gets pagehide but never beforeunload. A person's tab close (Cmd+W) runs beforeunload first and, on a page with a leave guard and user activation, shows 'Leave site?' and keeps the tab open. So (1) a page can observe a close sequence only a programmatic close produces (pagehide/unload with no preceding beforeunload: a new automation tell, severity (d)), and (2) abx silently discards a page that asked to confirm leaving (e.g. a half-filled form) and prints 'closed tab:'. The DECISIONS/TELLS claim that the closed page sees the same events as a person's close is contradicted; the coder marked beforeunload [UNTESTED]. Chrome running beforeunload on a UI close is documented Chrome behaviour, not reproduced here (no allowed way to send a browser Cmd+W on the locked screen). — repro-branch.txt (S3: 'opener localStorage after close: ls: beforeunload=null pagehide=1796458156866', bu tab still open=False); repro-branch/results.json S3_detail + log_rows (events 'bu-armed-click','bu-pagehide', no 'bu-beforeunload'); pages/v106-bu.html (handler sets localStorage + beacon, preventDefault + returnValue)

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus/frontmost checks", "tests-untouched diff: changed lines in test_back_close.py / test_allowlist.py (Target.closeTarget -> Page.close) await the rf1 verifier's ruling in DECISIONS.md; t_abx.py additions only"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V106-1 reproduced on a62926b before the fix: leave-guard tab closed with pagehide only (no beforeunload), armed guard discarded, back exit 0 'closed tab:' | pass | `rf1-coder/repro-before.txt` |
| V106-1 after the fix (same repro): unarmed guard -> beforeunload then pagehide, tab closed, exit 0; armed guard -> beforeunload, tab stays open, exit 3 'Leave site?' in 2.3 s, no 'closed tab:' | pass | `rf1-coder/repro-after.txt` |
| unit suite (354 passed) | pass | `rf1-coder/unit.txt` |
| integration t_abx.py with the fix: 78 PASS, 0 FAIL, 3 not exercised (screen locked); new checks 77/78 PASS | pass | `rf1-coder/integration.txt` |
| new integration checks 77/78 go red on the pre-fix cli.py (a62926b): 'leave guard ran: pagehide', exit 0 'closed tab:' with the armed guard | pass | `rf1-coder/integration-prefix.txt` |
| focus/frontmost checks | not-exercised | screen locked: screen-state-it.txt = com.apple.loginwindow |
| tests-untouched diff: changed lines in test_back_close.py / test_allowlist.py (Target.closeTarget -> Page.close) await the rf1 verifier's ruling in DECISIONS.md; t_abx.py additions only | not-exercised | ruling belongs to the rf1 verifier, not the coder; diff in tests-diff.txt (vs a62926b) and tests-diff-vs-tests-commit.txt (vs 007b520) |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus/frontmost checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on branch 79b3835: 354 passed | pass | `r2-verifier/unit.txt` |
| integration t_abx.py on branch 79b3835: 78 PASS, 0 FAIL, 3 not exercised (lock only); all four #106 checks PASS incl. 'beforeunload first' and 'Leave site? handed to the user (exit 3)'; probe-wide tell checks PASS | pass | `r2-verifier/it-branch.txt` |
| focus/frontmost checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state-it.txt = com.apple.loginwindow |
| tests-untouched diff: fix wave a62926b..79b3835 changed test lines ruled accepted in DECISIONS.md ('#106 r2 verifier ruling'); t_abx.py additions only | pass | `r2-verifier/tests-diff-fixwave.txt` |
| V106-1 closed: unarmed leave guard -> beforeunload then pagehide, tab closed, back exit 0; armed guard -> beforeunload, tab kept open by 'Leave site?', back exit 3, no 'closed tab:' | pass | `r2-verifier/repro-leaveguard-branch.txt` |
| V106-1 closed on the r1 verifier's own reproduction (S3, armed + typed): back exit 3 'Leave site?', bu tab still open, probe log shows bu-beforeunload (r1 showed pagehide only, exit 0 'closed tab:') | pass | `r2-verifier/repro-proof-branch.txt` |
| V106-2 closed: close is confirmed by Target.getTargets before 'closed tab:'; a close refused by the page is not reported done (LG2/S3 exit 3, tab present in /json/list) | pass | `r2-verifier/repro-leaveguard-branch/transcript.txt` |
| Page.close documented by Chrome 158's own protocol as running beforeunload hooks; Target.closeTarget is not | pass | `r2-verifier/protocol-close-methods.txt` |
| issue proof on local pages: target=_blank from the probe page, back closes the adopted tab (gone from /json/list), url= is the opener and the next snapshot is the opener; grand->child->opener chain; agent window refuses and closes nothing | pass | `r2-verifier/repro-proof-branch.txt` |
| main-vs-branch regression, same two reproductions and pages: main 62fcc99 fails every no-history back with 'no previous page' and leaves tabs open (S1, S2, LG1, LG2); branch closes or hands off truthfully; no case where main does what the issue asks better | pass | `r2-verifier/repro-proof-main.txt` |
| main-vs-branch regression, leave-guard reproduction on main | pass | `r2-verifier/repro-leaveguard-main.txt` |

### r1-review — correctness-reviewer round 1

gate: `{"gate": "pass", "stage": "07-review", "round": 1, "role": "correctness-reviewer", "failed_checks": [], "not_exercised": ["focus/frontmost checks"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite on PR head 416ce60: 354 passed | pass | `r1-review/unit.txt` |
| tests-untouched diff 007b520..HEAD: every removed/changed test line (closeTarget->Page.close in FakeCDP and four assertions, allowlist ALLOW/NEVER lines, visibility test replaced) is covered by the r1 and r2 verifier rulings in DECISIONS.md | pass | `r1-review/tests-removed-lines.txt` |
| PR head differs from the verifier-tested SHA 79b3835 only in evidence/ and a DECISIONS.md ruling (no code change since verification) | pass | `r1-review/head-vs-verified-sha.txt` |
| integration t_abx.py on 79b3835 (verifier run, spot-checked raw file): 78 PASS 0 FAIL; checks 75-78 (#106) PASS with closed tab gone from /json/list, url= the opener, beforeunload before pagehide, exit 3 on Leave site? | pass | `r1-review/../r2-verifier/it-branch.txt` |
| issue proof (target=_blank click, back, opener current, probe-wide tell checks) spot-checked in the verifier's raw run | pass | `r1-review/../r2-verifier/repro-proof-branch.txt` |
| focus/frontmost checks | not-exercised | screen locked during the verifier's integration run: ../r2-verifier/screen-state-it.txt = com.apple.loginwindow; reviewer ran no integration |
