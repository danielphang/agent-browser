# #177 report: abx launches Chrome only when nothing listens on the port

## What changed
- `chrome.ensure` (`abx/abx/chrome.py`) launches Chrome only on a refused connection to `127.0.0.1:<port>`.
  Main launched on any failed `/json/version` probe.
- `ws_url` sorts each probe. An answer that is not Chrome's (HTTP error, HTML, JSON without a
  `webSocketDebuggerUrl` string, a non-HTTP banner) fails at once:
  `error: port N is in use by another program (pid P: <command>); free it or use another port`. Any other
  connection error is no answer yet: abx keeps polling for up to 15 s and never launches.
- Before a launch, `launch` reads `<profile>/SingletonLock`. If `ps` shows that pid running this
  `--user-data-dir`, it fails at once (`error: Chrome pid P already runs profile X but does not answer on port
  N; quit it and retry`) instead of forwarding the launch to that Chrome. A stale lock (dead pid, or a pid now
  owned by another program) does not block.
- These errors and the 15 s timeout print as plain `error: <reason>`, exit 1 (`chrome.Unavailable`, caught in
  `Run.main`), no longer `error: RuntimeError: ...`.
- Docs: `skills/browser/SKILL.md` (stop and hand the line to the user), `README.md`, `DESIGN-abx.md` (Chrome
  lifecycle), `DECISIONS.md`. No CDP method, flag or allowlist change.
- Tests first: `da92cb3` adds `abx/tests/test_launch.py`, and `921563a` adds the full-listen-queue case. Both
  only add lines.
- Fix wave 1 (verifier r1 V1, V2): `ws_url` returns the URL only when it is a non-empty string. A holder
  answering `{"webSocketDebuggerUrl": null}` or `""` read as "nothing listens" and got a launch onto its port;
  JSON that is not an object raised `TypeError`. Both now get the port-in-use error. The test (`3ef1d53`, added
  lines only) landed red before the fix.
- Review fix wave 1 (review r1 R1, R2): two added tests (`a6db451`, added lines only) cover the two lines that
  could be broken with every test green. One is a Chrome still starting after the launch, which gets no second
  launch. The other is a listener that hangs up unanswered, which is waited for. `ws_url`'s `except OSError: raise`
  is now `except http.client.RemoteDisconnected: raise` (`c176bde`), the one case it exists for.

