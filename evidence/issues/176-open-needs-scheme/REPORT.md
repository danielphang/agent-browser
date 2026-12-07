# #176 report: `open` refuses a URL with no scheme

## What changed
- The `open` argument has `type=url_arg` (`abx/abx/cli.py`). It keeps a URL when `urlsplit(url).scheme` is
  non-empty and either `pace.domain_of(url)` is non-empty or the scheme is `about`, `data` or `file`. Otherwise
  argparse prints `abx open: error: argument url: expected a full URL like https://example.com/, got '<url>'` on
  stderr and exits 2 before Chrome is touched.
- `act` uses the domain `open` passes as given (`domain if domain is not None else pace.domain_of(<current page>)`,
  the issue's second change). An `about:`, `data:` or `file:` URL reaches no site, so it is paced on the empty
  domain `''`, never on the site the tab is on. Main already paces every act on a page with no host on `''`.
- On main, `example.com`, `www.example.com`, `localhost:8000` and `127.0.0.1:8000/x` had the domain `''`, so `act`
  paced, recorded and capped the open on the site the tab was on and slept out that site's hold. Chrome then
  answered `CDPError: Page.navigate: Cannot navigate to invalid URL`, exit 1, with an error screenshot. Main also
  paced `about:blank`, `file:///…` and `data:…` opens on the current site. They load, but only after its hold.
- rf1 (verifier V1): r1 refused every hostless URL, so `about:blank` and local `file:///` pages, which main loads,
  became usage errors. rf1 accepts them again. Other hostless schemes (`view-source:`, `javascript:`) stay refused,
  because they act on a site while being paced on `''` (DECISIONS.md).
- One test line changed: `abx/tests/test_site_notes.py` `act_on` parses `href or "https://example.com/"`, because
  `test_no_line_when_the_url_is_unreadable` passes `href=""`. The r1 verifier ruled it accepted (DECISIONS.md).
  rf1 only adds test lines.
- Docs: `skills/browser/SKILL.md` (`abx open <url>` needs its scheme), `DESIGN-abx.md` (act list), `DECISIONS.md`.

## Proof
| claim | evidence |
|---|---|
| Main, fake Chrome, tab on held.test (140 s hold): each bare host is paced on held.test, sleeps 140 s, records the slot there, then CDPError | `r1-coder/repro-main.txt` |
| Branch, real CLI: `abx open example.com` and other schemeless URLs print the usage error naming `https://example.com/`, exit 2, no Chrome launched | `r1-coder/cli-branch.txt` |
| Real throwaway Chrome, main vs branch, tab on held `::1`: main waits 29.8 s, spends a `::1` slot, then CDPError for `b.test/index.html`; the branch exits 2 in 0.1 s | `r1-verifier/real-repro.txt` |
| Real throwaway Chrome, main vs branch, tab on `::1` held 20 s: main opens `about:blank`, a `file:///` probe page and a `data:` page each after a 19.8-19.9 s wait on `::1`; the branch opens each in 1.5 s, no wait, `::1` hold untouched | `rf1-coder/hostless-main-vs-branch.txt` |
| Unit tests for the Done-when and V1: red before each fix, green after; full suite 635 passed | `r1-coder/red.txt`, `rf1-coder/red.txt`, `rf1-coder/pytest.txt` |
| t_abx.py at f47fca9: 133 PASS, 0 FAIL, 5 lock-forced not exercised (run 3; runs 1-2 failed only on open flake #209, measured) | `rf1-coder/integration-3.txt`, `rf1-coder/flake-209-timing.txt` |

## Unproven or not exercised
- Focus checks: the screen was locked in every run (`rf1-coder/screen-state.txt`: `com.apple.loginwindow`). This
  diff does not touch launch or focus code.
- The full-suite main-vs-branch regression run at f47fca9 is the r2 verifier's job.

## Verdicts
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-176-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["tests-untouched diff: git diff 0857d83 -- abx/tests stealth-check/t_abx.py", "focus checks (launch front restore, no focus steal, restored after new-tab click)", "main-vs-branch regression run"], "blocking": 0, "should_fix": 0, "nit": 5, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: commit 0857d83 adds abx/tests/test_open_url.py (76 lines, 0 removed); at main code the 4 bare-host cases (example.com, www.example.com, localhost:8000, 127.0.0.1:8000/x) are red because cli.main reaches chrome.ensure; the 4 full-URL parse cases and the other-site hold guard pass on main as intended | pass | `r1-coder/red.txt` |
| full unit suite at e269044 (cd abx && uv run pytest -q): 632 passed | pass | `r1-coder/pytest.txt` |
| issue proof, unit: cli.main(['open', u]) for the 4 bare hosts exits 2, stderr names https://, stdout empty, chrome.ensure never called; open https://b.test/ with the tab on a.test held for 30 min sleeps 0 times, records the slot on b.test only and leaves a.test's hold unchanged | pass | `r1-coder/pytest.txt` |
| issue proof, real CLI: abx open example.com (and www.example.com, localhost:8000, 127.0.0.1:8000/x, //example.com, https:example.com, http://[::1, about:blank) prints 'abx open: error: argument url: ...' with 'https://example.com/' in the message, exit 2, stdout empty; no Chrome on the port, no profile or ABX_HOME dir created | pass | `r1-coder/cli-branch.txt` |
| reproduction through Run.cmd_open with a fake Chrome, tab on held.test (140 s hold): main paces each bare host on held.test, sleeps [140] s, records the slot there, then CDPError (repro-main.txt); branch exits 2 at parse time for each, and https://b.test/ is paced on b.test with no sleep on both | pass | `r1-coder/repro-branch.txt` |
| tests-untouched diff: git diff 0857d83 -- abx/tests stealth-check/t_abx.py | not-exercised | tests-diff.txt shows 1 changed line (abx/tests/test_site_notes.py:38, act_on parses href or 'https://example.com/'); a changed test line is ruled by the r1 verifier, never the coder (finding C1), so this check waits on that ruling |
| integration t_abx.py at e269044, run 2 of 2 (lane A, screen locked; run 1 in finding C5): 133 PASS, 0 FAIL, 5 not exercised (focus checks, screen locked), exit 0 | pass | `r1-coder/integration-2.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before both integration runs; integration-2.txt NOT-EXERCISED lines |
| main-vs-branch regression run | not-exercised | The verifier's check. The coder ran main code only on the issue's scenario (repro-main.txt, fake Chrome) and never ran main's abx open with a bare host against a real Chrome: it paces and then launches or drives Chrome. |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-176-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)"], "blocking": 1, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 3673733 (cd abx && uv run pytest -q): 632 passed | pass | `r1-verifier/pytest.txt` |
| integration t_abx.py at 3673733 (lane A, port 9335 free before the run): 133 PASS, 0 FAIL, 5 NOT-EXERCISED (all lock-forced focus checks), exit 0 | pass | `r1-verifier/integration.txt` |
| tests-untouched diff 0857d83..HEAD -- abx/tests stealth-check/t_abx.py: one changed line (test_site_notes.py:38), no merge commits; ruled accepted in DECISIONS.md (#176 entry, 'Ruling, r1 verifier') with the old line's failure saved | pass | `r1-verifier/tests-diff.txt` |
| issue proof (Done-when), real CLI + real throwaway Chrome on local pages: branch `abx open b.test/index.html` with the tab on held ::1 exits 2 in 0.1 s, stderr 'abx open: error: argument url: expected a full URL like https://example.com/, got ...', stdout empty, no slot recorded; `abx open example.com` / `www.example.com` / `localhost:8000` the same; `abx open http://a.localhost:8763/...` with ::1 held for 30 s waits 0 s (1.5 s total), slot on a.localhost, ::1 hold untouched. Unit half: test_open_url.py green inside pytest.txt | pass | `r1-verifier/real-repro.txt` |
| main-vs-branch regression run on the issue's reproduction (same script, same throwaway Chrome, main 7f3c0e4 vs branch 3673733): main waits 29.8 s ('paced: waiting 29.8s' = the 30 s hold on ::1), records the slot on ::1 (hist ::1: 2), then 'error: CDPError: Page.navigate: Cannot navigate to invalid URL' + error screenshot, exit 1; branch exit 2 in 0.1 s, hist ::1: 1. Full-URL open on another site identical on both (1.5 s, no wait) | pass | `r1-verifier/real-repro.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) at start and before the integration run; integration.txt lines 7, 145, 150-152 NOT-EXERCISED. The diff touches only the open argument's parser, not launch or focus code. |

Findings:
- **V1** (blocking) The branch refuses every hostless URL with a scheme, and main loads them. Same throwaway Chrome, same commands: main `abx open file:///.../stealth-check/www/index.html?tag=v176file` prints ok, url=file:///... title=probe, exit 0, and `abx open about:blank` prints ok, url=about:blank, exit 0; the branch exits 2 with 'expected a full URL like https://example.com/' for both. The issue asked only to reject a URL with no scheme; refusing file://, about: and data: goes past it and removes something that works today (an agent told to open a local HTML file the user gave now gets a usage error). The coder recorded this as a nit (C3) and in DECISIONS.md, but the Severity definition has no exemption for a recorded choice. — hostless-main-vs-branch.txt

### rf1-coder — coder (fix wave rf1 after verify r1) round 2

gate: `{"gate": "pass", "stage": "issue-176-code-fix1", "round": 2, "role": "coder (fix wave rf1 after verify r1)", "failed_checks": [], "not_exercised": ["focus checks (launch front restore, no focus steal, restored after new-tab click)", "main-vs-branch regression run on the full integration suite"], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| V1 reproduced before the fix: at e6a4c2e, abx open about:blank / file:///.../stealth-check/www/index.html / data:text/html,... each exit 2 at parse time with 'expected a full URL like https://example.com/' | pass | `rf1-coder/repro-v1-before.txt` |
| test first: the new test (commit 24fb096, added lines only) is red at e6a4c2e (url_arg refuses the 3 hostless URLs, SystemExit 2) and red again with only the url_arg half of the fix (each open from the held a.test sleeps its 1800 s: 'paced: waiting 1800.0s'), so it pins both halves | pass | `rf1-coder/red.txt` |
| full unit suite at f47fca9 (cd abx && uv run pytest -q): 635 passed (632 + the 3 new cases) | pass | `rf1-coder/pytest.txt` |
| V1 fixed, real CLI + throwaway Chrome (ABX_PORT=9344, pacing on, local pages only), main 7f3c0e4 vs branch f47fca9: tab on http://[::1]:W/ with ::1 held 20 s; main opens about:blank, the file:/// probe page and a data: page each after 'paced: waiting 19.8-19.9s', a ::1 slot spent each time; the branch opens each in 1.5 s with no wait, the slot goes on '', and the ::1 hold is untouched (the next ::1 open waits it out). Branch still refuses example.com, localhost:8000, view-source:http://[::1]:W/..., javascript:void(0) with exit 2 in 0.1 s | pass | `rf1-coder/hostless-main-vs-branch.txt` |
| integration t_abx.py at f47fca9, run 3 of 3 (lane A, port 9335 free, screen locked): 133 PASS, 0 FAIL, 5 not exercised (lock-forced focus checks), exit 0. Runs 1 and 2 (integration.txt, integration-2.txt): 132 PASS, the only FAIL check 113 '#164 V1', the open harness flake #209; flake-209-timing.txt measures run 2: the counted stray key is check 112's last keyup at t0-256 ms, inside keys_in's 300 ms lead pad, and all 8 key events of check 113's own command land in latefield2 | pass | `rf1-coder/integration-3.txt` |
| tests-untouched diff 0857d83..HEAD -- abx/tests stealth-check/t_abx.py: no merge commits; the only removed or changed line is test_site_notes.py:38, already ruled accepted by the r1 verifier in DECISIONS.md; this fix wave adds 23 lines to test_open_url.py and removes or changes none | pass | `rf1-coder/tests-diff.txt` |
| focus checks (launch front restore, no focus steal, restored after new-tab click) | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before all three integration runs; integration-3.txt NOT-EXERCISED lines 4, 142, 147-149. The diff does not touch launch or focus code. |
| main-vs-branch regression run on the full integration suite | not-exercised | The verifier's check (roles.md). The coder's main-vs-branch run covers V1's reproduction only (hostless-main-vs-branch.txt). |
