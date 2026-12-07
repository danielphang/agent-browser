# #176 report: `open` refuses a URL with no scheme or host

## What changed
- The `open` argument has `type=url_arg` (`abx/abx/cli.py`). It keeps a URL only when `urlsplit(url).scheme` and
  `pace.domain_of(url)` are both non-empty. Otherwise argparse prints `abx open: error: argument url: expected a full
  URL like https://example.com/, got '<url>'` on stderr and exits 2 before Chrome is touched.
- On main, `example.com`, `www.example.com`, `localhost:8000` and `127.0.0.1:8000/x` had the domain `''`. `act`
  then paced, recorded and capped the open on the site the tab was on and slept out that site's hold. Chrome then
  answered `CDPError: Page.navigate: Cannot navigate to invalid URL`, exit 1, with an error screenshot.
- Not changed, though the issue proposed it: `act` keeps `domain or pace.domain_of(<current page>)`. The parser now
  admits exactly the URLs whose domain `cmd_open` paces, so `open` never passes `''`.
- Also refused: hostless URLs with a scheme (`about:blank`, `file:///…`, `data:…`). None is documented for `open`,
  and main paced each one on the current site (the same bug). DECISIONS.md says how to undo this.
- One test line changed: `abx/tests/test_site_notes.py` `act_on` parses `href or "https://example.com/"`, because
  `test_no_line_when_the_url_is_unreadable` passes `href=""` for the fake's unreadable location. The r1 verifier rules on it.
- Docs: `skills/browser/SKILL.md` (`abx open <url>` needs its scheme and host), `DESIGN-abx.md` (act list),
  `DECISIONS.md` (#176 entry).

## Proof
| claim | evidence |
|---|---|
| Main, fake Chrome, tab on held.test (140 s hold): each bare host is paced on held.test, sleeps 140 s, records the slot there, then CDPError | `r1-coder/repro-main.txt` |
| Branch, same script: each bare host exits 2 at parse time and never reaches Chrome; `https://b.test/` is paced on b.test with no sleep | `r1-coder/repro-branch.txt` |
| Branch, real CLI: `abx open example.com` and 7 other bad URLs print the usage error naming `https://example.com/`, exit 2, empty stdout; no Chrome launched, no profile or ABX_HOME dir created | `r1-coder/cli-branch.txt` |
| Unit tests for the Done-when: red at the tests commit 0857d83 (4 bare hosts reach `chrome.ensure`), green on the fix | `r1-coder/red.txt`, `r1-coder/pytest.txt` |
| Full unit suite at e269044: 632 passed | `r1-coder/pytest.txt` |
| t_abx.py at e269044: 133 PASS, 0 FAIL, 5 lock-forced not exercised (run 2; run 1's only FAIL was open flake #149) | `r1-coder/integration-2.txt`, `r1-coder/integration.txt` |

## Unproven or not exercised
- Focus checks: the screen was locked (`r1-coder/screen-state.txt`: `com.apple.loginwindow`). This diff does not
  touch launch or focus code.
- Main's real CLI was not run with a bare host. It paces, then launches or drives a Chrome. The fake-Chrome
  reproduction and the real-Chrome answer in `evidence/03-verify-r1/adv-error-paths.txt:113-116` stand in for it.
- The test-change ruling and the main-vs-branch regression run belong to the verifier.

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