## Proof
| claim | evidence |
|---|---|
| The issue's reproduction (`python3 -m http.server 9367`): branch prints the port-in-use error with the python pid in 0.16 s, exit 1, no lock and no Chrome on the profile. Main takes 15.72 s, prints `RuntimeError` and leaves a Chrome (lock `studio-52855`) | `r1-coder/proof-branch.txt`, `r1-coder/proof-main.txt` (case 1) |
| After the server stops, branch launches and prints `ok` (2.90 s). Main fails again (15.66 s) | same, case 1 run 2 |
| Real Chrome on the profile without the port: branch gives the profile error in 0.13 s. Main takes 15.67 s | same, case 2 |
| Chrome paused 3 s (SIGSTOP): branch waits (3.13 s) and the page list is unchanged. Main takes 5.22 s and gains a `chrome://newtab/` page | same, case 3 |
| Unit tests with a recording `subprocess.run`: 404 / HTML holder, slow answer, full listen queue, live lock, two stale locks. Red at main for the issue's reasons | `r1-coder/red.txt`, `r1-coder/red-queue-full.txt`, `r1-coder/unit.txt` |
| Every probe outcome class, measured on local sockets (main's exceptions; branch's verdict for each) | `r1-coder/probe-kinds.txt`, `r1-coder/ws-url-kinds.txt` |
| A starting Chrome gives only refused connections before it answers (3 launches), so a non-Chrome answer after a launch may fail at once | `r1-coder/startup-probe.txt` |
| Full unit suite 642 passed. Integration 133 PASS, 0 FAIL | `r1-coder/unit.txt`, `r1-coder/integration.txt` |
| A holder answering `{"webSocketDebuggerUrl": null}`: the port-in-use error in 0.15 s, no lock, no Chrome (r1: 15.21 s and a Chrome left; main: 0.15 s `InvalidURI`). JSON `[]` / `"x"`: the port-in-use error, not `TypeError` | `rf1-coder/repro-branch.txt` case 2, `rf1-coder/repro-after.txt`, `r1-verifier/repro-main.txt` |
| Fix wave: unit 646 passed. Integration at bcd4ccb, 3 runs: each FAIL is open main flake #209 or #149 and passes in another run; main 133/0 the same session | `rf1-coder/unit.txt`, `rf1-coder/flakes.txt` |
| Review fix wave: launching on every refused probe now fails `test_a_chrome_still_starting_is_launched_once` (3 launches, not 1). Dropping the hang-up re-raise, before or after the rename, fails `test_a_program_that_hangs_up_..._waited_for_and_not_launched` (port-in-use error). Each fails 20 of 20 under its mutation and passes 30 of 30 at the code | `rvf1-coder/mutation-*.txt`, `rvf1-coder/repeat-red.txt`, `rvf1-coder/repeat-green.txt` |
| Review fix wave: unit 648 passed. Integration at c176bde, 2 runs: each FAIL is open main flake #209 or #149 and passes in the other run | `rvf1-coder/unit.txt`, `rvf1-coder/flakes.txt` |
| Last verifier (re-check after the review fix wave, HEAD e1ce9e3): the reviewer's two mutations, rerun on a clean copy of HEAD, each fail the new test 25 of 25 runs and pass 25 of 25 unmutated. Unit 648 passed. Integration rerun 133 PASS, 0 FAIL (run 1's single FAIL is open main flake #209) | `rvf1-verifier/repeat.txt`, `rvf1-verifier/mutation-*.txt`, `rvf1-verifier/unit.txt`, `rvf1-verifier/integration-rerun.txt` |
| Last reviewer (whole diff at 4d065e4, the final code): nothing blocking or should-fix. Re-ran the issue's real Done-when at HEAD: http.server holder, `error: port 9383 is in use by another program (pid 72573 ...)` in 0.14 s, exit 1, no lock, no Chrome | `r2-review/done-when.txt`, `r2-review/verdict.json` |
| Gatekeeper: every verdict gated (last verifier and last reviewer both `pass`). Branch already contains origin/main e794d31 (`git merge origin/main`: already up to date). Full unit suite after it: 648 passed. Tests diff from `da92cb3` adds 72 lines, removes or changes 0, no merge commits, so nothing to rule | `gates.txt`, `rebased-tests.txt`, `rvf1-verifier/tests-diff.txt` |

## Unproven or not exercised
- Focus checks (front restored after launch, no focus steal): not exercised. The screen was locked before every
  Chrome run (`r1-coder/screen-state.txt`). The diff changes the launch path, so this PR belongs on the
  end-of-run unlocked-run list.
- A Chrome still starting more than 15 s after an earlier launch would now get the profile error rather than a
  forwarded launch. This is inferred, not run (coder C4).

## Deferred
- #248 (Follow-up to #177) holds the three nits still open after the last review: V3 (`README.md` says the
  command fails "at once" for any holder, but a holder that hangs up waits 15 s), R3 (`except chrome.Unavailable`
  relies on `error_shot` being a no-op) and R4 (a test calls another test). None changes behaviour. The loop cap
  was not reached; nits do not get a fix wave, so they were filed rather than fixed here.

