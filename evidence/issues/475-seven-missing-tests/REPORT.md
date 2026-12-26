# Seven missing tests from the follow-up pass (#475)

The follow-up pass of 2026-12-25 found seven behaviours that a change could break with every test still green. This
PR adds one test or integration check for each. It adds lines only and changes no abx code
(`r1-coder/code-diff.txt`, `r1-coder/tests-diff.txt`).

## What changed

| Behaviour | Test or check | From |
|---|---|---|
| A CDP call that fails while abx names a cover keeps main's `covered by div` | `test_cover.py::test_tab_cover_keeps_mains_message_when_the_cover_cannot_be_read` | #151 |
| An `abx open` from a loaded page sends the typed-URL headers | `t_abx.py` `nav_headers_checks`: the `open` of `index.html?tag=stale` from `page2.html` | #153 |
| A frame captcha that clears and returns in the same frame document counts again | `test_challenge_count.py::test_a_frame_challenge_that_clears_and_returns_in_the_same_frame_document_counts_again` | #214 |
| With `ABX_MAX_WAIT` unset, an act sleeps at most 9 min for pacing | `test_paced_refusal.py::test_with_abx_max_wait_unset_an_act_sleeps_at_most_9_minutes` | #256 |
| `click` and `press` hand off a "Leave site?" as `back` and `open` do | `test_leave_site.py::test_a_click_or_a_key_that_leaves_hands_off_as_back_and_open_do` | #316 |
| `type --settle` sends no mousemove, wheel or scroll after the last key | `t_abx.py` `check_type_settle`: the probe's counts in the load's first line after the last key and its last line by the end of `type` | #372 |
| An act from a site's 503 page keeps that site's backoff streak | `test_status.py::test_an_act_from_its_503_page_keeps_the_streak` | #382 |

## Proof

Each new unit test passes on main's code and fails under the mutant its issue section names. Under each mutant the
file's other tests still pass, which was the gap (`r1-coder/red.txt`, from `r1-coder/mutants.py`):

```
## #151 name_cover fallback  (abx/abx/page.py)
      E           abx.cdp.CDPError: Accessibility.getFullAXTree failed
## #214 M3 looked[:1]  (abx/abx/cli.py)
      E       AssertionError: assert 2.0 == 4.0
## #256 MAX_WAIT_S=3000.0  (abx/abx/pace.py)
      E       AssertionError: ["error: KeyError: 'executionContextId'"]
## #316 hand-off only for back and open  (abx/abx/cli.py)
      E       AssertionError: ['ok', 'dialog: beforeunload "" -> dismissed', 'url=http://shop.test/booking title=Booking']
## #382 start_status (0, 429)  (abx/abx/pace.py)
      E       AssertionError: assert {} == {'twitter.test': 1}
abx/abx after the run: clean
RESULT: all mutants caught
```

`MAX_WAIT_S` 0 and 3 fail the same test with `AssertionError: []`: the 535 s hold is refused, so nothing sleeps.

The two `t_abx.py` checks ran offline. `r1-coder/replay.py` loads the branch's `t_abx.py` and replays
`nav_headers_checks` and `check_type_settle` on the logs and transcript of main's last full integration run
(`evidence/issues/456-only-sigterm-ports/rvf1-verifier/integration/`, commit d7b763b7). That commit has main's abx
code, harness, probe pages and probe server (`r1-coder/code-diff.txt`). Each new check passes on the recorded logs. On
a copy with the broken behaviour written in, it alone fails (`r1-coder/replay.txt`):

```
FAIL nav headers: an `open` from a loaded page (index.html?tag=stale, opened on page2.html) sends the typed-URL pro
     detail: open={'Sec-Fetch-Site': 'same-origin', ..., 'Referer': 'http://127.0.0.1:8771/page2.html?tag=p2'} want={'Sec-Fetch-Site': 'none', ..., 'Referer': None}
FAIL type --settle: in those runs the probe's mousemove, wheel and scroll counts on the page match in its first lin
     ... 'moved': [[19, 0, 0], [24, 1, 0]] ...
RESULT: each new check passes on the recorded run and alone fails on its broken copy
```

On the recorded logs the three settle runs read `[[25, 0, 0], [25, 0, 0]]`, `[[19, 0, 0], [19, 0, 0]]` and
`[[23, 0, 0], [23, 0, 0]]`. The full unit suite gives `1227 passed` (`r1-coder/unit.txt`).

## Tradeoffs

- The 503 streak row and the click and press cases are new test functions that call the existing parametrized
  tests with the new inputs. Adding them to the existing parametrize lists would change each list's `ids=` line, and a
  changed test line needs a verifier ruling.
- The two new `t_abx.py` checks pass their names as text, the form the open check-name PR (#480) gives every call.
  An `ALL_CHECKS[312]` index would need renumbering or rewriting after whichever of the two merges second.

## Unproven or not exercised

- The live integration run with the two new checks did not run: lane A owns the `t_abx.py` ports, and this round ran
  unit tests only. `r1-coder/replay.txt` runs the checks' code on recorded logs.
- The settle check misses input in the short time between the last key and the probe's next line, because the probe
  keeps counts of mousemoves, wheels and scrolls and no time for each one. In settle1 of the replayed run that line came 219 ms
  after the last key, and `type` returned 1.78 s after it (`r1-coder/replay.txt`).

## Rounds

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-475-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["integration stealth-check/t_abx.py with the two new checks live"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| red run: each new unit test passes on main's abx code and fails under the mutant its issue section names, while the file's other tests pass under it: except ZeroDivisionError in name_cover (CDPError escapes cover), looked[:1] in check_challenge (multiplier 2.0, want 4.0), MAX_WAIT_S 0, 3 and 3000 (no sleep; a 545 s hold slept), a beforeunload hand-off only for back and open (click and press exit 0 `ok`), start_status (0, 429) (streak {}, want {'twitter.test': 1}); abx/abx clean after the run | pass | `r1-coder/red.txt` |
| unit suite green with the new tests at the tests commit c2cbe625 (1227 passed) | pass | `r1-coder/unit.txt` |
| tests-untouched: empty diff under abx/tests and stealth-check/t_abx.py after the tests commit c2cbe625; the tests commit itself adds 112 lines and removes 0 against main 8cd9cdc3 | pass | `r1-coder/tests-diff.txt` |
| issue proof for the two t_abx.py checks: replayed offline on main's last recorded integration run (456 rvf1-verifier, commit d7b763b7, same abx code, harness, pages and server as main), each new check passes, and on a copy with the broken behaviour written in (the stale open sending Sec-Fetch-Site same-origin and a Referer; 5 mousemoves and 1 wheel during settle1's settle) it alone fails while checks 99, 100, 101, 217 and 218 still pass | pass | `r1-coder/replay.txt` |
| main-vs-branch: the branch changes no file under abx/abx, skills, stealth-check/www or stealth-check/server.py, so abx behaves as on main | pass | `r1-coder/code-diff.txt` |
| integration stealth-check/t_abx.py with the two new checks live | not-exercised | Not run: the brief reserves t_abx.py for lane A's ports (unit tests only). replay.txt runs both new checks' code on the recorded logs of main's last full run instead; no browser was launched, so no screen-state.txt or loadavg.txt. |
