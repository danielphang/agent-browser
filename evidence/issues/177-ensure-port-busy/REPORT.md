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

## Unproven or not exercised
- Focus checks (front restored after launch, no focus steal): not exercised. The screen was locked before every
  Chrome run (`r1-coder/screen-state.txt`). The diff changes the launch path, so this PR belongs on the
  end-of-run unlocked-run list.
- A Chrome still starting more than 15 s after an earlier launch would now get the profile error rather than a
  forwarded launch. This is inferred, not run (coder C4).

## Decisions made without you
- Every connection error except a refusal waits; the issue named only the timeout. macOS reports a full listen
  queue as a reset, a broken pipe or EINVAL (`r1-coder/ws-url-kinds*.txt`, `unit-einval-fail.txt`). The cost
  is 15 s for a program that hangs up unanswered, or for an invalid port (#238 owns the range check). See DECISIONS.md.
- The wording differs from the issue's proposal, for two reasons. On main, a Chrome that found 127.0.0.1 taken
  listened on `[::1]` (`r1-coder/repro-main.txt`), so "does not answer on port N" replaces "without the debugging
  port". "Use another port" replaces "set ABX_PORT", because named profiles refuse a differing ABX_PORT.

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