## Decisions made without you
- Every connection error except a refusal waits; the issue named only the timeout. macOS reports a full listen
  queue as a reset, a broken pipe or EINVAL (`r1-coder/ws-url-kinds*.txt`, `unit-einval-fail.txt`). The cost
  is 15 s for a program that hangs up unanswered, or for an invalid port (#238 owns the range check). See DECISIONS.md.
- The wording differs from the issue's proposal, for two reasons. On main, a Chrome that found 127.0.0.1 taken
  listened on `[::1]` (`r1-coder/repro-main.txt`), so "does not answer on port N" replaces "without the debugging
  port". "Use another port" replaces "set ABX_PORT", because named profiles refuse a differing ABX_PORT.
- Gatekeeper: merged with nits V3, R3 and R4 open, filed as #248, since the merge rule does not hold a merge for
  nits. The focus checks stay not-exercised (screen locked); this PR touches launch code, so it goes on the
  end-of-run unlocked `t_abx.py` list.

## Gates and checks
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-177-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal, restored after new-tab click); the launch path changed"], "blocking": 0, "should_fix": 0, "nit": 5, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: da92cb3 adds abx/tests/test_launch.py alone (6 tests). At main's code 4 are red for the issue's reasons: 404 -> `error: RuntimeError: Chrome did not open port` after 15 s with a launch; 200 HTML -> `error: JSONDecodeError`; slow answer -> `open` called; live SingletonLock -> RuntimeError after 15 s. The 2 stale-lock tests (launch still happens) are green, as guards | pass | `r1-coder/red.txt` |
| added test 921563a (a Chrome that stopped accepting: full listen queue) red at main's code (`open` called) and at the first fix (URLError: Broken pipe), committed before the code that passes it; added lines only | pass | `r1-coder/red-queue-full.txt` |
| full unit suite (cd abx && uv run pytest -q) at the content of 682cf68: 642 passed | pass | `r1-coder/unit.txt` |
| issue proof, unit (test_launch.py, recording subprocess.run, lsof/ps real): 404 and 200-HTML holders give `error: port N is in use by another program (pid <holder>...)`, exit 1, no `open`; a first answer after the 1 s timeout is waited for, no `open`; a SingletonLock naming a live process on the profile gives `error: Chrome pid P already runs profile X`, no `open`; stale locks (exited pid, pid of another program) still launch with the exact flags | pass | `r1-coder/unit.txt` |
| issue proof, real (proof.sh, throwaway profiles, local only): http.server on 9367 -> branch prints the port-in-use error naming the python pid in 0.16 s incl. uv startup (< 2 s), exit 1, no SingletonLock and no Chrome on the profile; once the server stops the next snapshot launches and prints ok (2.90 s) | pass | `r1-coder/proof-branch.txt` |
| main-vs-branch run of the same proof script. Case 1: main 15.72 s RuntimeError and leaves a Chrome on the profile (lock studio-52855), then fails again 15.66 s with the port free; branch 0.16 s error, nothing left, then ok. Case 2 (real Chrome on the profile without the port): main 15.67 s RuntimeError; branch 0.13 s profile error. Case 3 (abx Chrome SIGSTOPped 3 s): main 5.22 s and a new chrome://newtab/ page; branch 3.13 s, pages unchanged. Branch better on every case, worse on none | pass | `r1-coder/proof-main.txt` |
| tests-untouched diff: git diff da92cb3 -- abx/tests stealth-check/t_abx.py at 682cf68 is the 921563a addition only; 0 removed or changed lines, so nothing to rule | pass | `r1-coder/tests-diff.txt` |
| integration t_abx.py (lane A) at the content of 682cf68, screen locked: 133 PASS, 0 FAIL, 5 not exercised (focus checks), exit 0; `launch: abx open launches Chrome` and `launch: exact Chrome flags` PASS | pass | `r1-coder/integration.txt` |
| queue-full test repeated 30 times at the final code: 30 passed (it failed once in a full-suite run at the ConnectionError-only rule, unit-einval-fail.txt, which led to the final rule) | pass | `r1-coder/flake-queue-full.txt` |
| focus checks (front restored after launch, no focus steal, restored after new-tab click); the launch path changed | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every Chrome run; integration.txt NOT-EXERCISED lines |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "issue-177-verify", "round": 1, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal); the launch path changed"], "blocking": 1, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at d46cdcf (cd abx && uv run pytest -q): 642 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py (lane A) at d46cdcf, screen locked: 133 PASS, 0 FAIL, 5 not exercised, exit 0; `launch: abx open launches Chrome` and `launch: exact Chrome flags` PASS (launch flags unchanged, no new tell) | pass | `r1-verifier/integration.txt` |
| tests-untouched diff: da92cb3..HEAD touches abx/tests only in 921563a, 0 removed or changed lines (origin/main..HEAD: test_launch.py +196 -0); no merge commits; nothing to rule in DECISIONS.md | pass | `r1-verifier/tests-diff.txt` |
| issue Done-when, real run (repro.sh case 1, throwaway profile, local only): python3 -m http.server on 9381 -> branch prints `error: port 9381 is in use by another program (pid 72903: ... -m http.server 9381 ...)` in 0.15 s incl. uv startup, exit 1, no SingletonLock and 0 Chrome processes on the profile; with the server stopped the next snapshot launches and prints ok (2.79 s) | pass | `r1-verifier/repro-branch.txt` |
| issue Done-when, unit part (404 holder, slow answer, live SingletonLock, no `open` call) covered by test_launch.py inside the green suite; red at main for the issue's reasons in the coder's raw run (4 failed, 2 passed) | pass | `r1-verifier/unit.txt` |
| main-vs-branch regression run, same script (repro.sh), main = origin/main e794d31: case 1 main 15.87 s RuntimeError + Chrome left (lock studio-72558), then 15.60 s again with the port free, branch 0.15 s error + nothing left, then ok; case 3 (Chrome on profile without port) main 15.69 s, branch 0.14 s profile error; case 4 (Chrome SIGSTOPped 3 s) main 5.27 s and a second chrome://newtab/ page, branch 3.12 s and pages unchanged. Branch better on all three issue cases. Case 2 of the same script is V1's defect reproduction (finding evidence, not this check): there main is better | pass | `r1-verifier/repro-main.txt` |
| focus checks (front restored after launch, no focus steal); the launch path changed | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before the integration run and the repro runs; integration.txt NOT-EXERCISED lines |

