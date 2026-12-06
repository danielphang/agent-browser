# #167 `text` and `wait --text` see iframe and open shadow-root content

**What changed.** `abx text` and `abx wait --text` read `document.body.innerText` of the top document only, so text
in an iframe (a booking widget) or in an open shadow root (a web component) was invisible to them while `snapshot`
listed it: `wait --text` timed out and `text` printed the page shell. Now:

- One reader, `page.TEXT_JS`, in the abx isolated world: `body.innerText`, then the rendered text of each open shadow
  root, nested ones too. `<style>`, a hidden host's content and `visibility:hidden` text stay out; `display:contents`
  wrappers are unwrapped; an `<svg>` adds nothing (real Chrome 158: `r1-coder/spike/spike-shadow.txt`,
  `r1-coder/spike/spike-shipped-reader.txt`).
- `abx text` prints the page's text, then each frame `snapshot` lists under its `- iframe "<name>" -> <url>` line
  (the same helper builds both). Captcha/vendor frames are still never attached or read.
- `abx wait --text` matches the page every 0.3 s. Once the page's own text misses, it also matches each listed frame
  and lists frames again about once a second, so an iframe a widget adds late is found. When the page itself has the
  text, nothing more is sent than on main (unit test `test_wait_lists_no_frames_when_the_page_has_the_text`).

No new CDP method (TELLS B13's mitigation now names `text` and `wait`). Settle is unchanged (#136).

**Proof.** `r1-coder/proof.txt` has the commands verbatim from the same `t_abx.py` run on main's code and on the
branch. On main every wait times out (5-10 s, exit 1) and `text` prints `Frames / Top button` or `Tee times`. On the
branch: `wait --text` on each frame's click result exits 0 in 0.14 s; on an iframe the page adds 1.5 s after loading,
exit 0 in 1.39 s; on text a component renders into its shadow root 1.5 s after loading, exit 0 in 0.77 s (nested
component too). `text` prints the same-origin, cross-site and late frames each under its `- iframe` line, and the
shadow text without its CSS. Main vs branch on the same `t_abx.py`: no check passes on main and not on the branch
(`r1-coder/main-vs-branch.txt`). The 8 new unit tests fail on main's code and pass at the fix (`r1-coder/red.txt`,
`r1-coder/unit.txt`).

**Cost.** `text` makes the page's AX read (the one `snapshot` makes) even with no frames: no change on the t_abx probe
page (0.145 s both), 0.15 s -> 0.68 s on a 20 000-element page (`r1-coder/spike/cost-text.txt`). Kept as one path
so `text` lists exactly the frames `snapshot` lists (DECISIONS.md #167).

**Unproven / not exercised.** Focus checks: screen locked during both runs (`r1-coder/screen-state-*.txt`); the diff
touches no launch or focus code. Closed shadow roots are out of reach by design. A long `wait` re-attaches to a
cross-site frame about once a second (not page-visible, not measured; finding C3).

**Decisions made without you.** All in DECISIONS.md "`text` and `wait --text` read open shadow roots and the frames
`snapshot` lists": frame and shadow text follow the page's text rather than sitting in place; `wait` lists frames
only after the page misses; no guard on the listing's AX read (`r1-coder/spike/spike-nav-ax.txt`: 0 errors in 76
reads across a navigation); the AX-read cost on frameless pages is accepted.

## Checks
### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "issue-167-coder", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus checks (launch restore, no focus steal, restore after new-tab click)"], "blocking": 0, "should_fix": 0, "nit": 5, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| unit suite at fix 1964824: 536 passed (8 new #167 tests in test_frames.py included) | pass | `r1-coder/unit.txt` |
| tests first: full unit suite at the tests commit 694f6d7 (main's code): 8 failed, each on the missing behaviour (no frame lines in `text`, `wait` timing out on frame-only text, no frame listing); 528 passed | pass | `r1-coder/red.txt` |
| integration t_abx.py at fix 1964824 (lane A, local pages, Chrome 158 on 9335): 121 PASS, 0 FAIL, 3 not exercised (screen lock only), probe-wide stealth checks pass with the new shadow.html page | pass | `r1-coder/integration.txt` |
| issue proof (Done-when): on frames.html `wait --text` exits 0 on each frame's click result (0.14 s); on frames.html?late=1500 `wait --text 'late frame button'` exits 0 in 1.39 s on an iframe the page adds 1.5 s after loading, `abx text` prints the same-origin, cross-site and late frames' text each under its `- iframe` line; on shadow.html `wait --text '3 tee times found'` exits 0 in 0.77 s, nested shadow text too, `abx text` prints both without the <style> or the replaced text. Main's code: every one of these waits times out and `text` prints the page shell | pass | `r1-coder/proof.txt` |
| main vs branch, same t_abx.py at 694f6d7: no check passes on main and not on the branch; the 5 #167 checks go FAIL -> PASS (plus #164 RV1, a main flake, see C2) | pass | `r1-coder/main-vs-branch.txt` |
| tests untouched after the tests commit 694f6d7 (empty diff at 1964824); the tests commit only adds lines vs origin/main (101+1+52, 0 removed) | pass | `r1-coder/tests-diff.txt` |
| focus checks (launch restore, no focus steal, restore after new-tab click) | not-exercised | screen locked: screen-state-integration.txt and screen-state-integration-red.txt show com.apple.loginwindow before both runs; integration.txt lists them as NOT-EXERCISED. The diff touches no launch or focus code. |