Findings:
- **V1** (blocking) Severity (a), main does better on the same reproduction. ws_url uses None to mean 'nothing listens', but a listener that answers 200 JSON with a null (or empty) webSocketDebuggerUrl also returns a falsy value, so ensure treats a held port as a free one: it launches Chrome onto the profile while another program holds 127.0.0.1:N, waits 15 s, prints `nothing answered on port N` (something did answer), and leaves a Chrome on the profile, which is the exact symptom #177 removes. Main fails in 0.15 s (`InvalidURI`) and launches nothing. The trigger is contrived (real Chrome always sends a ws URL), but the rule is mechanical and the fix is one line. — repro-main.txt case 2 (0.15 s, `SingletonLock: none`, 0 Chrome processes) vs repro-branch.txt case 2 (15.21 s, `SingletonLock: studio-72994`, 11 Chrome processes on the profile); in-process: edge-branch.txt `case=json-null-url ... open_calls=1` vs edge-main.txt `open_calls=0`
- **V2** (should-fix) A 200 answer whose JSON is not an object (`[]`, `"x"`) raises TypeError, which ws_url does not catch, so the user sees `error: TypeError: list indices must be integers ...` instead of the port-in-use line that names the holder. Main does the same (not a regression), but it contradicts the branch's own contract in REPORT.md/DESIGN-abx.md that any answer that is not Chrome's /json/version fails with the port-in-use error. — edge-branch.txt and edge-main.txt: `case=json-array ... raised builtins.TypeError: list indices must be integers or slices, not str`, `case=json-string ... TypeError`

### rf1-coder — coder (fix wave 1) round 2

gate: `{"gate": "pass", "stage": "issue-177-code", "round": 2, "role": "coder (fix wave 1)", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal); the launch path changed in r1, unchanged in this wave"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| tests first: 3ef1d53 adds test_json_that_is_not_chromes_answer_is_a_port_held_by_another_program (4 cases) before the fix. Red at the r1 code for V1 and V2: null and empty webSocketDebuggerUrl -> `error: nothing answered on port N within 15 s` after a launch; [] and "x" -> `error: TypeError: ...` | pass | `rf1-coder/red.txt` |
| V1 and V2 reproduced with the verifier's edge_probe.py before the fix (json-null-url 15.20 s, open_calls=1; json-array and json-string raise TypeError) and after it at bcd4ccb (all three: port-in-use Unavailable in 0.04-0.05 s, open_calls=0; accept-close unchanged, 15.10 s, no launch) | pass | `rf1-coder/repro-after.txt` |
| full unit suite (cd abx && uv run pytest -q) at the content of bcd4ccb: 646 passed (642 + the 4 new cases) | pass | `rf1-coder/unit.txt` |
| tests-untouched diff: git log -p --first-parent --no-merges da92cb3..HEAD -- abx/tests stealth-check/t_abx.py: 0 removed or changed lines, no merge commits; 3ef1d53 only adds 7 lines, so nothing to rule | pass | `rf1-coder/tests-diff.txt` |
| issue proof and V1 end to end, the verifier's repro.sh unchanged at bcd4ccb (throwaway profiles, local only): case 1 http.server -> port-in-use error naming the python pid in 0.15 s, exit 1, no lock, 0 Chrome, then ok once the server stops; case 2 {"webSocketDebuggerUrl": null} holder -> port-in-use error in 0.15 s, no lock, 0 Chrome (r1: 15.21 s and a Chrome left); case 3 profile error in 0.14 s; case 4 paused Chrome waited for, 3.14 s, pages unchanged | pass | `rf1-coder/repro-branch.txt` |
| main-vs-branch, same repro.sh: main e794d31 (../r1-verifier/repro-main.txt; origin/main has not moved) vs branch bcd4ccb (repro-branch.txt). Case 2, V1's case: both 0.15 s and no launch; main prints `error: InvalidURI: None isn't a valid URI` and a wrong-profile warning, branch names the holder. Cases 1, 3 and 4: branch better, as in r1. Branch worse on none | pass | `rf1-coder/../r1-verifier/repro-main.txt` |
| integration t_abx.py (lane A) at bcd4ccb, 3 runs, screen locked: 132 PASS, 1 FAIL, 5 not exercised in each. Every check PASSes in at least one run. Each run's one FAIL is an open flake that main has: #209 in runs 1-2 (the key window catches the previous command's keyup ('u','e','latefield'); the command itself typed 'late' into latefield2, exit 0), #149 in run 3 (wait 5.6 s, popup not opened in time). Each passes in the other runs at this head. Main e794d31 in the same session: 133 PASS, 0 FAIL. `launch: abx open launches Chrome` and `launch: exact Chrome flags` PASS in all runs | pass | `rf1-coder/flakes.txt` |
| focus checks (front restored after launch, no focus steal); the launch path changed in r1, unchanged in this wave | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before every integration and repro run; integration*.txt NOT-EXERCISED lines |

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "issue-177-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal); the launch path changed in r1"], "blocking": 0, "should_fix": 0, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 0ec23c8 (cd abx && uv run pytest -q): 646 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| tests-untouched diff: git log -p --first-parent --no-merges da92cb3..HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines; no merge commits; origin/main...HEAD test_launch.py +203 -0. Nothing to rule in DECISIONS.md | pass | `r2-verifier/tests-diff.txt` |
| issue Done-when, real run (r1 repro.sh unchanged, case 1, throwaway profile, local only): python3 -m http.server holds 9381, branch prints `error: port 9381 is in use by another program (pid 11860: ... -m http.server 9381 ...)` in 0.16 s incl. uv startup, exit 1, SingletonLock none, 0 Chrome processes on the profile. With the server stopped the next snapshot launches and prints ok (2.86 s). The unit half of Done-when (404, timeout, live SingletonLock, no `open` call) is in test_launch.py inside the green suite | pass | `r2-verifier/repro-branch.txt` |
| V1 and V2 closed, in process (edge_probe2.py, recorded subprocess.run, no Chrome): null URL, empty URL, [] and "x" (the r1 findings) plus number URL, list URL, {} and a truncated body all give the port-in-use Unavailable naming the holder pid in 0.04-0.05 s with open_calls=0; a Chrome-shaped answer is still returned unchanged with open_calls=0. V1 end to end: repro-branch.txt case 2 (null-URL holder) prints the port-in-use error in 0.15 s, SingletonLock none, 0 Chrome (r1: 15.21 s and a Chrome left) | pass | `r2-verifier/edge-branch.txt` |
| main-vs-branch regression run, same script and same session (repro.sh; main = origin/main e794d31 via git archive): case 1 main 15.79 s RuntimeError and a Chrome left (lock studio-12487), then 15.69 s again with the port free, branch 0.16 s error and nothing left, then ok; case 2 main 0.14 s `InvalidURI: None isn't a valid URI` plus a wrong-profile warning, branch 0.15 s port-in-use naming the holder, neither launches; case 3 main 15.67 s, branch 0.13 s profile error; case 4 (Chrome SIGSTOPped 3 s) main 5.23 s and a second chrome://newtab/ page, branch 3.12 s, pages unchanged. In process (edge-main.txt vs edge-branch.txt) main returns None/''/5/['ws://x'] or raises TypeError/KeyError/IncompleteRead where the branch names the holder; neither launches. Branch better or equal on every case, worse on none. Main run 1's case-1 lines were swallowed by uv venv creation (repro-main-run1-venv-creation.txt, 16.34 s and a Chrome left), so run 2 is the record | pass | `r2-verifier/repro-main.txt` |
| integration t_abx.py (lane A) at HEAD 0ec23c8, screen locked: rerun 133 PASS, 0 FAIL, 5 not exercised, exit 0; `launch: abx open launches Chrome` and `launch: exact Chrome flags` PASS. Run 1 (integration.txt) was 132/1: the #34 wait-popup check, wait 5.6 s and no ?popup=1 tab, the exact signature open flake #149 records on unrelated and test-only trees; it passes in the rerun (wait 5.0 s). The branch's success path for an answering Chrome is the same as main's (ws_url returns the string, no launch, no restore loop, no extra subprocess), and the fix wave's isinstance check is inert for a string, so the diff cannot reach that check | pass | `r2-verifier/integration-rerun.txt` |
| focus checks (front restored after launch, no focus steal); the launch path changed in r1 | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before the repro runs and both integration runs; integration*.txt NOT-EXERCISED lines |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "issue-177-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 2, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD b8340bf (cd abx && uv run pytest -q): 646 passed, exit 0. Code is unchanged since bcd4ccb apart from 2 lines of DESIGN-abx.md | pass | `r1-review/unit.txt` |
| tests-untouched diff: git log -p --first-parent --no-merges da92cb3..HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines (921563a and 3ef1d53 only add), no merge commits; origin/main...HEAD test_launch.py +203 -0. Nothing to rule in DECISIONS.md | pass | `r1-review/tests-diff.txt` |

Findings:
- **R1** (should-fix) No test pins "one launch while the launched Chrome is still starting". Every launch test's fake Chrome answers synchronously inside the faked `open` (test_launch.py:196), so the probe after the launch never sees a refusal. Changing the guard to launch on every refused probe leaves all 11 tests green. r1-coder/startup-probe.txt measured that a real Chrome refuses for about 0.4 s after `open`, so on a cold start that edit would hit `launch` again: profile_pid would find the new Chrome's SingletonLock and print the false `Chrome pid P already runs profile` error, or run a second `open -na` and open a stray window. That is the symptom #177 removes. The real-Chrome consequence is inferred and was not run. — mutation-launch-once.txt (guard -> `if True:`, tests/test_launch.py 11 passed, exit 0)
- **R2** (should-fix) Verifier nit V4 says this clause reads as dead but is load-bearing. http.client.RemoteDisconnected is both ConnectionResetError and BadStatusLine, so without the clause the HTTPException branch would turn a hang-up into the port-in-use error. No test covers that case either: deleting the two lines leaves all 11 launch tests green. So the DECISIONS.md rule "a program that accepts and closes every connection waits 15 s" is held up only by a line that looks deletable. ws-url-kinds.txt shows the accept+close case raising ConnectionResetError in that run, and edge_probe.py's accept-close raising RemoteDisconnected, so which one appears depends on timing. — mutation-oserror-reraise.txt (clause deleted, tests/test_launch.py 11 passed, exit 0); ../r1-coder/ws-url-kinds.txt `accept + close ... ConnectionResetError`; ../r1-verifier/edge_probe.py:33

### rvf1-coder — coder (review fix wave 1) round 3

gate: `{"gate": "pass", "stage": "issue-177-code", "round": 3, "role": "coder (review fix wave 1)", "failed_checks": [], "not_exercised": ["focus checks (front restored after launch, no focus steal); the launch path changed in r1, unchanged in this wave"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| R1 and R2 tests first: a6db451 adds test_a_chrome_still_starting_is_launched_once and test_a_program_that_hangs_up_without_answering_is_waited_for_and_not_launched (added lines only) before any code change. Both pass at the unchanged code eae0bd8 (13 passed) | pass | `rvf1-coder/new-tests-at-head.txt` |
| R1 pinned: the reviewer's mutation (`if before is None:` -> `if True:`) now fails test_a_chrome_still_starting_is_launched_once with `assert 3 == 1` launches; the other 12 launch tests stay green, as in the review | pass | `rvf1-coder/mutation-launch-every-refusal.txt` |
| R2 pinned: the reviewer's mutation on the pre-fix code (delete `except OSError: raise`) now fails test_a_program_that_hangs_up_without_answering_is_waited_for_and_not_launched with `Unavailable: port N is in use by another program`; the other 12 launch tests stay green | pass | `rvf1-coder/mutation-drop-oserror-reraise.txt` |
| R2 pinned after the fix: deleting `except http.client.RemoteDisconnected: raise` at c176bde fails test_a_program_that_hangs_up_without_answering_is_waited_for_and_not_launched (1 failed, 12 passed) | pass | `rvf1-coder/mutation-drop-hangup-reraise.txt` |
| the new tests are not flaky at the code: each passes 30 of 30 runs (a6db451 tests, eae0bd8 code) | pass | `rvf1-coder/repeat-green.txt` |
| the new tests fail every time under their mutations (20 of 20 each), so the kill is not timing luck | pass | `rvf1-coder/repeat-red.txt` |
| the rename changes no reachable behaviour: of loaded exception classes, only RemoteDisconnected, io.UnsupportedOperation and ssl.SSLCertVerificationError are both an OSError and in ws_url's caught tuple; the last two cannot come from the plain-HTTP probe after connect (a connect-time TLS error is wrapped in URLError). The class list is measured; the reachability is inferred | pass | `rvf1-coder/oserror-overlap.txt` |
| full unit suite (cd abx && uv run pytest -q) at the content of c176bde: 648 passed (646 + the 2 new tests), exit 0 | pass | `rvf1-coder/unit.txt` |
| tests-untouched diff: git log -p --first-parent --no-merges da92cb3..HEAD -- abx/tests stealth-check/t_abx.py: 0 removed or changed lines, 0 merge commits; a6db451 only adds 37 lines, so nothing to rule | pass | `rvf1-coder/tests-diff.txt` |
| integration t_abx.py (lane A) at c176bde, 2 runs, screen locked: 132 PASS, 1 FAIL, 5 not exercised in each. Each FAIL is an open flake that main has and PASSes in the other run: #209 in run 1 (the key window caught the previous command's keyup ('u','e','latefield'); the command typed 'late' into latefield2, exit 0), #149 in run 2 (wait popup not adopted in time). Same pattern as rf1-coder at bcd4ccb. `launch: abx open launches Chrome` and `launch: exact Chrome flags` PASS in both runs | pass | `rvf1-coder/flakes.txt` |
| focus checks (front restored after launch, no focus steal); the launch path changed in r1, unchanged in this wave | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked) before the integration run; integration.txt NOT-EXERCISED lines |

### rvf1-verifier — verifier (re-check after review fix wave 1) round 4

gate: `{"gate": "pass", "stage": "issue-177-verify", "round": 4, "role": "verifier (re-check after review fix wave 1)", "failed_checks": [], "not_exercised": ["focus checks (frontmost app restored after launch, no focus steal); launch code is on this branch"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD e1ce9e3 (cd abx && uv run pytest -q): 648 passed, exit 0 | pass | `rvf1-verifier/unit.txt` |
| tests-untouched diff: git log -p --first-parent --no-merges da92cb3..HEAD -- abx/tests stealth-check/t_abx.py has 0 removed or changed lines and 72 added, no merge commits; this wave's a6db451 is +37 -0 and nothing touches tests after it. Nothing to rule | pass | `rvf1-verifier/tests-diff.txt` |
| R1 fixed: control copy of HEAD abx passes test_launch.py 13/13; the reviewer's mutation (`if before is None:` -> `if True:`) fails test_a_chrome_still_starting_is_launched_once with `assert 3 == 1` launches | pass | `rvf1-verifier/mutation-r1-launch-every-refusal.txt` |
| R2 fixed: deleting the renamed `except http.client.RemoteDisconnected: raise` at HEAD fails test_a_program_that_hangs_up_without_answering_is_waited_for_and_not_launched with the port-in-use Unavailable; the reviewer's original mutation on the pre-fix code (a6db451, delete `except OSError: raise`) fails the same test the same way | pass | `rvf1-verifier/mutation-r2-drop-remotedisconnected-reraise.txt` |
| the kills are not timing luck: the 2 new tests pass 25/25 runs unmutated and fail 25/25 under each of the R1 and R2 mutations | pass | `rvf1-verifier/repeat.txt` |
| the R2 test's listener really produces the case R2 names: 50/50 urlopen calls against a read-and-close listener raise http.client.RemoteDisconnected (OSError and HTTPException); the only other loaded classes that are both an OSError and in ws_url's caught tuple are io.UnsupportedOperation and ssl.SSLCertVerificationError (class list measured; that a plain-HTTP probe cannot raise them is inferred) | pass | `rvf1-verifier/hangup-kind.txt` |
| integration t_abx.py (lane A) at HEAD e1ce9e3, screen locked: run 1 132 PASS, 1 FAIL (open main flake #209, the #164 V1 'focusable icon' key window caught the previous command's keyup 'e'), 5 not exercised; rerun 133 PASS, 0 FAIL, 5 not exercised, exit 0. `launch: abx open launches Chrome` and `launch: exact Chrome flags` PASS in both runs | pass | `rvf1-verifier/integration-rerun.txt` |
| focus checks (frontmost app restored after launch, no focus steal); launch code is on this branch | not-exercised | screen-state.txt: frontmost com.apple.loginwindow (screen locked); integration.txt and integration-rerun.txt NOT-EXERCISED lines |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass", "stage": "issue-177-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 0, "nit": 3, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at HEAD 4d065e4 (cd abx && uv run pytest -q): 648 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched diff: git log -p --first-parent --no-merges da92cb3..HEAD -- abx/tests stealth-check/t_abx.py has 72 added and 0 removed or changed lines; no merge commits; origin/main...HEAD only adds abx/tests/test_launch.py (+240); test_allowlist.py untouched. Nothing to rule in DECISIONS.md | pass | `r2-review/tests-diff.txt` |
| issue Done-when, real half, re-run at HEAD 4d065e4 (code after c176bde, which earlier real runs predate): python3 -m http.server holds 127.0.0.1:9383; abx snapshot on a throwaway profile prints `error: port 9383 is in use by another program (pid 72573: ... -m http.server 9383 ...)` in 0.14 s incl. uv startup, exit 1, no SingletonLock, pgrep finds no Chrome on the profile. No Chrome was launched. The unit half (404 holder, a timeout, a live SingletonLock, no `open` call) is in test_launch.py inside the green suite | pass | `r2-review/done-when.txt` |
