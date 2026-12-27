# Design decisions (grill log)

Each entry: decision · why · evidence. Newest last.

## Round 0 (pre-grill)
- **Headful only.** Why: headless=new still exposes `HeadlessChrome` in UA [TESTED, TESTS.md]; human captcha handoff needs a window.
- **Dedicated user-data-dir `~/.agent-chrome`**, separate from the daily Chrome dir. Why: one Chrome process per user-data-dir;
  state persists on disk across quits [TESTED: Cookies/History/Local Storage present in test profile]; Chrome 136+
  refuses the debug port on the default dir [SOURCE: https://developer.chrome.com/blog/remote-debugging-port
  (Chrome's announcement); its refusal message "DevTools remote debugging requires a non-default data directory" is
  in the installed binary (evidence/issues/23-cite-chrome136-source/); never run against the real profile, by design].
- **No `--disable-blink-features=AutomationControlled`.** Why: webdriver already false without it [TESTED].
- **Driver: patchright `connect_over_cdp`.** Why: 0 CDP-probe hits; agent-browser 6/9 [TESTED].

## Round 1 (2026-12-01)
- **Pacing: adaptive per-domain.** Default dwell 2–6 s, ~1 nav / 5 s / domain, jittered; 2–4× slow-down after challenge/429,
  remembered across runs. Overridable per site.
- **Autonomy: read-only free; confirm before commits** (book, buy, send, post, delete, account changes). 1Password logins allowed without asking.
- **Concurrency: parallel** — one conversation orchestrating multiple subagents, because pacing is the bottleneck.
  Implies: tab/window ownership per agent, pacing state shared per domain (parallel across domains, serial within).
  Open risk: tell B5 (input into hidden/unfocused tabs) — needs a test before choosing tabs vs windows.
- **Action results: mirror Claude in Chrome** [SOURCE: extension v1.0.109 bundle]: short status + automatic post-condition
  checks (element state, navigation, origin guard) + `batch`; explicit `snapshot`/`screenshot` to observe. Add cheap
  change summary (url/title/dialog/new tab) to every action result. (Pending user confirmation.)

## Round 2 (2026-12-01)
- **Action results: mirror Claude in Chrome + change line** (url/title/dialog/new tab). Confirmed.
- **Perception: a11y-tree refs primary, screenshot on demand**, coordinate click fallback. abx maps ref → humanized mouse path to a random point inside the element box.
- **Parallel layout: test B5 first** (windows vs tabs+focus-emulation vs foreground turn-taking), pick what passes.
- **1Password: `op` CLI via desktop-app integration (Touch ID).** abx resolves `op://` refs internally; secrets never printed to the agent.

## B5 test result (2026-12-01)
- Tested 5 layouts (bg tab, turn-taking tabs, tabs+explicit focus emulation, overlapping windows, tiled windows): 0 inputs
  arrived while hidden/unfocused [TESTED, stealth-check/t_b5.py]. Cause: patchright sends `Emulation.setFocusEmulationEnabled`
  on every main frame unless `focusControl` is set [SOURCE: patchright driver coreBundle.js]. Side effect = new tell B6.
- **Decision: one Chrome window per parallel agent** (its tab is genuinely visible) + keep patchright's focus emulation;
  never two concurrent tabs on the same site.

## Round 3 (2026-12-02)
- **Handoff: chat message only.** abx exits 3 on captcha/login wall/2FA; agent stops that subtask and asks in the conversation; user replies "done". Other subagents continue.
- **Lifecycle: ensure-on-demand.** abx launches `~/.agent-chrome` with our flags if the port isn't answering, else attaches. No LaunchAgent.
- **Google account: yes, a secondary account** signed into the agent profile (reCAPTCHA trust, limited blast radius).
- **Run logs: action log + screenshots on error** in `~/.abx/runs/<run>/` (JSONL: command, timing, result, domain; secrets redacted).

## Round 4 (2026-12-02)
- **Persistence: 3 strategies, then report.** Retry once, then ≤3 different approaches (other ref, screenshot+coords, alternate site path); never speed up/retry harder on a challenge (D7).
- **Site notes in repo:** `sites/<domain>.md`, read before first action on a domain, appended after. Doubles as blocks/tells knowledge base.
- **Parallelism: orchestrator decides window count**, bounded by pacing (shared per-domain state; never two concurrent agents on one domain).
- **Harness target day one: generic** — `AGENTS.md` paragraph + `skills/browser/SKILL.md` + `abx` on PATH. Any shell-capable agent.

## No focus stealing (2026-12-02) [TESTED, see TESTS.md]
- With Chrome already running, abx never steals focus provided it: creates agent windows only via
  `Target.createTarget {newWindow:true, focus:false}`; never calls `ctx.new_page()` or `bring_to_front()`. Enforced in code + regression test.
- Launch always steals focus (all 3 methods). Mitigation: record frontmost app before launch, re-activate it once Chrome's
  port answers (brief flicker, [TESTED #4]: test Chrome frontmost ~0.4–0.5 s early in launch, then the recorded app is
  back ~3.3 s before `abx open` returns; `evidence/issues/4-prove-focus-restore/r1-coder/`). Launch happens once per Chrome session, so this is rare. Alternative if it bothers
  you: start `~/.agent-chrome` at login.
- Known gaps [TESTED #4, `evidence/issues/4-prove-focus-restore/r1-verifier/`]: a `target=_blank` click activates
  Chrome (Chrome itself does it) for ~2.4 s; abx restores the previous app before returning. A tab the page opens after
  the command returned (late `window.open`) leaves the agent Chrome in front until the user switches away; abx does not
  take the front back. Round 2 tried to (re-activate the app recorded when the previous command ended) and round 3
  removed it: abx cannot tell a stale record from a user who went to the agent window on purpose (e.g. exit-3 login
  hand-off), and activating the recorded app there pulls the user out of the window they are typing in
  (`evidence/issues/4-prove-focus-restore/r2-verifier/repro-paths.txt` P1). abx moves focus only inside the command
  that caused the change. The round-2 unit test was rewritten to assert the opposite (late tab adopted, no app
  activated); it fails on the round-2 code (`.../r3-coder/red-new-test-on-r2-code.txt`).

## Coverage against the bot-protection server design (2026-12-02)
- Mapped every rule in the user's "Research Bot Protection Server: Design" doc to a tell (`TELLS.md`, coverage table).
  Layers 1–2 and most of layer 3 pass intrinsically (real Chrome, own Mac, home IP, no emulation).
- **abx does its own input dispatch; no patchright locator actions or `mouse.move(steps)`.** Why [SOURCE: patchright
  coreBundle.js]: locator click/hover/fill call `DOM.scrollIntoViewIfNeeded` (programmatic scroll, C11); `mouse.move`
  interpolates a straight line with no delay (C9); the mouse position restarts at (0,0) on every connection (C10), and abx
  reconnects per command. Patchright stays for connection, isolated-world evaluate and the a11y snapshot.
- **Honeypot guard (D9):** abx refuses to act on elements that aren't visible or aren't the hit-test target — the doc's
  honeypot rule is a hard override to block.
- **Pacing gains multi-window caps and `Retry-After`** (D1, D12), and gap jitter must have CV ≥ 0.3 (the doc flags < 0.05).
- **`open` sends typed-URL navigation headers (B8).** Tested (#14, 2026-12-04, Chrome 158): `abx open`
  (`Page.navigate`, transitionType=typed) sends `Sec-Fetch-Site: none`, `Sec-Fetch-User: ?1`,
  `Upgrade-Insecure-Requests: 1` and no `Referer` — the Fetch Metadata profile of a user-typed URL — with the same
  header names and order as a link click (which adds `Referer` and `same-origin`). No code change; `open` keeps
  `Page.navigate`. Guarded by the gating "nav headers" checks in `stealth-check/t_abx.py`
  [evidence/issues/14-nav-header-parity/r1-coder/nav-diff.txt]. A capture of the URL typed by hand is out of scope:
  #60 was closed by triage, since it needs a person at an unlocked screen and cannot change abx. The SKILL rule "Click
  links, don't `open` them … `open` only a URL the user gave you" (or a list page `back` could not return to) still applies because a run of `open`s looks like a
  run of typed URLs.

## Skill packaging (2026-12-03)
- Skill lives at `skills/browser/SKILL.md` (harness-neutral); `.claude/skills/browser` is a relative symlink to it.
  [TESTED: Claude Code 2.1.334, `claude -p` in a scratch dir with a symlinked `.claude/skills/<name>` listed the skill and
  invoked it.] Other harnesses reach it through `AGENTS.md`.

## Build workflow (2026-12-03)
- Stages, separate agents, evidence rules: `WORKFLOW.md`. Tests before code (test-writer ≠ coder); acceptance by a
  naive agent that only reads SKILL.md; every pass cites raw files in `evidence/`; loops capped at 3 rounds; real site
  hit only in acceptance (≤ 2 runs). Final user report: `REPORT.md`.
- abx uses raw CDP, not patchright (spike `evidence/00-spike/`): refs = backendDOMNodeId, survive reconnect; removes
  patchright's focus emulation, programmatic scroll, (0,0) mouse origin and zero-delay moves (C9–C11).

## Pacing floor (2026-12-04, #17)
- Gaps between acts on one domain are floored at 1 s (`pace.FLOOR_S`, × challenge multiplier). Why: acceptance r1
  check 11 could only be graded on `waited_s` > 0, which a slow-thinking agent never triggers; "no two acts closer than
  the floor" is gradable from `actions.jsonl` and is now something abx guarantees (unclamped σ 0.4 put ~1 % of act gaps
  under 1 s). Possible tell: a point mass at 1 s in gap timing (D1 `beh.timing.regular`); it only catches the ~1 % of
  draws below 1 s, so CV stays ≈ 0.4. Back-to-back waits are proven in `stealth-check/t_abx.py` on `pace.localhost`
  (abx skips pacing only for exactly `localhost`/`127.0.0.1`).

## Scheduled runs (D8) are handled by skill guidance (2026-12-03, #18)
- `skills/browser/SKILL.md` "Recurring checks": jitter start by minutes, ≥ 15–30 min per site, back off when nothing
  changes, pause overnight unless asked, stop when the goal is met. README's example drops the fixed `/loop 30m`.
- abx does not (yet) warn or refuse when a domain's runs look periodic: it would need cross-run per-domain history and
  thresholds (warn vs refuse) — a separate design decision, filed as #28.

## Non-ASCII typing (2026-12-04, #10)
- `abx type` accepts any printable character; tab, newline, control and format characters (ZWJ) are still a usage
  error (exit 2). Still only `Input.dispatchKeyEvent` (no new CDP method; `Input.insertText` stays forbidden, C5).
- Event shape [TESTED: spike `evidence/issues/10-type-non-ascii/r1-coder/spike-variants.txt`, Chrome 158]: one
  keyDown carrying `text` + keyUp per character. An accented Latin letter is its base letter's key (`é` → `KeyE`/69,
  `Ñ` with Shift); anything else (東, 😀, €, ß) has `code ""`, keyCode 0. Chrome then fires keydown → keypress →
  beforeinput/input `insertText` → keyup, all trusted.
- Rejected: faking an IME key (`key: "Process"`, keyCode 229) — Chrome also fires a `keypress` for it, which a real IME
  never does; a dead-key sequence (`Dead` then the letter) — on macOS real dead keys go through composition events,
  which `dispatchKeyEvent` cannot produce, so it would add events without matching reality. Accepted residual: no
  composition events for CJK (TELLS C15).
- The old unit test `test_chars_outside_table_raise` (é/€/😀 must raise) encoded the contract this issue changes; it
  is replaced by `test_unprintable_chars_raise` plus positive tests for those characters.

## HTTP 429/503 backoff without reading Retry-After (2026-12-04, #13)
- After an act that loaded a new document, abx reads `performance.getEntriesByType('navigation')[0].responseStatus`
  in its isolated world (no new CDP method; spike `evidence/issues/13-retry-after-backoff/r1-coder/spike.txt`).
  429/503 hold the domain in `pacing.json`; the next act there waits (announced on stderr before the sleep).
- `Retry-After` is not exposed to page JS for the document. Reading it would need `Network.enable` (forbidden, B1) or a
  second request for the URL — which is the early retry D12 warns about. So: a conservative backoff instead, 120 s ×
  2^(n−1) for the n-th consecutive 429/503 on the domain, capped at 30 min, +0–20 % jitter; any other status resets n.
  Residual (TELLS D12 "partial"): a server asking for more than that is still retried early, once per doubling.
- A challenge page (often served as 403/503) is handled by the challenge handoff, not the backoff: the user is solving
  it, and holding the domain for 2 min after would only stall the agent.
- localhost/127.0.0.1 and `ABX_PACE=0` still never wait (same rule as pacing).
- Merged with review round 3's two should-fix findings deferred (loop cap reached; burn-down gatekeeper, without the
  user): R3-1, the act's own domain (e.g. a search page) gets its own 429 streak when a click from it lands on a 429
  site, so it is held longer than the landed site (up to 30 min) and the printed wait can be the act domain's; R3-2,
  CONTRACT.md / DESIGN-abx.md still describe `Pacer.response` before the R2-1 fix. Both err toward waiting longer,
  never toward an early retry (the stealth direction D12 cares about). Follow-up issue proposed to the orchestrator (not yet filed); evidence
  `evidence/issues/13-retry-after-backoff/r3-review/` (click-holds-origin-repro.txt, doc-drift.txt).
- #108 (2026-12-04): `Pacer.after` used to overwrite the landed domain's slot, so an act paced on site A that landed
  on site B under a hold replaced B's 2-30 min hold with a ~2.5 s gap. It now keeps the later of the two. The paced
  domain's own slot is still set to `now + gap`: `before()` has just waited out anything held there, and a max() with
  `before()`'s reservation would skew the D1 gap distribution. Residual: a hold another agent sets on the paced
  domain *during* this act is still overwritten (narrow race; follow-up #114). Same issue: `Tab.call` raises on a JS exception like
  `Tab.eval`, so a click guard that throws refuses instead of passing. Evidence `evidence/issues/108-fail-closed/`.
- #108 test-change ruling (r1 verifier): the tests commit 97ee195 changed one line of `abx/tests/CONTRACT.md` (the
  `Pacer.after` row: the landed domain's slot is now set "without shortening a later slot already there"). Accepted:
  it is the contract text for the new behaviour, no test assertion was removed or weakened (only added lines in
  `test_pace.py` / `test_page.py`), and nothing under `abx/tests` changed after 97ee195. Evidence
  `evidence/issues/108-fail-closed/r1-verifier/test-diff.txt`.
- #108 deferral (gatekeeper): four nits were open at merge and are deferred to #114: the paced-domain hold race
  (V2/C1), no test for the STYLE_JS non-element guard (V3), and two doc nits (R1 DESIGN-abx.md, R2 SKILL.md wording).
  No `blocking` or `should-fix` finding was open. The merge rule does not hold a merge for nits; the gatekeeper
  writes no code, so it filed them instead of starting a fix wave. Undo: fix them under #114. Evidence
  `evidence/issues/108-fail-closed/REPORT.md`.

## Named profiles (2026-12-04, #19)
- `$ABX_HOME/profiles.json` maps a name to `{"dir", "port"}`; `abx --profile NAME` (wins) or `ABX_PROFILE_NAME`.
  The agent name defaults to the profile name, so a profile's window state never collides with another Chrome's
  (the walkthrough needed ABX_PROFILE + ABX_PORT + ABX_AGENT set together). Hand-edited file; no `profiles` command.
- An `ABX_PORT`/`ABX_PROFILE` that contradicts the named entry is a usage error (exit 2), not a silent override.
- Mismatch is a **warning**, not an error (as the issue asks): the Chrome on the port may have been started by hand
  on purpose. The running profile is read from the process command line (`ps -ww -o command= -p <pid of the
  listener>`), outside the browser: no CDP method (`Browser.getBrowserCommandLine` answers only "if, and only if
  --enable-automation is on the commandline" per the CDP protocol docs, itself a tell), so no new tell. A pid that
  cannot be read gives no warning.
- The everyday Chrome's data dir (`~/Library/Application Support/Google/Chrome`, or a dir inside it) is refused
  wherever it comes from (exit 2, Chrome untouched), on top of Chrome 136+ refusing the debugging port there.
- Evidence: `evidence/issues/19-named-profiles/r1-coder/` (unit.txt, live-profiles.txt: two profiles side by side).

## Per-window pacing caps (2026-12-04, #12)
- Caps are per domain (same key as pacing), counted in act slots: defaults 5/10s, 20/1m, 120/10m, 400/1h, 2000/24h.
  Why these: the gap alone allows ~24 acts/min; a person clicking through one site rarely sustains more than ~20/min,
  and a long session averages far less (~12/min over 10 min, ~7/min over an hour). The 24 h cap bounds an unattended
  `/loop`. They are guesses at "human-plausible", not measured — tune in `pacing.json` `"caps"` when a site says so.
- A cap hit waits (announced on stderr before the sleep, logged as `cap`), never fails: failing would push the agent
  toward retrying or another route, which is the early retry D1/D12 warn about.
- Defaults live in code, not written into `pacing.json`, so changing them reaches existing installs; the file holds
  only the user's overrides. Per-IP and per-query caps from TELLS D1 are not modelled (one IP; no query notion).
- The window check counts every recorded slot after `slot − window`, including slots other agents reserved later than
  this one; this can only make an act wait longer, never shorter.
- No new CDP method.
- Test changes after the tests commit: `test_caps_override_order_and_null_disables` asserted the a.com wait was ≥ 60 s,
  but the fake clock had already advanced by b.com's gap wait (2.5 s), so the correct wait is 60 s − 2.5 s; the test
  now asserts the act lands exactly 60 s after the first a.com slot (stricter). `stealth-check/t_abx.py` gained the
  two `caps:` checks (additive; no existing check changed), `test_bad_cap_value_raises` was added after implementation (a `0` cap crashed on empty history;
  now a clear error, as for a bad window key), and `abx/tests/CONTRACT.md` (the interface
  spec) documents `caps`, `window_s` and the new `before`/`after` behaviour.
- Merged at the review loop cap (r3) with R3-1 (should-fix) and nits open, as the merge rule allows: deferred to #112
  (R3-1, R3-2/R2-2/RF2V-1, RF2V-2, V3, C2) and #58 (V1/V2/V4). Undo: revert the squash commit, or fix via #112.
- Loop-3 rebase: `stealth-check/t_abx.py` conflicted with #16's probe checks (`ALL_CHECKS[46..50]`); both kept, the
  two `caps:` checks renumbered to `[51]`/`[52]` and run as step 10c after the 10b probe controls (still before the
  challenge check); no check text or condition changed. Integration not re-run on the rebased tree (one integration
  lane; gatekeeper runs the unit suite only), so it is not-exercised there. Evidence:
  `evidence/issues/12-pacing-window-caps/rebased-tests.txt` (220 passed), `rebase-tests-diff-vs-main.txt`.

## snapshot --find (2026-12-04, #107)

- `abx snapshot --find TEXT` filters the formatted outline only (role or name, casefolded; ancestors and header kept;
  refs unchanged; the snapshot state is still saved). No CDP change, no change to the default outline.
- The issue's optional `text <eN>` (subtree text) was left out to keep the PR a pure formatting change; filed as #116.
- Merged before any loop cap with only nits open (V1/R3, V2, R1, R2) and three not-exercised checks (focus checks:
  screen locked; t_abx.py: reserved for another lane; ancestors on a real-Chrome page: no nested local page, covered by
  unit tests and a 42000-case fuzz). Deferred to #117. The diff does not touch launch or focus code.
  Evidence: `evidence/issues/107-snapshot-find/REPORT.md`. Undo: revert the squash commit.
- No test line was removed or changed after the tests commit d595cc6 (the tests commit adds 87 lines, removes 0), so
  no test-change ruling was needed.

## site notes pointer (2026-12-04, #109)

- After an act's `url=` line abx prints `site notes: <path>` once per agent+host when `skills/browser/sites/<host>.md`
  exists; only acts print it (not snapshot/text/wait). The told-hosts list resets when abx opens a new window
  (documented in SKILL.md). No CDP change.
- Merged before any loop cap with only nits open (V1, V2/C1, RV1, RV2), deferred to #119. Not exercised: t_abx.py
  (another lane owned the ports; replaced by a separate-port real-Chrome e2e run) and focus checks (screen locked).
  The diff adds an output line in `Run.act` after `chrome.restore_front` but changes no launch or focus logic.
  Evidence: `evidence/issues/109-site-notes-pointer/REPORT.md`. Undo: revert the squash commit.
- No test line was removed or changed after the tests commit 52c8d25 (additions only), so no test-change ruling.

## Recurring checks never use `/schedule` (2026-12-04, #29)
- README's "Across conversations, use `/loop` or `/schedule`" is replaced: a `/loop` left running in an open session,
  or a local scheduler (cron/launchd) starting `claude -p` on the same Mac. `/schedule` starts a cloud agent
  (built-in skill description, `evidence/issues/18-loop-jitter-guidance/r1-verifier/claude-code-skill-descriptions.txt`),
  which cannot reach the local agent Chrome.
- Also added one clause to `skills/browser/SKILL.md` "Recurring checks" (the issue named only README): an agent asked
  to set up a recurring check reads only SKILL.md, so the same wrong turn was open there. Undo: revert that line.
- Evidence: `evidence/issues/29-readme-schedule-local-chrome/r1-coder/` (doc-diff.txt, grep-schedule.txt).
- Review fix wave (RV2-S1): the cron/launchd recipe now `cd`s to the repo (the skill is project-level), puts
  `claude`/`uv` on PATH, and pre-allows abx with `--allowedTools "Bash(uv run --project abx abx *)"` because a headless
  run cannot approve tool calls. Evidence: `rvf1-coder/headless-allowedtools.txt`, `rvf1-verifier/cron-replay.txt`
  (literal recipe under `env -i`: `usage: abx` with the rule, BLOCKED without).
- Merged before any loop cap with only nits open (RVF1-N1/R2-N2 allow rule misses SKILL.md's absolute-path and
  `ABX_AGENT=` forms; R2-N1 self-contradictory lead-in), deferred to #120. Not exercised: t_abx.py (docs-only; another
  lane owned the ports); no launch/focus code touched. Evidence: `evidence/issues/29-readme-schedule-local-chrome/REPORT.md`.
  Undo: revert the squash commit.
- No test line changed (test-diff.txt empty in every round), so no test-change ruling.

## Dead spike scripts and PLAN.md deleted (2026-12-04, #110)
- Deleted `stealth-check/t_patchright.py`, `t_pr2.py`, `t_zendriver.py` (spikes importing patchright/zendriver,
  undeclared in `abx/pyproject.toml`; none referenced outside `evidence/`) and `PLAN.md` (v4 plan
  "CLI on patchright", superseded by `DESIGN-abx.md` and the raw-CDP decision above). The plan's content survives in
  git history and the decisions it fed are already in this file and `DESIGN-abx.md`. Undo: revert the squash commit.
- Part 3 of the issue (moving raw evidence out of git) changes `WORKFLOW.md` and the issue itself says it needs the
  operator's yes, so it was not done; it is tracked by #111 (open), which outlives this closed issue.
- `stealth-check/t_b5.py` and `t_focus2.py` also import patchright but are cited as evidence (`DECISIONS.md` B5 result,
  `TESTS.md` focus section, `t_abx.py` comments) and were not named by the issue: kept; follow-up #122.
- `stealth-check/rt_enable.py` was deleted in round 1 as unreferenced and restored in fix wave 1 (verifier r1 V1):
  it is the positive control in `TESTS.md` "Validation of the harness" (raw `Runtime.enable` for 4 s → probe
  `cdpNow`=true), the only runnable proof that the B1 probe can fire; `t_abx.py` checks B1 negatively only. It is
  now named in that `TESTS.md` row. Evidence: `evidence/issues/110-delete-dead-spikes/r1-verifier/f1-rt_enable-is-b1-positive-control.txt`.
  A B1 positive control inside `t_abx.py` (so `rt_enable.py` can go) is #123.
- Evidence: `evidence/issues/110-delete-dead-spikes/r1-coder/refs-before.txt` (before), `rf1-coder/refs-after.txt`
  (final state), `REPORT.md`.
## Click StaticText refs (2026-12-04, #66) — verifier r1 test-change ruling
- Loop-3 rebase onto main 0fecf9a: `stealth-check/t_abx.py` conflicted with #12's two `caps:` checks, which took
  `ALL_CHECKS[51]`/`[52]`. Both sets kept; the three #66 checks are appended after them and their `check(ALL_CHECKS[…])`
  indexes changed 51/52/53 → 53/54/55. Ruled **accepted**: index renumbering only, no check text, condition or order
  changed, and without it the #66 results would have been recorded under the `caps:` names. TELLS.md D9 kept main's
  TESTED row and appended the two #66 honeypot checks. Evidence:
  `evidence/issues/66-click-statictext/r1-verifier/rebase-range-diff.txt`, `tests-diff.txt` (only added lines vs main),
  `integration-branch.txt` (checks 53–55 PASS under their own names). Undo: revert the tests commit.

## Click StaticText refs (2026-12-04, #66) — verifier r2 rebase ruling
- Rebase onto main 209e643 (#113 fail-closed landed during this round): `abx/abx/page.py` STYLE_JS conflicted. Main
  added `if (this.nodeType !== 1) return 'not an element';` (fail closed for a StaticText ref, which used to throw and
  pass silently); #66 makes text nodes measurable. Resolved as `if (this.nodeType !== 1 && this.nodeType !== 3) return
  'not an element';` followed by the #66 lines: text refs are handled, any other non-element still fails closed, and
  #113's `_value` still raises on a JS exception. Why: keeps both changes' intent; no test line changed (tests diff vs
  main is additions only). Evidence: `evidence/issues/66-click-statictext/r2-verifier/rebase.txt`,
  `rebased-tests.txt` (225 passed), `integration-branch.txt`, `main-vs-branch.txt` (no regression; main now refuses
  every StaticText ref as `not an element`). Undo: revert the #66 squash commit (main's line comes back as it was).
- No removed or changed test line in r2 (`tests-diff.txt`: empty since the rf1 tests commit; 25/0 vs main).

## Click StaticText refs (2026-12-04, #66) — verifier r3 rebase ruling
- Rebase onto main f9f4d38 (#118 site notes pointer landed during this round): only `DECISIONS.md` conflicted (both
  sides appended a section at the end); kept both, main's #109 section first. No code or test conflict; #118's
  SKILL.md edits (site notes lines) do not touch the `abx click` lines this PR changes. No removed or changed test
  line: tests untouched since the rf1 tests commit, additions only vs main (t_abx.py 25/0, index.html 15/0).
  Evidence: `evidence/issues/66-click-statictext/r3-verifier/rebase.txt`, `tests-diff.txt`, `rebased-tests.txt`
  (241 passed), `main-vs-branch.txt`. First runs on the old base ecb0f2d kept in `r3-verifier/pre-rebase-ecb0f2d/`.
  Undo: revert the #66 squash commit.

## Click StaticText refs (2026-12-04, #66) — review fix wave 1 (R2-B1)
- `abx type` keeps refusing a `StaticText` ref (`error: not clickable (not an element)`, as main did) while `abx click`
  accepts one: `click_node(…, text=False)` from `cmd_type` makes STYLE_JS treat a text node as before #66. Why: typing
  needs a focusable target; clicking a paragraph's text sent the keys to BODY and reported `ok`, and clicking a
  label's text toggled its checkbox and sent the keys there (review2 R2-B1). Conservative over checking
  `document.activeElement` after the click, which would still click. New t_abx.py check "StaticText: type on a text
  ref is refused" (added lines only). Evidence: `evidence/issues/66-click-statictext/rvf1-coder/` (integration-red.txt
  FAIL → integration.txt PASS, repro-type.txt). Undo: drop the `text` argument (STYLE_JS accepts text nodes for both).

## Click StaticText refs (2026-12-04, #66) — gatekeeper merge ruling
- Merged before the loop cap with two should-fix findings open, without a further fix wave. R3-S1 (PR head on GitHub
  stale, no REPORT.md) is a process finding the gatekeeper closed itself: pushed the reviewed branch with
  `--force-with-lease` and replaced the PR body with REPORT.md. R2-S1/R3-S2 (a CSS pseudo-element hit makes COVER_JS
  throw a raw TypeError; fails closed) is pre-existing on main for element refs and outside #66's scope, so it went to
  its own issue #124 instead of a fix wave; the verifier's ::before-overlay edge case (also clicks on main) is #125.
  The five reviewer nits (R3-N1..N5) are deferred to #126. Why: the merge rule's conditions 1-4 hold (no blocking
  finding or failed check in rvf1-verifier and r2-review; r2-review read the final code; 241 unit tests green on the
  branch rebased onto origin/main a01f33e (#110 landed meanwhile; only DECISIONS.md append conflicts, both kept); REPORT.md proves the Done-when). Evidence:
  `evidence/issues/66-click-statictext/gates.txt`, `rebased-tests.txt`, `REPORT.md`. Undo: revert the #66 squash
  commit.
- Focus/frontmost checks were not exercised in any round (screen locked); the diff does not touch launch or focus code.

## Click guard: modal dialogs and inert (2026-12-04, #42)
- `abx click`/`type` refuse, before any pointer input, an element outside an open `:modal` element
  (`not clickable (covered by dialog "<name>")`) or inside an `inert` subtree (`not clickable (inert)`).
  `DOM.getNodeForLocation` does not see a `showModal()` dialog's `::backdrop` as a cover: on old main 1ec5375 it
  returned the element underneath and abx reported `ok` for a click that did nothing (`r1-coder/red-integration.txt`);
  on the rebased base cb442d8 (after #66) the backdrop hit is a pseudo-element and the click fails closed with the raw
  `CDPError: TypeError: … toLowerCase` of #124 (`rf1-coder/repro-main.txt` cases 1, 9, 10). So on the current base this
  change turns that TypeError into a reason the agent can act on. The check is one more isolated-world function
  (`Runtime.callFunctionOn`, already allowlisted): no new CDP method, no new tell.
- Stacked modals (r1 verifier V1): the first version required the element to be inside every open modal, which refused
  every element of the topmost of two sibling modals (main clicks it). Now only modals that are not themselves blocked
  count: `document.elementFromPoint` at a modal's centre lands inside it only when no modal above covers it (a higher
  modal's `::backdrop` hit-tests as that dialog, and blocked content is skipped). An element under a lower modal while
  a higher one is open is refused as `covered by dialog "<top>"`. Evidence: `rf1-coder/repro-after-branch.txt` vs
  `rf1-coder/repro-main.txt` (cases 4-7), `rf1-coder/integration.txt` (stacked-modal checks). Edge left as is: a top
  modal whose centre is covered by something above it in the top layer (e.g. a popover) does not count, so the guard
  falls back to hit-testing for it, as on main.
- Modals inside shadow roots are not seen by `BLOCKED_JS` (`querySelectorAll(':modal')` does not cross them); a click
  behind one currently fails closed via the backdrop hit (#124 TypeError), as on main (`rf1-coder/repro-main.txt`
  case 8). Undo: drop the `BLOCKED_JS` call in `Tab.click_node`.
- `inert` alone was already refused on main, but as `covered by body` (hit-testing skips inert nodes); now it says why.
- Evidence: `evidence/issues/42-modal-dialog-inert-click/r1-coder/` (red-integration.txt, integration.txt), `rf1-coder/`.
- Test-change ruling (r1 verifier, loop 3): rebasing onto origin/main cb442d8 conflicted in `stealth-check/t_abx.py`
  `ALL_CHECKS` (#12 and #66 had taken `[51..57]`). Both lists kept; the three #42 check names moved to `[58..60]` and
  their three `check(ALL_CHECKS[51|52|53], …)` call sites renumbered to match. No check name, condition or detail
  changed and no line was removed; ruled acceptable. After the rebase the tests diff since the tests commit is empty
  and the tests commit adds lines only vs main. Evidence: `evidence/issues/42-modal-dialog-inert-click/r1-verifier/`
  (rebase.txt, test-diff.txt, integration.txt: `[58..60]` PASS).
- Gatekeeper (loop 3): merge rule holds (r2-verifier and review2 pass, no blocking or failed check; reviewer read the
  final code diff; `rebased-tests.txt` 244 passed; `REPORT.md`). Four open nits (RV2-1..4, V4) deferred to #127
  rather than a fix wave; focus/frontmost checks not exercised (screen locked), diff does not touch launch/focus code.
  Evidence: `evidence/issues/42-modal-dialog-inert-click/` (gates.txt, rebased-tests.txt, REPORT.md). Undo: revert the
  #42 squash commit.

## Tabs opened during a non-act command are adopted next (2026-12-04, #34)
- `Run.close()` no longer lists the targets open at command end as `seen`; it records the page targets `attach()`
  listed at command start plus the tab the command ends on. So a tab the page opens while `wait`, `snapshot`, `text` or
  `screenshot` runs (or after an act's 2 s new-tab window) still looks new to the next command, whose `attach()` adopts
  it if its `openerId` is our tab (same rule as before; orphans and other agents' tabs are never adopted). Why this and
  not a new-tab check inside `cmd_wait` (the issue's other option): it covers every command in one place and removes a
  `Target.getTargets` call from `close()`; no CDP method added. `wait --text` itself keeps polling the tab it started
  on; it does not switch mid-wait. Undo: restore the `Target.getTargets` block in `close()`.
- Focus is unchanged: abx moves the front only inside the command that caused it (#4). The local proof page opens its
  tab 4 s after the click, which Chrome turns into a popup window and brings to the front during the `wait`; that is
  measured as an INFO line ("focus: tab the page opened during `wait` activates Chrome? (#34)") and the `wait` command
  is excluded from the gating "no focus steal" check, like the target=_blank click before it. This was decided in the
  tests commit, before any implementation. Evidence: `evidence/issues/34-adopt-tab-opened-during-wait/r1-coder/`
  (integration-red.txt: only the #34 check fails on main's code; integration-red-try2-popup-window.txt: the first
  placement made later probe pages load in that popup window, A4 `outer == inner`, and counted the popup as a steal;
  integration.txt: all gating checks pass on the branch).
- Test-change ruling (r1 verifier, #34): the tests commit 7149758 changed one existing `stealth-check/t_abx.py` line, the
  gating "no focus steal" list, to also exclude the `wait` command of the #34 check. Accepted: the same reproduction
  on main's code shows Chrome coming to the front during that `wait` too (`repro-main.txt` S1, `front after=
  com.google.Chrome`), so it is the page's late `window.open` (Chrome activates itself for the popup window), not abx;
  the exclusion covers that one command object only, it stays measured as INFO, and the command that adopts the tab
  does not bring Chrome forward (`repro-focus-branch.txt` S6: only the user's app frontmost during it). Leaving Chrome
  frontmost after such a popup is tracked in #32. No test line changed after the tests commit (`tests-diff.txt`).
  Evidence: `evidence/issues/34-adopt-tab-opened-during-wait/r1-verifier/`. Undo: restore the old `stolen = …` line.
- Gatekeeper (#34): merged after one round with only nits open (verifier V1/V2, reviewer R1-R3, coder C1/C2; no
  `blocking`, no `should-fix`, no failed check), rather than spending a fix wave on wording. Deferred to #132 (nits),
  #130 (`wait --text` does not look in a tab opened during the wait, C2) and #131 (adopted popup windows: later `open`
  loads inside the popup, A4 outer == inner, V2). Evidence: `evidence/issues/34-adopt-tab-opened-during-wait/gates.txt`,
  `REPORT.md`. Undo: revert the #34 squash commit.

## Snapshot lines carry field values and states (2026-12-04, #105)
- `format_snapshot` appends ` = "<value>"` and ` (<states>)` between name and ref, read from the AX nodes
  `Accessibility.getFullAXTree` already returns: no new CDP method, no new tell. Choices made without the user, each
  the conservative one: only states that are set print (absence = unticked/collapsed/enabled, keeps long checkbox
  lists short); `pressed` is shown too (same mechanism as `checked`, for toggle buttons; not in the issue's list);
  values are cut at 100 chars (a textarea can hold an essay); `--find` still matches role and name only. Chrome itself
  masks password values (`•••••••` for `hunter2`, captured in `ax-capture.json`). Undo: drop `_extra()` from page.py.
- Test change (needs the r1 verifier's ruling): the tests commit changed one existing `stealth-check/t_abx.py` line,
  the `REF` regex, so `ref()` still finds a line that now carries a suffix. Without it the showModal checks would break:
  Chrome focuses the dialog's first button (`Inside button`), so its line becomes `- button "Inside button" (focused)
  [eN]` (`r1-coder/ax-capture-modal.txt`, `real-tree-render.txt`). The new regex matches role, name and ref exactly as
  before and only skips an optional ` = "…"` and ` (states)` between them. Evidence:
  `evidence/issues/105-snapshot-values/r1-coder/`.
- Test-change ruling (r1 verifier, #105): **accepted**, both changed test lines in tests commit 830edd5. (1)
  `stealth-check/t_abx.py` `REF`: the name group went from greedy `"(.*)"` to lazy `"(.*?)"` plus optional
  ` = ".*?"` and ` \([a-z, ]+\)` before the ref; the pattern stays anchored at `$`, so the ref is still the last
  `[eN]` on the line even when a value contains `"`, `(x)` or `[e1]` (`ref-regex-quote-check.txt`), and every
  pre-existing check passes with it (main-vs-branch: 67 gating checks, the only differences are the two new #105
  checks, FAIL on main, PASS on branch). Without it `ref()` would miss `- button "Inside button" (focused) [eN]` in the
  showModal checks. (2) `abx/tests/CONTRACT.md` `format_snapshot` row: the old text is kept verbatim and only extended
  with the value/state clause, matching the new behaviour. Neither weakens a check. Evidence:
  `evidence/issues/105-snapshot-values/r1-verifier/` (`tests-untouched.txt`, `main-vs-branch.txt`,
  `integration-branch.txt`, `integration-main.txt`).
- Gatekeeper (#105): merged after one round with only nits open (verifier V1 unescaped values, V2 date/time inputs
  shown only as sub-spinbuttons; coder C1 resolved by the verifier's ruling) and no `blocking`, `should-fix` or failed
  check, rather than a fix wave. Deferred to #134 (V2) and #135 (V1). Focus checks not exercised (screen locked); the
  diff touches no launch/focus code. Evidence: `evidence/issues/105-snapshot-values/gates.txt`, `REPORT.md`. Undo:
  revert the #105 squash commit.

## Settle tolerates rotating text (2026-12-04, #1)
- A settle poll is calm when either (1) `[href, innerText.length, readyState]` equals the previous poll — main's rule,
  unchanged — or (2) the whole poll `[href, length, readyState, 32-bit hash of innerText]` was already seen in this
  settle. Done after 2 calm polls in a row on a complete document (`nav_s`, `max_s`, mid-navigation reset as before).
  Why: a carousel swaps text in place forever, so rule 1 never held and every act waited out the timeout (local
  repro: open 20.5 s, click 10.9 s — `evidence/issues/1-settle-carousel/r1-coder/integration-red.txt`); it only
  cycles through text it has shown, so rule 2 settles it in ~2 s.
- Rule 2 is only added, never replacing rule 1, so no page settles later than on main (Property 1, by induction:
  the calm count is ≥ main's count at every poll). `settle` returns `True` when rule 1 alone would stop on that poll
  and `"cycling"` otherwise; the CLI then prints `settle: cycling text (carousel or loading animation); if content is
  missing, abx wait --text "<expected>"`. Pinned by a 2000-sequence differential test against main's rule
  (`abx/tests/test_settle.py`). Design and matrix: `evidence/issues/1-settle-carousel/design.md`, review
  `design-review.md` (loop 3).
- Rejected on the way (evidence in `evidence/issues/1-settle-carousel/`): r1 "element count unchanged" settled
  mid-stream and timed out on markup carousels; r2 "text length and element count stay under their high" settled
  mid-stream on carousel pages and mid-render on same-href re-renders, and never settled on pages that keep adding
  invisible nodes (R2-1..R2-3); r3 "no poll not seen before" (rule 2 alone) timed out on same-length fast tickers that
  main settled in ~1 s (V3-1). Each replaced main's rule and lost a page class it handled. Element count is not used:
  invisible nodes are not content.
- Decisions made without the user — trade-off (row 8 of the design matrix, accepted by the loop-3 design review): a
  page whose only sign of loading is text animating in place ("Searching." → "Searching..", a blinking label), a
  carousel page whose results arrive in one batch later (carousel-spa.html), a pause in loading on a page with a
  carousel (a stalled stream, review A1), or a click on a carousel page whose script navigates more than 1.5 s
  later (carousel-nav.html: the act returns at ~2.5 s with `url=` still the old page; main returned at 4.3 s on the
  new page only because the carousel kept it unsettled, and without a carousel main misses it too — verifier V-1,
  `evidence/issues/1-settle-carousel/rH-verifier/matrix_real_chrome.txt`, `rf1-coder/v1_repro.jsonl`) can settle
  before the content or the new page arrives. Before it arrives these
  look exactly like the issue's carousel in the polled text, so any rule that fixes the issue settles them early. They
  are always reported with the `settle: cycling` line (never a plain success), and the agent's backstop is
  `abx wait --text`. Undo: revert the #1 squash commit.
- Still open, same as main: a carousel plus a ticking clock (carousel-clock.html) never repeats a full text and its
  length swings, so it still times out (design row 9, review A3; follow-up #136). No new CDP
  method; the poll is still one isolated-world `Runtime.evaluate`.
- Test-change ruling (verifier, loop 3 round 1, #1): **accepted**. Rebasing the r1 tests commit (old 93c0a1a, now
  610b133) onto origin/main c7fe6a6 changed two lines of its `stealth-check/t_abx.py` hunk: the section comment
  `# 10b settle with a carousel` became `# 10a3 …`, and `check(ALL_CHECKS[43], …` became `check(ALL_CHECKS[66], …`,
  because main's `ALL_CHECKS` list grew to 66 entries and the carousel entry is appended at its end. The assertion
  (open < 4 s, click < 6 s, exit 0, no `settle: timeout`), its page (`stealth-check/www/carousel.html`, identical) and
  its name are unchanged, and the check ran and passed under its own name. Every line of the old branch's
  `abx/tests/test_settle.py` is still present; versus origin/main no test line is removed or changed; nothing in
  `abx/tests`, `t_abx.py` or `stealth-check/www` changed after the loop-3 tests commit 735c901. Evidence:
  `evidence/issues/1-settle-carousel/rH-verifier/tests-diff.txt`, `integration.txt`. Undo: revert the #1 squash commit.

## Snapshot "behind it" note only for modal dialogs (2026-12-04, #3 round 2)
- The note `--- (dialog open: the rest of the page is behind it) ---` is printed only when a hoisted dialog has AX
  `modal` = true (aria-modal, `showModal()`). Non-modal ones (`<dialog>.show()` chat boxes, closed off-canvas
  `role=dialog` drawers, cookie `alertdialog`s without aria-modal) are still listed first, without the note. Why: Chrome
  reports modal=false for those (`evidence/issues/3-snapshot-modal-first/r1-verifier/ax-props.txt`), and claiming the
  page is behind a closed drawer steers the agent to an off-screen button (r1-verifier V1). No new CDP method.
- Test ruling: `test_alertdialog_and_aria_modal_also_hoisted` (tests commit 5908782) asserted the note for
  modal=false fixtures, which encodes the defect. Its assertion changed from "note present" to "note present iff
  modal" (hoisting still asserted for all three); nothing removed. Orchestrator to confirm or reject this ruling.
- Cost accepted: a visually modal popup marked only `role=dialog` (no aria-modal) gets no note; it is still listed first.

## Snapshot lists only modal dialogs first (2026-12-04, #3 review fix wave 1)
- Only rendered nodes with AX `modal` = true (aria-modal, `showModal()`) are moved to the top; non-modal
  `dialog`/`alertdialog` nodes stay in DOM order, keeping their role line. The note prints whenever something was moved.
  Supersedes the round-2 entry above ("non-modal ones are still listed first"). Why: a closed off-canvas drawer is
  `role=dialog`, modal=false; moved to the top, its links used up the default cap and cut off all 160 page buttons
  (`evidence/issues/3-snapshot-modal-first/r1-review/drawer-budget.txt`; after the fix 160 of 160,
  `rf1-coder/drawer-budget.txt`). No new CDP method.
- This narrows the issue's literal "dialog/alertdialog" wording (review R1): the orchestrator rules.
- Cost accepted: a visually modal popup marked only `role=dialog` (no aria-modal), last in a long DOM, can still be
  cut off by the cap, as before #3. Tests: `test_alertdialog_and_aria_modal_also_hoisted` and
  `test_non_modal_dialog_hoisted_without_behind_note` asserted hoisting of modal=false dialogs (the R1 defect); replaced
  by `test_aria_modal_hoisted_whatever_its_role`, `test_non_modal_dialog_stays_in_page_order` (asserts DOM order, role
  line, no note, for dialog and alertdialog) and the new `test_closed_drawer_does_not_spend_the_cap`.

## Snapshot: the moved modal block gets at most half the cap (2026-12-04, #3 review fix wave 2)
- The block of AX-modal nodes listed first is cut to whole lines within `max_chars // 2` (with its own `… truncated`
  line before the note); the page gets the rest. Why: Chrome sets AX `modal` from a static `aria-modal=true`, so a
  closed off-canvas drawer hidden only by a CSS transform is moved up too; its 150 links cut the page to 46 of 80
  buttons at the default cap (`evidence/issues/3-snapshot-modal-first/r2-review/counts.txt`, review R3). After the fix:
  80 of 80 (`rf2-coder/counts.txt`). No new CDP method; abx cannot tell such a drawer from an open modal without an
  extra geometry call per modal node, which was not added.
- Cost accepted: such a drawer still gets the false `--- (dialog open: the rest of the page is behind it) ---` note and
  up to half the cap. SKILL.md tells the agent to check with `abx screenshot` when the note looks wrong. A real modal
  longer than half the cap has its tail cut (its close button may need `--max`). Test:
  `test_modal_block_leaves_half_the_cap_to_the_page`.

## Snapshot: move a modal up only when it is on screen; no half-cap (2026-12-04, #3 loop 3, folds in #40)
- Supersedes the fix-wave-2 entry above. `abx snapshot` measures each rendered AX-modal node with
  `DOM.getContentQuads` (already on the allowlist, used by every click; called only when the page has a modal node) and
  `Page.getLayoutMetrics`, and moves a modal to the top only when its box overlaps the viewport. The moved block is no
  longer cut at half the cap; only the whole output is capped. Why: the half-cap cut a long real modal on a page that
  fit the cap (Close button lost, `evidence/issues/3-snapshot-modal-first/r3-review/half-cap-under-cap.txt`, R3-1), and
  a closed aria-modal drawer earlier in the DOM still crowded the real modal out of the moved block (#40,
  `r3-review/two-modals.txt`). A closed drawer hidden by a transform sits off screen, so it now stays in the page with
  no note and does not spend the cap ahead of it. No new CDP method; the measurement is browser-side geometry, nothing
  runs in the page. Evidence: `evidence/issues/3-snapshot-modal-first/c2-coder/`.
- Cost accepted: a closed modal hidden another way while staying on screen (only `opacity:0`, #39, closed as part of
  the heuristic family) is still moved up with the note; SKILL.md no longer mentions the half-cap. A modal whose box
  is off screen because the page is scrolled (an absolutely positioned modal) stays in DOM order, as before #3.
- Fix wave rf4 (V4-1): a modal stays in page order only when its box has area and lies wholly outside the viewport;
  a zero-area box counts as on screen. Why: Headless UI's aria-modal element is a relative wrapper whose children are
  `position:fixed`, so its own box is (16, 3080, 1153, 0) at the end of a long page while its panel is on screen
  (`r4-verifier/headless-diag.txt`); it was left at the end and its Close button cut at `--max 2000`. After the fix it
  is listed on line 3 (`rf4-coder/regression.txt`). Undo: restore the `w > 0 and h > 0 and …` test in `Tab.on_screen`.
- Review fix wave rvf1 (V5-1 / RV-2): rf4 counted every zero-area box as on screen, so a CLOSED drawer in the same
  Headless shape (zero-area wrapper, fixed panel moved off screen) was moved up with a false "dialog open" note where
  main kept it in page order (`r5-verifier/regression.txt`, headlessclosed rows). Now a zero-area modal is judged by
  its first descendant (AX tree order, ignored nodes included) whose box has area; with no such descendant it still
  counts as on screen. `modal_ids` returns `{modal id: descendant ids}` for this. Same CDP method
  (`DOM.getContentQuads`), a few more calls only for a zero-area modal. Evidence: `rvf1-coder/regression.txt`
  (headlessclosed now as main; the other pages unchanged), integration `ALL_CHECKS[71]` on
  `stealth-check/www/headlessmodal.html`. Undo: drop the descendant loop in `Tab.on_screen`.
- Rebase onto origin/main 7ef6733: main rewrote `format_snapshot` (#105 values/states, #107 `--find`), so the four
  code commits of the old branch (fca13d0) were ported as one commit on top of the rebased tests commit instead of
  replayed one by one. `--find` filters the moved block and the page together and keeps the note only when a moved
  line survives the filter. The t_abx.py check became `ALL_CHECKS[69]` (main's indexed-name convention).
- Test change, **verifier to rule**: `test_modal_block_leaves_half_the_cap_to_the_page` (fix wave 2, 799358d) asserted
  the half-cap cut that this round removes; replaced by `test_off_screen_modal_stays_in_page_order` (same drawer, now
  measured off screen: not moved, no note, 100 of 100 page buttons). Added: `test_long_modal_on_short_page_is_not_cut`
  (R3-1), `test_open_modal_first_when_closed_modal_drawer_comes_earlier` (#40),
  `test_find_keeps_the_moved_block_and_note`, `test_tab_on_screen_keeps_boxes_that_overlap_the_viewport`,
  `test_cli_snapshot_moves_only_modals_on_screen`; integration `ALL_CHECKS[70]` on `stealth-check/www/drawermodal.html`.
  Undo: revert the #3 squash commit.

## Test-change rulings for #3 (2026-12-04, loop 3 round 4 verifier)
Ruled by the round-4 verifier (not the coder), against the rebased tests commit 90aa81f. Versus origin/main no test
line is removed or changed (`evidence/issues/3-snapshot-modal-first/r4-verifier/tests-diff.txt`).
- `test_alertdialog_and_aria_modal_also_hoisted` (tests commit 5908782 / 90aa81f), removed in the port of review fix
  wave 1: **accepted**. It asserted that modal=false `dialog`/`alertdialog` nodes are moved up with the note, which is
  the r1-review R1 defect (a closed drawer used up the cap). Its modal=true case lives on in
  `test_aria_modal_hoisted_whatever_its_role`; the modal=false cases are now asserted the other way round in
  `test_non_modal_dialog_stays_in_page_order`.
- `t_abx.py` check `"snapshot: open dialog listed first, survives --max 2000"`: the rebased tests commit moved the
  literal name into `ALL_CHECKS` and calls `check(ALL_CHECKS[69], …)` (main's convention since the old branch was cut).
  Same name, same assertion: **accepted** (patch-vs-patch diff in `r4-verifier/tests-diff.txt`).
- `test_modal_block_leaves_half_the_cap_to_the_page` (old-branch fix wave 2, 799358d; never in the rebased branch):
  **accepted** as replaced by `test_off_screen_modal_stays_in_page_order`. It asserted the half-cap cut that review
  R3-1 showed loses a fitting modal's Close button; the same drawer fixture is now asserted not moved, no note, all 100
  page buttons listed. R3-1 itself is covered by `test_long_modal_on_short_page_is_not_cut`.
Undo: revert the #3 squash commit.

## Gatekeeper for #3: merged at the loop cap with nits deferred to #138 (2026-12-04, burn-down loop 3)
- The last verifier (`rvf1-verifier`) and the last reviewer (`r2-review2`, who read the final rebased diff) both gate
  `pass`, with no blocking or should-fix finding and no failed check (`evidence/issues/3-snapshot-modal-first/gates.txt`).
  The loop cap was reached, so the open nits RR2-1, RR2-2, RR2-3, RV-3 and RV-4 and the not-exercised integration
  focus checks (screen locked, `rvf1-verifier/screen-state-integration.txt`) are deferred to the single follow-up
  issue #138 instead of another fix wave. The diff does not touch chrome.py or the launch/focus code.
- The PR also closes #40 (a closed aria-modal drawer earlier in the DOM crowded out the real modal). The loop-3
  design folds it in (entry above), and integration `ALL_CHECKS[70]` on `stealth-check/www/drawermodal.html` proves
  it at `--max 12000` and `4000` (`rvf1-verifier/integration.txt` lines 53-54).
- The two issues proposed by the round-4 and round-5 verifiers (a zero-height Headless UI modal not listed first; a
  closed zero-area drawer listed first) were not filed. Fix waves rf4 and rvf1 fixed both on this branch
  (`rvf1-verifier/regression.txt`, `ALL_CHECKS[71]`).
Undo: revert the #3 squash commit; reopen #40 if needed.

## Native `<select>`: click, type-ahead, click (2026-12-04, #6)
- `abx select <ref> "<option>"` picks an option like a keyboard user: click the select, type the option's text until
  type-ahead selects it, click again to close the menu. No new CDP method (`Input.dispatchMouseEvent`,
  `Input.dispatchKeyEvent`, `Runtime.callFunctionOn` reads, `Accessibility.getFullAXTree` for `expanded`); no script
  sets the value (C16). Why [spike `evidence/issues/6-native-select/r1-coder/spike.txt`, screen locked]: on macOS a
  click (also on the `<label>`) opens the native menu (`expanded: true`); CDP `Escape`/`Enter`/`ArrowDown` neither
  close it nor move the selection, but typed letters select by type-ahead with trusted `input`+`change`, and a second
  click closes it. Pure keyboard focus (Tab from a starting point) was rejected: no reliable starting point.
- Not exercised with the screen unlocked (the real NSMenu visible): whether the menu shows over another app or brings
  the agent Chrome forward, and whether the second click still closes it. Possible tells recorded as C17.
- r2 (verifier r1 V1): Chrome's type-ahead (Blink `TypeAhead`) treats a lone character, or the same character typed
  again, as "next option after the selected one starting with it", so typing the label `11` stops at `10`, and `2`
  with `10` selected lands on `20`. When typing the label does not reach the option, `abx select` waits 1.2–1.6 s
  (Chrome forgets typed text after 1 s) and presses the first character again, at most once per option starting with
  it. Evidence: `evidence/issues/6-native-select/r2-coder/repro-before.txt`, `after.txt`; unit `ChromeTab` model.
- Test change proposed by the r2 coder, for the orchestrator to rule on (verifier r2 V5):
  `test_select_unreachable_by_typing_fails_and_closes_menu` asserted `typed == "Z"`. Its fake type-ahead never cycles, which real Chrome does (`Z` again moves Zug → Zürich, now covered by
  `test_select_shared_ascii_prefix_reached_on_chrome_type_ahead`), so the fallback's extra `Z` presses are correct
  behaviour. The assertion is now `set(typed) == {"Z"} and len(typed) <= 3` (r3 adds the bound: one `Z`, then one
  more per option starting with it): still only the US-keyboard part of the label is typed.
- r3 (verifier r2 V3, V6): an option counts as unavailable when it matches `:disabled` (`option.disabled` is false
  inside `<optgroup disabled>`, so Mars was accepted, never reached, and a trusted change fired on the way) or is
  `hidden` (choosing an option nobody sees is a honeypot risk, like the hidden links abx refuses); both are refused
  before any input. (V4) A `CDPError` while typing means an option passed on the way ran a change handler that
  navigated (jump menu) or replaced the select: reported as `the page changed while selecting (now <url>)`. The
  navigation itself is the known cost of type-ahead (C17). Evidence: `evidence/issues/6-native-select/r3-coder/`.
- Loop 3 (fresh coder, verifier r3 V7, V8; nits V9, V10): `SELECTED_JS` now takes the wanted index and answers null
  for a select that is no longer in the document and did not reach it, so a change handler that re-renders the select
  (V7) stops `abx select` before the next key (`error: the page replaced the dropdown while selecting`) instead of
  typing the rest into `<body>`. A jump menu whose *wanted* option navigates (V8) is reported as `selected:` when
  nothing else was seen selected before and the keys sent can select only that option (`page.type_ahead_target`:
  the one option other than the starting one whose label starts with one of the keys). Conservative on purpose: once
  a read shows another option selected, a later navigation may be that option's handler, so it stays an error.
  Assumption: the navigation came from the select's change handler (a page that navigates on a keydown alone would
  be reported as selected). Also refused before any input: options hidden by CSS (`display:none`, V9), and a select
  in `<fieldset disabled>` now says `cannot select (disabled)` (V10). Evidence: `evidence/issues/6-native-select/c2-coder/`.
- Loop 3 rebase onto main: main's TELLS.md used C15 for non-ASCII typing (#10), so this PR's select tells are now C16
  (no script value setting) and C17 (side effects); the `select:` integration checks moved to `ALL_CHECKS[72..74]`.
  `click_ref` passes main's `text=` flag through as a keyword so the select tests' fake tab is unchanged.
- Verifier r4 ruling on the test changes (the only removed/changed test lines since the tests commit `3648171`,
  per `git diff 3648171 HEAD -- abx/tests stealth-check/t_abx.py`, saved as
  `evidence/issues/6-native-select/r4-verifier/tests-diff.txt`): (1) `run_select` patches `asyncio.sleep` with the
  `ChromeTab` model's own clock for `ChromeTab` and keeps `no_sleep` for every other fake tab: **accepted**, the old
  tabs behave exactly as before and the model needs time to forget typed text (Chrome's 1 s reset). (2) V5,
  `test_select_unreachable_by_typing_fails_and_closes_menu`: `tab.typed == "Z"` became
  `set(tab.typed) == {"Z"} and len(tab.typed) <= 3`: **accepted**, it still asserts that only the US-keyboard part of
  the label is typed and bounds the fallback at one press per option starting with it (Zug, Zürich: 1 + 2); the
  error, the closed menu and the two clicks are still asserted on the next line. Real Chrome cycles on a repeated
  key, which the old exact assertion forbade. The loop-3 tests commit `55daadf` only adds lines (73), and the fix
  commit `42508cc` touches no test. Undo: restore the two lines from `3648171`.
- Fix wave rf4 (fresh coder, verifier r4 V12, blocking): the loop-3 V8 inference printed `selected: "<option>"` after
  any read that failed once the page navigated, though it never saw a change; a select whose keydown handler swallows
  the key and navigates got `selected: "Canada"` with nothing selected (`r4-verifier/verify-branch.txt`, edge4 #hot).
  Now that case prints `not read back: the page changed after typing "<keys>", which can select only "<option>"
  here; snapshot to check` (exit 0, with the new page's `url=`), so abx never claims a selection it did not read.
  The C2-1 assumption is dropped. Test change for the r5 verifier to rule (coder may not rule): in
  `test_select_jump_menu_whose_wanted_option_navigates_reports_selected` the assertion
  `'selected: "Canada"' in lines` became `NOT_READ_BACK in lines`: the fake's jump menu (first read raises) is exactly
  V12's shape at the unit level, so the old line asserts the defect. New test
  `test_select_unreadable_after_navigation_never_claims_selected`. Undo: revert the rf4 commits. Evidence:
  `evidence/issues/6-native-select/rf4-coder/` (`repro-before.txt`, `repro-after.txt`, `red.txt`, `pytest.txt`).
- Verifier r5 ruling (#6, fix wave rf4 `6245256` + `a3c3d37`): the one changed test line,
  `assert err is None and 'selected: "Canada"' in lines` -> `assert err is None and NOT_READ_BACK in lines` in
  `test_select_jump_menu_whose_wanted_option_navigates_reports_selected`, is **accepted**. That line was added in the
  loop-3 tests commit `55daadf` (not the `3648171` baseline) and asserted exactly the V12 defect: its fake's first read
  raises, which abx cannot tell apart from a keydown that navigated with nothing selected (reproduced on a real page,
  `r4-verifier/verify-branch.txt` edge4 #hot). The replacement is not weaker: it still asserts exit-success, the single
  `C` key and the closed menu, and it now pins the honest `not read back:` line; the new test
  `test_select_unreadable_after_navigation_never_claims_selected` forbids `selected:` on that path. Both are red on the
  pre-fix `cli.py` (`r5-verifier/red-check.txt`). Since `3648171` the only other removed test lines are the two ruled
  in the r4 ruling above (`r5-verifier/tests-diff.txt`). Undo: restore the line from `55daadf` and revert `a3c3d37`.
- Gatekeeper (#6, burn-down loop 3): merged PR 48. The last verifier (rvf1) and last reviewer (r2) gate pass, with no
  blocking finding, no should-fix and no failed check. The r2 reviewer nits (RV2-1, RV2-2, RV2-4, RV2-5) and the r4
  verifier's follow-up defect (jump menu where the wanted option shares a first letter: chosen, but reported as
  `page changed`, exit 1) are deferred to #139. RV2-3 (stale REPORT.md) is fixed by the new report. The focus checks
  were not exercised (screen locked); the diff does not touch launch or focus code. Evidence:
  `evidence/issues/6-native-select/REPORT.md`, `gates.txt`, `rebased-tests.txt`. Undo: revert the squash commit.

## Test-change ruling for #81: t_abx.py reports NOT-EXERCISED (2026-12-04, burn-down loop 3, verifier r1)

Ruled by the r1 verifier (not the coder), against the rebased tests commit `ab2a195` (was `c05f23d`). The only
removed or changed test lines since then are in the integration harness `stealth-check/t_abx.py` (commit `8eb25fc`,
was `63215b3`); `abx/tests/` only gained `test_it_status.py` (`r1-verifier/tests-diff.txt`). **Accepted**, all seven:
- `check()`: the comment and `ok, detail = False, f"NOT EXERCISED: …"` + `status = PASS/FAIL/INFO` became a
  `NOT-EXERCISED` status with the same predicate (gating, frontmost=`com.apple.loginwindow`, name `focus:…` or
  containing `frontmost`), still `ok=False`. This is the change #81 asks for, not a weakening: the check is never a
  pass, non-focus checks and unlocked runs are unchanged, and a real FAIL still exits 1.
- `run_checks()`'s `return 0 if all(st != "FAIL" …) else 1` became `return exit_code(RESULTS)`: the same rule, moved
  into a function the tests can call.
- The three SUMMARY lines in `__main__` became `print(summary(RESULTS, rc))`, which prints the same counts plus
  `N not exercised`.
Proof on local pages, screen locked: main `95cf648` ends `SUMMARY: 74 PASS, 3 FAIL, 92 INFO; exit 1`
(`r1-verifier/main-integration.txt`), the branch ends `SUMMARY: 74 PASS, 0 FAIL, 3 not exercised, 92 INFO; exit 0`
(`integration.txt`), with the same check names and the same three checks converted. The branch with one forced real
failure ends `73 PASS, 1 FAIL, 3 not exercised; exit 1` (`real-fail-integration.txt`, `real-fail-mutation.diff`).
Evidence: `evidence/issues/81-not-exercised-status/r1-verifier/`. Undo: revert `8eb25fc` and `ab2a195`.

## #81 merged with the focus checks not exercised; nits deferred to #142 (2026-12-04, burn-down loop 3, gatekeeper)

PR #84 merged under the merge rule. Every verdict passes (`r1-gatekeeper2/gates.txt`), the test change is ruled
above, and the rebased unit suite passes with 344 (`r1-gatekeeper2/rebased-tests.txt`). The screen was locked, so the
3 focus checks and the unlocked end-to-end run are not-exercised. This diff touches only the harness (`t_abx.py`),
not launch or focus code. The open nits (V81-1/R1, RV2-2, R2) are deferred to #142, and the pre-existing V81-2 is
filed as #141. Evidence: `evidence/issues/81-not-exercised-status/REPORT.md`. Undo: revert the squash commit.

## #64 test-change ruling: `t_abx.py` scratch-base default (2026-12-04, burn-down loop 3, r1 verifier)

Ruled by the r1 verifier (not the coder), against the rebased tests commit `11c102b` (was `9649cf9`). `abx/tests/`
is unchanged since then; the only removed or changed lines are in the integration harness `stealth-check/t_abx.py`
(`r1-verifier/tests-diff.txt`). **Accepted**, both:
- `import tempfile` added to the import list (an addition, needed by the next line).
- The three-line `SCRATCH = Path(os.environ.get("ABX_IT_BASE", "/private/tmp/claude-501/<session>/scratchpad/abx-it"))`
  became `SCRATCH = Path(os.environ.get("ABX_IT_BASE", Path(tempfile.gettempdir()) / "abx-it"))`. This is the change
  #64 asks for, not a weakening: only where the throwaway profiles and transcripts live moves; no check, predicate,
  port or exit rule changes, and `ABX_IT_BASE` still overrides it.
Proof: both scripts' real `SCRATCH` statement resolves to `<gettempdir>/abx-it` on the branch and to the session
scratchpad on main, and the override wins on both (`r1-verifier/proof-default.txt`); `t_profiles.py` run end to end
with `ABX_IT_BASE` unset passes 16/16 with its Chromes under `$TMPDIR/abx-it` on the branch, and 16/16 under the
session scratchpad on main (`it-profiles-branch.txt`, `it-profiles-main.txt`). Evidence:
`evidence/issues/64-portable-it-base/r1-verifier/`. Undo: revert the #64 squash commit.

## #64 gatekeeper: merged with nits deferred to #143 (2026-12-04, burn-down loop 3)

PR #99 merged with only `nit` findings open (no `blocking`, no failed check; last verifier and last reviewer gates
`pass`, `r2-gatekeeper/gates.txt`). Deferred to #143: RV2 (empty `ABX_IT_BASE` resolves to `.`, pre-existing) and RV3
(DESIGN-abx.md column alignment). V64-1/RV4 (stale PR body and REPORT.md) fixed by the gatekeeper's rewrite of both.
`stealth-check/t_abx.py` itself was not run on the final code (not lane A; screen locked, `r2-gatekeeper/screen-state.txt`);
its only change is the `SCRATCH` default, proven by `r1-verifier/proof-default.txt` and `review2/proof-import.txt`, and
the same default ran end to end in `t_profiles.py` (16/16, `r1-verifier/it-profiles-branch.txt`). Evidence:
`evidence/issues/64-portable-it-base/`. Undo: revert the #64 squash commit.

## #106: `back` closes an adopted tab and returns to its opener; `Target.closeTarget` allowlisted (2026-12-04, burn-down loop 3, r1 coder)

> Superseded in rf1: the close uses `Page.close` (runs `beforeunload`); `Target.closeTarget` is on the NEVER list. See "#106 rf1 coder" below.

- **What.** `abx back` in a tab with no previous page, whose `openerId` (`Target.getTargets`) is still an open page,
  closes that tab with `Target.closeTarget` (browser connection) and continues in the opener: `closed tab: <url>`,
  then `url=`/`title=` of the opener. Anything else (history left → navigate back as before; the agent's own window,
  which has no opener; an opener that is gone) is unchanged, and nothing is closed.
- **Why `back` and not a new `abx close`.** The issue offered both. `back` already fails exactly where a person would
  press Cmd+W, the agent already reaches for it to "go back to the results", and no new command or flag is needed.
  Conservative choice taken without the user; an explicit `close` can be added later if a case needs closing a tab
  that still has history.
- **New CDP method (stealth decision).** `Target.closeTarget` is browser-side, enables no domain and runs nothing in
  any page; the closed page sees what a person's close makes it see. Tell review: TELLS.md B11. Residuals: Chrome
  chooses which tab to show after the close and abx cannot bring the opener forward without a forbidden method
  (`Target.activateTarget`, `Page.bringToFront`). If Chrome shows another tab (one the opener opened earlier), the
  next act goes to the opener under focus emulation while it is not the shown tab (the B6 class). A
  `visibilityState` check was tried in r1 and dropped: it reports focus emulation and window occlusion, not the shown
  tab, and failed the correct path on a locked screen (`r1-coder/spike-visibility-NOTE.md`). This changed the
  committed test `test_opener_left_hidden_after_the_close_is_an_error_not_ok` into
  `test_opener_reported_hidden_after_the_close_still_continues_there`: **needs the r1 verifier's ruling**.
  `beforeunload` on the closed page is [UNTESTED].
- **Not paced.** Closing a tab sends nothing to the site; the frontmost app is recorded and restored around the close.
- Evidence: `evidence/issues/106-close-tab-opener/r1-coder/`. Undo: revert the #106 squash commit (removes the
  method from `cli.py` and the allowlist together).

### #106 r1 verifier ruling on the changed test (2026-12-05)

- **Ruled: accepted.** `abx/tests/test_back_close.py`: `test_opener_left_hidden_after_the_close_is_an_error_not_ok`
  (tests commit `007b520`) became `test_opener_reported_hidden_after_the_close_still_continues_there`, its
  `line1.startswith("error:") and "hidden" in line1` assertion became `line1 == "ok"`, plus an added `url=` assertion
  (`r1-verifier/tests-diff.txt`). The test it replaces pinned a check whose signal is unsound: the coder's spike
  (`r1-coder/spike-visibility.txt`) shows the opener reads `visible` while focus emulation is attached and `hidden` from
  a fresh connection on an occluded window, so the check failed the correct path twice
  (`r1-coder/integration-try1-visibility-timeout.txt`, `integration-try2-visibility-5s.txt`). This is a design change,
  not a weakened stealth claim: the residual it targeted (Chrome showing a tab other than the opener) stays recorded in
  TELLS B11 as the B6 class. The guarantee the old test also held — state never left on the closed tab — is kept by
  the new test's last assertion. Evidence: `evidence/issues/106-close-tab-opener/r1-verifier/`. Undo: restore the
  old test from `007b520` (and the check it needs).

### #106 rf1 coder: `Page.close` replaces `Target.closeTarget` (V106-1) (2026-12-05)

- **What.** The r1 verifier showed `Target.closeTarget` closes a tab with `pagehide` but no `beforeunload`
  (`r1-verifier/repro-branch.txt` S3), a sequence a person's close never makes, and that it silently discards a page
  that asks "Leave site?". Reproduced again on `a62926b` (`rf1-coder/repro-before.txt`: `events=['lg-pagehide']` with
  and without user activation, `back` exit 0 both times). `back` now sends `Page.close` on the tab's own session
  (documented to run `beforeunload` hooks) and waits up to 2 s for the target to leave `Target.getTargets`. Gone → as
  before. Still open (Chrome shows "Leave site?") → exit 3, `error: this tab asks before leaving ("Leave site?") — ask
  the user …`, the agent stays on that tab, no error screenshot (the page cannot answer while the dialog is up; it
  would cost 15 s per CDP timeout, `rf1-coder/repro-after.txt` 2.3 s vs 17.3 s before skipping it: `Fail(shot=False)`).
- **Allowlist.** `Page.close` added; `Target.closeTarget` removed and added to the test's NEVER list, so the
  beforeunload-skipping close cannot come back unnoticed. Tell review: TELLS B11 (rewritten).
- **Why not switch to the opener on the dialog path.** The verifier's suggestion was not to; the page asked the user,
  so the choice is theirs. Residual, recorded without the user: if they choose "Leave", the agent's tab is gone and its
  next command opens a fresh agent window (existing `attach` behaviour) instead of returning to the opener; "Stay"
  leaves the agent on the page it was on.
- **Test changes needing the rf1 verifier's ruling.** `abx/tests/test_back_close.py`: `FakeCDP` now closes on
  `Page.close` (by session) instead of `Target.closeTarget` (by params), with an added `guarded` set; four assertions
  `cdp.sent("Target.closeTarget") …` became `cdp.sent("Page.close") …` (same meaning: the close was or was not sent,
  now on the tab's session `S-B` instead of the browser connection). `abx/tests/test_allowlist.py`: the branch-added
  `ALLOW` line `"Target.closeTarget"` became `"Page.close"`; `NEVER` gained `"Target.closeTarget"`. Added only: unit
  `test_tab_kept_open_by_leave_site_is_handed_to_the_user_not_reported_closed`; t_abx.py checks 77/78
  (`check_leave_guard`, own agent and ABX_HOME, run after the action-log check) and pages `stealth-check/www/tabs.html`,
  `leaveguard.html` (results kept in localStorage, not POSTed: the probe-wide checks read every probe-log row as a probe
  row, `rf1-coder/integration-try1-probe-log-rows.txt`). The new checks fail on the pre-fix `cli.py`
  (`rf1-coder/integration-prefix.txt`) and pass on the fix (`rf1-coder/integration.txt`).
- Evidence: `evidence/issues/106-close-tab-opener/rf1-coder/`. Undo: revert the rf1 commit (restores
  `Target.closeTarget` and its finding).

### #106 r2 verifier ruling on the rf1 test changes (2026-12-05)

- **Ruled: accepted.** Fix-wave tests diff `a62926b..79b3835` (`r2-verifier/tests-diff-fixwave.txt`):
  `abx/tests/test_back_close.py` `FakeCDP` closes a page on `Page.close` by session instead of on
  `Target.closeTarget` by params (plus an added `guarded` set), and four assertions moved from
  `cdp.sent("Target.closeTarget")` to `cdp.sent("Page.close")`. Same meaning (the close was, or was not, sent); the
  positive ones are stricter, pinning the tab's own session `S-B`. The negative ones would be vacuous if left on the
  old method, and a stray `Target.closeTarget` is now caught by `test_allowlist.py` NEVER, which gained it (the
  `NEVER` line changed only to append it). The branch-added `ALLOW` line `Target.closeTarget` became `Page.close`:
  the method swap V106-1 asked for. Chrome's own protocol describes `Page.close` as "Tries to close page, running its
  beforeunload hooks, if any" and `Target.closeTarget` with no such clause (`r2-verifier/protocol-close-methods.txt`,
  Chrome 158); the leave-guard reproduction shows `beforeunload` then `pagehide` on the branch
  (`r2-verifier/repro-leaveguard-branch.txt`). No assertion was dropped or loosened. Evidence:
  `evidence/issues/106-close-tab-opener/r2-verifier/`. Undo: restore the test lines from `a62926b` together with
  `Target.closeTarget` in `cli.py`.

### #106 gatekeeper: merge with nits deferred to #146 (2026-12-05)

- **What.** Merged under the merge rule before the loop cap: last verifier (`r2-verifier`) and last reviewer
  (`r1-review`) gates `pass`, no blocking finding or failed check, every changed test line ruled above
  (`r2-gatekeeper/gates.txt`). The open non-blocking items were deferred, not fixed in a fix wave: the verifier's
  "Leave" / slow-close hand-off gap and coder nit C106-rf1-1, reviewer nits R106-1 (history read before the pacer
  wait) and R106-2 (leftover visibility scaffolding in `test_back_close.py`), all in #146. Nits do not require a fix
  wave; the hand-off gap is an enhancement beyond the issue's Done-when. R106-3 (stale heading above) was fixed by
  the gatekeeper with the pointer line, a doc-only change.
- **Not exercised.** The focus/frontmost checks of `t_abx.py`: the screen was locked in every integration run
  (`r2-verifier/screen-state-it.txt`, `r2-gatekeeper/screen-state.txt`). The diff adds a `frontmost()`/
  `restore_front()` pair in `close_to_opener`, so this PR touches focus code and belongs on the end-of-run
  `needs-user` list. Also filed: #145 (`back` in the agent window lands on about:blank, pre-existing).
- Evidence: `evidence/issues/106-close-tab-opener/r2-gatekeeper/`. Undo: revert the #106 squash commit.

## `abx hover <eN>` reuses the click path (2026-12-04, #7)
- `hover` = `click_node` without the press: same guards (hidden / covered / off-screen refused), same wheel-scroll and
  Bezier path, pointer left inside the element and saved. No new CDP method (only `mouseMoved`), so no new tell; the
  probe log shows no mousedown during `hover` (`evidence/issues/7-hover/r1-coder/integration.txt`).
- Refs only, no `hover x,y`: nothing needs it yet. Refusals keep the click wording (`not clickable (…)`) rather than a
  second vocabulary. After the move, settle (as click) so a menu that renders late is in the next snapshot.

## Test-change ruling for #7, r3 (2026-12-04, gatekeeper, loop 2)
- `git diff 699715e HEAD -- abx/tests stealth-check/t_abx.py` has one removed line: the import in
  `abx/tests/test_hover.py` went from `STYLE_JS, NotClickable, Tab` to `COVER_JS, STYLE_JS, NotClickable, Tab`
  (`evidence/issues/7-hover/r3-verifier/tests-diff.txt`). **Accepted**: it only adds a name the new r3 test needs; no
  assertion, test or fixture was removed or loosened. Undo: drop `COVER_JS` with the r3 test.
- Not ruled here: the r3 test's `press=False` case expects `covered by p`. The R3V1 fix (hover keeps only the
  "still rendered" check) would change that expectation. That change must be ruled by the verifier of the round that
  makes it.
- #7 left open as a draft at the loop cap; see `evidence/issues/7-hover/POSTMORTEM.md`.

## #7 carry-over, burn-down loop 3, coder c2 (2026-12-05)
- Rebase onto main 1e7ef28: main had rewritten the same click path (`on_ref`, `text=`, `BLOCKED_JS`) in several PRs,
  so the eight post-tests commits were squashed into one (837e46a) and replayed after the rebased tests commit
  (a35b797); the original SHAs (c8f5a9a..edaadaf) stay cited in the evidence. The four hover integration checks moved
  to `ALL_CHECKS[79..82]`. Undo: the old branch head is edaadaf in the PR's force-push history.
- R3V1 fix: after the pointer move, `click` re-runs the hit test (R2V1) but `hover` only re-checks that the element is
  still rendered (`STYLE_JS`), because what a hover reveals may cover the element. No new CDP method.
- Test change for the verifier to rule: the r3 test `test_click_and_hover_refuse_when_target_gone_after_move[press]`
  (added in r3, after the tests commit) asserted `covered by p` for `press=False`, which is the R3V1 defect. It now
  covers `click` only (`test_click_refuses_when_target_gone_after_move`); two hover tests were added
  (`test_hover_ok_when_what_it_reveals_covers_the_element`, `test_hover_refuses_when_element_hidden_after_move`).
  Diff: `evidence/issues/7-hover/c2-coder/tests-diff-vs-r3.txt`. Pending the c2 verifier's ruling.
- **Ruling (r4 verifier, 2026-12-05): accepted.** The removed lines are the r3 parametrized test
  `test_click_and_hover_refuse_when_target_gone_after_move[True/False]` (added in r3, after the tests commit a35b797).
  Its `press=True` case survives unchanged in substance as `test_click_refuses_when_target_gone_after_move` (same
  fixture, same `covered by p` assertion, same moves-only check). Its `press=False` case asserted the R3V1 defect
  (hover failing when what it reveals covers the element; reproduced 4/4 in `r3-verifier/overlay-head.txt`), so
  keeping it would have pinned a bug; the R2V1 intent for hover (a menu that closed on the way is an error) is kept
  by the new `test_hover_refuses_when_element_hidden_after_move`, red before the fix (`c2-coder/red.txt`). No
  assertion was weakened for `click`; the tests-commit tests are untouched apart from the import line already ruled.
  Evidence: `evidence/issues/7-hover/r4-verifier/tests-diff.txt`, `r4-verifier/e2e-head.txt`. Undo: restore the
  r3 test from 837e46a.

## #7 gatekeeper, burn-down loop 3 (2026-12-05)
- Merged under the merge rule: last verifier (r4) and reviewer (r1-review, read 486cb05; later commits add evidence
  only) gates pass, no blocking finding or failed check, `rebased-tests.txt` 361 passed on macOS, `REPORT.md` proves
  the Done-when. Loop cap not reached.
- Reviewer nits R1-1 (ref_arg repeats the `e(\d+)` regex), R1-2 (two `press` branches in click_node) and R1-3 (thin
  hover_node wrapper) were left as they are: nits, no behaviour change, and R1-3 is pinned by the tests commit. No
  follow-up issue for them. Undo: apply the reviewer's suggested edits (`evidence/issues/7-hover/r1-review/verdict.json`).
- R4V1 (nit, out of scope: click on a link covered by its own hover overlay is always refused) filed as #147.
- `POSTMORTEM.md` from loop 2 is kept as history; its open item R3V1 was fixed in 783f1bf.
- Focus checks not exercised (screen locked); #7 adds a caller of `act` but does not change `chrome.py` or
  `restore_front`. Evidence: `evidence/issues/7-hover/gates.txt`, `rebased-tests.txt`.

## Iframes: snapshot and act inside frames (2026-12-04, #9)
- New CDP method `DOM.describeNode` (read-only: an `<iframe>` element's `frameId`; the AX `Iframe` node does not carry
  it). Not page-visible; recorded as TELLS B13. Rejected: `Page.getFrameTree` + `DOM.getFrameOwner` (two methods, and
  the frame tree omits out-of-process frames anyway); `Target.setAutoAttach` (the issue's suggestion) — not needed,
  because `Target.getTargets` already lists out-of-process frames as `iframe` targets that `Target.attachToTarget`
  (allowlisted) attaches to; auto-attach with `waitForDebuggerOnStart` would pause new frames, a timing tell
  (spike `evidence/issues/9-iframes/r1-coder/spike-1.txt`).
- Refs into frames are `fKeN` (K = frame index in the snapshot): an out-of-process frame's backend node ids are
  numbered in its own renderer and collide with the main frame's. Main-frame refs stay `eN`, so nothing changes for
  pages without iframes. The action log now records refs as strings (`"e12"`, `"f2e5"`) instead of bare numbers.
- Captcha/vendor frames are skipped by URL before attaching (never read, never acted on); a visible vendor frame or a
  block-page title inside any listed frame gives exit 3 on `snapshot`. Acts check only the page, as before.
- Proof page: `frames.html` on 127.0.0.1 with the cross-site frame on `localhost` (same server and port): a different
  site, so Chrome isolates it in its own process — the case the issue's "two local ports" was after (ports alone are
  same-site and would stay in process).
- Evidence: `evidence/issues/9-iframes/r1-coder/` (spike-1/2, unit.txt, integration.txt).
- Transformed iframes (verifier r1 V1): a ref inside a frame whose `<iframe>`, or an element around it, is scaled,
  rotated, skewed or zoomed is refused with `not clickable (transformed iframe)` instead of mapping coordinates
  through the transform. Why: with `transform:scale(.5)` an out-of-process frame's click landed on a different
  element and abx said ok; mapping scale correctly would touch every coordinate path (box, clips, scroll container,
  hit test, nested frames) and rotations cannot be mapped by offset + scale at all, so refusal is the conservative
  option. Translate-only transforms (incl. `translateZ(0)` wrappers) still click. Undo: return the scale from
  `FRAME_BOX_JS` and multiply through `Tab.frame_box`/`box`/`clips`/`cover`. Evidence:
  `evidence/issues/9-iframes/rf1-coder/` (repro-before.txt, repro-after.txt, repro-extra.txt, red-transformed.txt).
- Rebase onto main 0895963 (loop 3, r3-verifier L3-V1/L3-V2; coder `rf3-coder`). Main had grown `hover`, `select`,
  `type` on element refs only (#66), modal-first snapshots, `--find` and field values. Merged so that (a) every
  command that takes a ref gets its Tab from `Run.ref_tab(ref)` (cached per command, so one attach per frame) and
  passes the Tab a plain backend id (`Ref.node`), so an `f`-ref can never reach the page's session; `hover` and
  `select` are supported in frames rather than refused, because both are `click_node` plus calls on that same
  Tab (`select`'s menu-open check reads the frame's own AX tree: `Tab.ax_tree`). (b) One coordinate convention:
  `Tab.click_node` works in the page's viewport, and `Tab.cover` converts to its local root's document coordinates
  itself (the page: + scroll, as main's `px + sx` did), including main's re-check after the pointer moves. (c)
  `BLOCKED_JS` (#42) also runs on each `<iframe>` up the chain, so a frame behind a parent's modal is refused like
  any element there. (d) `Ref` subclasses `int` so main's `ref == 12` contracts hold for page refs, and compares
  frame and node for frame refs; the snapshot state only gets `frames` when there are any (main's
  `{targetId, url}` contract). (e) `format_snapshot` moves only the page's modals first (frame node ids are the
  frame's own). Undo: revert the PR. Evidence: `evidence/issues/9-iframes/rf3-coder/` (unit.txt,
  red-naive-merge.txt, integration.txt).
- t_abx.py tests commit on the rebased branch (L3-V2, the r3-verifier's resolution): `check_frames()` runs before
  `check_wait_popup()` (which must stay the last page check) and its checks are `ALL_CHECKS[83..86]` (were 51..54,
  which main's caps/StaticText/back checks now use). Four `check(ALL_CHECKS[..])` lines change index only, assertions
  unchanged — awaiting the rebased round's verifier ruling. Evidence:
  `evidence/issues/9-iframes/r3-verifier/tests-commit-resolution.txt`, `rf3-coder/tests-diff.txt`.
- Test-change ruling (r4 verifier, rebased round, #9): ACCEPTED. Against the pushed tests commit 6e65194 the rebased
  tests commit c8b6623 changes exactly four `stealth-check/t_abx.py` lines, `check(ALL_CHECKS[51..54], …)` ->
  `ALL_CHECKS[83..86]`, index only, assertion expressions byte-identical; and against main it changes one comment line
  (`# 11c popup during wait` -> `# 11d …`, renumbered because `# 11c iframes` now sits before it; the check and its
  "last page check" rule are unchanged). Why it is right: main's ALL_CHECKS has 83 entries, so 51..54 would have
  reported the frames results under main's caps/back/hover names; 83..86 are exactly the four new "frames: …" names
  (ALL_CHECKS length 87), and `check_wait_popup()` stays the last page check. No test was weakened, skipped or
  removed; nothing changed after c8b6623 except 144 added lines in `abx/tests/test_frames.py`. Evidence:
  `evidence/issues/9-iframes/r4-verifier/tests-commit-interdiff.txt`, `r4-verifier/tests-diff.txt`,
  `r4-verifier/integration.txt` (frames checks reported under their own names). Undo: revert the PR.
- Merge (gatekeeper, loop 3, #9): PR #101 squash-merged with two review `nit`s open (R1-N1 DESIGN vendor-frame
  wording, R1-N2 private `_url` import) and the 3 `t_abx.py` focus/frontmost checks `not-exercised` (screen locked in
  every round-4 run). Why: last verifier (r4) and last reviewer (r1-review) gates pass with no `blocking` finding and no
  failed check; the reviewer read the final diff; the unit suite is green on the branch at origin/main 0895963
  (`rebased-tests.txt`, 384 passed); `REPORT.md` proves the Done-when. The nits and the unexercised focus checks are
  deferred to #148. Evidence: `evidence/issues/9-iframes/gates.txt`, `rebased-tests.txt`, `REPORT.md`.
  Undo: revert the squash commit.

## JS dialogs are answered by the act that opened them (2026-12-04, #11)
- **New CDP: `Page.enable` + `Page.handleJavaScriptDialog`** (and the `Page.javascriptDialogOpening` event), on act
  sessions only. Why [TESTED, Chrome 158, `evidence/issues/11-close-js-dialogs/r1-coder/spike*.txt`]:
  `Page.handleJavaScriptDialog` without `Page.enable` → `No dialog is showing`; `Page.enable` sent after the dialog
  opened times out (the renderer is blocked) and still cannot close it; a session that enabled Page *before* the
  dialog gets the event (type, message, default prompt) and can close it with either answer; closing that session
  unanswered leaves the dialog open. Possible tell: `Page.enable` itself (no page-visible effect known; probe
  `cdpNow`/`cdpEver` stay false) and an instant answer (TELLS B12).
- **Deviation from the issue text: no `abx dialog accept|dismiss` command.** abx connects per command, and a new
  process cannot close a dialog it did not see open (above). Instead every act command takes `--dialog accept|dismiss`
  (default `dismiss` = Cancel, the conservative answer: an OK may be a commit such as "Delete?"); the agent reads the
  `dialog: <type> "<text>" -> dismissed` line and repeats the act with `--dialog accept` if OK was wanted.
- abx waits `human.dialog_ms` (0.7–1.3 s + 30 ms/char of message, ≤ 4.3 s) before answering, since a page can time
  how long its `confirm()` blocked. Accepting a prompt sends its default text (what OK returns; CDP's bare accept
  returns ""). Custom prompt text is not supported.
- Unchanged: a dialog opened while no act runs (between commands, or during snapshot/text/screenshot/wait) still
  makes the next command time out → exit 3 hand-off.
- Tests commit note: the allowlist scan matches event names too, so `Page.javascriptDialogOpening` is in `ALLOW`; it
  was added by amending the (unpushed) tests commit after the first implementation run flagged it.
- **Bounded dialog pauses (2026-12-05, review R5 = verifier RV1, c2 coder).** `CDP.send` keeps not counting handler
  pauses against a call's timeout (R1), but never waits past twice the timeout (30 s for a default call). Why: with no
  bound, a page that re-opens a confirm as soon as it is answered (`while (!confirm(…))`, default dismiss) made
  `abx click` run forever (`r2-review/rv1-unit-repro.txt`, `rvf1-verifier/regression-E6.txt`). 2x is enough for the
  R1 case (4 long confirms, ~18 s: `rvf1-verifier/e2e-branch.txt` E5) and ends a re-asking page in exit 3 with the
  dialog lines collected. Cost: main hands off such a page after ~16 s, the branch after ~31 s (it answers and
  reports the dialogs meanwhile). Unit test `test_dialog_pauses_extend_a_call_at_most_to_twice_its_timeout`
  (red without the fix: `evidence/issues/11-close-js-dialogs/c2-coder/red.txt`). Undo: drop `hard` in `cdp.py`.
- **Rebase onto main 2d5b140 (c2 coder), for the verifier to rule on the test lines it touched:**
  (a) `stealth-check/www/dialog.html` now exists on main (#3, a modal page), so this issue's JS-dialog page is
  `stealth-check/www/jsdialog.html` (same content) and t_abx.py opens `/jsdialog.html`; (b) main added checks
  44–86, so this issue's five `dialog: …` checks are appended as `ALL_CHECKS[87..91]` (text unchanged); (c) main uses
  TELLS B11 for #106, so this issue's tell is **B12** (comment in `test_allowlist.py` updated to match);
  (d) `test_site_notes.py`'s FakeCDP (#109, from main) allowed only `Emulation.setFocusEmulationEnabled` before the
  act's input; acts now also send `Page.enable` (this issue's design), so that one line accepts both — a changed test
  line, not a removed check; (e) r3's `handlers.clear()` in `Run.close()` is dropped: main's `close()` (#34) no
  longer sends any CDP call, so no event can be handled there (`test_close_does_not_answer_a_late_dialog` still
  passes); `--dialog` also goes on main's new act commands `hover` and `select`.
- Review nit R2 (use `self.tab.rng` in `on_dialog`) not applied: the unit tests call `on_dialog` on a `Run` with no
  tab; changing them is not the coder's call.
- **Verifier ruling on the rebase's test changes (2026-12-05, c2 verifier).** `git diff f6fd543 HEAD -- abx/tests
  stealth-check/t_abx.py` removes/changes exactly two lines (`evidence/issues/11-close-js-dialogs/c2-verifier/test-diff.txt`):
  (1) `test_allowlist.py` comment `TELLS.md B11` -> `B12`: comment only, accepted (main took B11 for #106);
  (2) `test_site_notes.py` FakeCDP `== "Emulation.setFocusEmulationEnabled"` -> `in (…, "Page.enable")`: accepted —
  it widens a fake's allowed setup calls by the one method this issue's design adds to every act; the assertion that
  everything else is `Runtime.evaluate` and every check of the test stay. The rebased tests commit itself differs from
  the original 80a526b only by `dialog.html` -> `jsdialog.html` and `ALL_CHECKS[44..48]` -> `[87..91]` (assertions
  unchanged): accepted. Undo: revert these lines with the PR.
- **#11 gatekeeper, burn-down loop 3 (2026-12-05).** Merged before any loop cap with only nits open: the last
  verifier (c2) and reviewer (r3) gates are `pass`, both test-line changes are ruled above, unit suite 406 passed on
  the rebased branch (`evidence/issues/11-close-js-dialogs/rebased-tests.txt`). Nits RV3-2, R2/V4-4, V4-3, V4-1, V6
  and the unexercised focus checks are deferred to #150; the #34 wait-popup flake seen in the c2 integration run is
  #149. RV3-1 (stale REPORT.md / PR body) is fixed by the rewritten REPORT.md. Not exercised: the 3 focus checks
  (screen locked in every run, `c2-verifier/screen-state.txt`), although the diff adds `Page.enable` to the act flow
  next to `chrome.frontmost()`/`restore_front`. Undo: revert the squash commit.

## Covered-click errors name the cover (#2, burn-down loop 3, 2026-12-05)
- `not clickable (covered by …)` names the cover as the snapshot would and gives its close control's ref:
  `covered by dialog "2027 Links Card" (close: e95)`. Only what holds the hit point, or the one shown dialog the page
  declared modal (AX `modal`: aria-modal / showModal) behind a viewport-spanning backdrop, is named; whenever unsure
  the message stays main's `covered by <tag>` byte for byte. Rules R0–R6 and the 25-page negative-case matrix:
  `evidence/issues/2-name-covering-dialog/design.md` (reviewed: `l3-design-review/verdict.json`).
- No new CDP method, no new tell: `Accessibility.getFullAXTree`, `Runtime.callFunctionOn`, `DOM.getContentQuads`,
  `Page.getLayoutMetrics` are already allowlisted, and are sent only on that error path. abx never clicks the close
  control itself; closing stays the agent's visible, paced action.
- Branch reset onto main c0a39d4 (design §0): PR 41's code did not rebase onto main's frames/modal helpers. Three of
  PR 41's test expectations are deliberately reversed by the design, not by a coder test change: a backdrop beside a
  **non-modal** dialog no longer names it (`test_backdrop_beside_dialog`, `…_skips_earlier_hidden_dialog`, the
  `backdrop=True` arm of `test_dialog_elsewhere_is_not_the_cover_of_a_small_overlay`) — that is the r3 F2 shape
  (loading veil + chat widget), which cannot be told apart. Those pages stay at main's message.
- Residual risks accepted (design §2, review S3): (1) one shown aria-modal dialog plus an unrelated full-viewport
  veil over the target → R5 names the modal (the page declared the rest blocked, so closing it is a person's next
  step too); (2) a viewport-spanning veil that *contains* one shown non-modal dialog (e.g. a chat widget inside the
  veil) → R3 names that dialog. Neither has been seen on a page so far; both are bounded to dialogs a person can see.
- `abx/tests/test_hover.py` FakeCDP gained two added lines (answers `Accessibility.getFullAXTree` with no nodes): the
  covered-click path in `test_click_refuses_when_target_gone_after_move` now reads the AX tree. Added lines only; the
  test's assertions are unchanged. Undo: revert the PR.
- Close control: the whole name must be the dismiss action (fix wave after rH-verifier V1). Design §1 kept PR 41's
  `\b(close|dismiss)\b` search, which offered button "Close account" as the close ref; following it ran the
  destructive handler (`rH-verifier/matrix-branch.txt`, === close-account). Now `CLOSE.fullmatch`: `close`/`dismiss`,
  optionally `this`/`the`, optionally one of dialog/modal/popup/window/banner/overlay/panel/message/notice/
  notification/alert/ad, or the exact marks/phrases as before. A dialog with no such control is still named, with no
  close ref. Tests: additions only (`test_destructive_names_containing_close_are_not_close`, …). Evidence:
  `rf1-coder/`. Undo: revert that commit.
- rH-verifier V2 (veil-wraps-chat names the chat) is left as is: in the AX tree and in geometry it is the issue's own
  proof page (`www/modal.html`: viewport-spanning node wrapping one shown, non-modal, named dialog with a Close
  button), so any rule that drops it drops the Done-when; the cost is one harmless close click, then main's message.
  Deferred to the follow-up issue.

### #2 gatekeeper: merged at the loop cap with the open items deferred to #151 (2026-12-05, burn-down loop 3)

- **What.** Squash-merged under the merge rule at the loop cap. The last verifier (`rvf1-verifier`) has gate `pass`
  and the last reviewer (`r2-review`) has gate `pass-with-fixes`. Neither has a blocking finding or a failed check.
  Since the tests commit 34151b0 the test diff is additions only, so no ruling was needed (`r2-review/test-diff.txt`).
  The reviewer read the final code diff, and code head bd25251 has not changed since.
- **Deferred to #151** (one follow-up issue, per the merge rule at the cap), not fixed in another fix wave:
  RV2-1 (should-fix: the CDPError fallback to main's message has no test, `r2-review/mutant-cdperror-fallback.txt`),
  V2 (should-fix, the design-accepted veil-wraps-chat residual above), V5, V3, V4, RV2-2, and the r1-review nits
  RV2-RV4. The orchestrator also proposed a separate issue for V4 (iframe target under a top-page modal). It was not
  filed separately because #151 already includes it.
- **Not exercised.** The 3 integration focus checks: the screen was locked in every loop-3 integration run
  (`rf1-verifier/screen-state.txt`). The diff does not touch launch or focus code (`chrome.py` is unchanged; the only
  change in `cli.py` passes `key=` to frame Tabs), so this PR is not marked as touching focus on the end-of-run
  `needs-user` list.
- Evidence: `evidence/issues/2-name-covering-dialog/gates.txt`, `REPORT.md`. Undo: revert the #2 squash commit.

### #14 test-change ruling on the c2 rebase (2026-12-05, r4 verifier, burn-down loop 3)

- **Ruled: accepted.** The c2 rebase onto main 9260b74 changed lines of the #14 tests commit (original ac6d5e2,
  rebased 4d36987) in `stealth-check/t_abx.py`: (1) `ALL_CHECKS[46/47/48]` → `[99/100/101]` in
  `nav_headers_checks()`, because main now uses 46-48 for its A4/A11 probe checks and the three nav-header names are
  appended at the end of `ALL_CHECKS`; the assertions are unchanged. (2) One added `abx("back")` after section 9b, so
  main's #106 section 9a still starts on page2.html, the adopted tab's first page; 9a's assertion (`back` with no
  earlier page closes the adopted tab) is unchanged and passes. No main test line is removed. Since 4d36987 the test
  diff is the added `abx/tests/test_nav_headers.py` only (additions). Evidence:
  `evidence/issues/14-nav-header-parity/r4-verifier/loop3/tests-diff.txt`, `loop3/integration-branch.txt`
  (101 PASS, 0 FAIL). Undo: restore those lines from ac6d5e2 and renumber.

### #14 gatekeeper (2026-12-05, burn-down loop 3)

- **Test-change ruling: accepted.** The tests commit (ac6d5e2, rebased 4d36987) changed one existing main line of
  `stealth-check/t_abx.py`: the probe server's `subprocess.Popen([...])` call gains a 6th argument `str(HDRLOG)` so
  the server also logs request headers. Harness wiring only; no assertion is removed or changed, and every main check
  still runs (`r4-verifier/loop3/integration-branch.txt`, 101 PASS, 0 FAIL). Evidence:
  `evidence/issues/14-nav-header-parity/review3/diff-checks.txt`. Undo: drop the argument (the server's 4th argument
  is optional).
- **Deferred to #153** (nits, not a cap deferral): RV2-2 unchecked "Probe home" click result in t_abx.py 9b, RV2-3
  typed-profile gate asserts only the launch `open`, RVF1-N1 SKILL.md line length. Integration focus checks were not
  exercised (screen locked); the diff does not touch launch or focus code. Evidence:
  `evidence/issues/14-nav-header-parity/review3/verdict.json`, `REPORT.md`. Undo: reopen as findings on #14.

### #73 test-change ruling on fix wave e457b0b (2026-12-05, r2 verifier, burn-down loop 3)

- **Ruled: accepted.** Fix wave e457b0b (finding V3-1, orchestrator triage "drop the hand-written PNG decoder")
  removed and changed lines that the #73 tests commit b02fb1f added to `stealth-check/t_abx.py`: `import zlib`, the
  35-line `png_bbox` decoder, and the try/except that found the magenta button's box in the PNG; the click point is
  now shot.html's fixed CSS centre `(380, 210)`, and the check's detail drops `magenta box in png=…`. No main test
  line is removed or changed (`git diff origin/main HEAD -- abx/tests stealth-check/t_abx.py` has 0 removed lines),
  the size assertion is unchanged, and the click assertion (trusted click on `shottarget` at the point ±2 px,
  buttons=1) is unchanged. Why accepted: the size check alone fails under the device-px mutant (png 2400x2918 vs
  inner 1200x1459), and an independent Pillow read of the branch PNG puts the magenta box at (300,180)-(459,239),
  centre (379.5,209.5), so the clicked CSS centre is the point read off the screenshot. Cost, stated in the code
  comment and TELLS C14: the click check no longer catches a clip-origin shift that keeps the PNG size right, and
  it passes under the device-px mutant. Evidence: `evidence/issues/73-screenshot-css-px/r2-verifier/tests-diff.txt`,
  `mutant-integration.txt`, `pixel-xcheck.txt`. Undo: restore `png_bbox` and its call from b02fb1f.

### #73 test-change ruling on review fix wave bcf42dd (2026-12-05, rvf1 verifier, burn-down loop 3)

- **Ruled: accepted.** Fix wave bcf42dd (finding R1-1) changed two lines that the #73 tests commit added to
  `stealth-check/t_abx.py`: the C14 `check()` calls now use `ALL_CHECKS[102]` and `ALL_CHECKS[103]` instead of
  `[-2]` and `[-1]`. No assertion, detail string or main test line changed (0 removed lines vs origin/main). Today
  both forms resolve to the same names (`len(ALL_CHECKS) == 104`, `[-2] == [102]`, `[-1] == [103]`). The explicit
  form stays correct if another branch appends to `ALL_CHECKS`, and it matches the other call sites. No negative
  index is left in the file. The rvf1 integration run reports both C14 checks PASS under their own names (lines
  67-68). Evidence: `evidence/issues/73-screenshot-css-px/rvf1-verifier/tests-diff.txt`, `integration.txt`.
  Undo: revert bcf42dd's two `t_abx.py` lines.

### #73 gatekeeper (2026-12-05, burn-down loop 3)

- **Merged with nits deferred to #154.** Last verifier (rvf1-verifier) gate pass, last reviewer (r2-review)
  pass-with-fixes: its only should-fix R2-1 (stale PR body) is closed by replacing the PR body with REPORT.md (no code
  change); the open nits (R2-2/V2-1 check name, V3-2 TELLS mitigation text, V1 size-oracle scrollbar) and the
  unexercised focus checks (screen locked; diff touches no launch/focus code) go to #154 rather than another fix
  round. Test changes after tests commit b02fb1f (e457b0b, bcf42dd) are both ruled above. Evidence:
  `evidence/issues/73-screenshot-css-px/gates.txt`, `REPORT.md`. Undo: reopen #73 and work #154 as findings.

## outer size 0 on hidden pages (2026-12-04, #62)
- New tell A12 in `TELLS.md`, two forms: (a) a document created while its page is hidden reports
  `outerWidth/outerHeight = 0` (inner size correct) for its whole life, which reads as headless. Seen only with the
  screen locked so far (`evidence/issues/62-outer-zero-hidden/r1-coder/research.txt`). (b) a visible page reads
  `[0,0]` within 20 ms of document start, then its real size at its next read: 35 of 564 such early reads in 116 saved
  `t_abx.py` probe logs, locked and unlocked screens (`evidence/issues/62-outer-zero-hidden/r1-verifier/outer-zero-scan.txt`,
  `evidence/issues/62-outer-zero-hidden/rf1-coder/repro-timing.txt`). The A4 check in `t_abx.py` reads only the latest
  row per page, so it does not catch (b).
- No abx change: abx neither reads nor sets window size, and patching `outerWidth` in the page or sending
  `Emulation.*`/`Browser.setWindowBounds` would be a worse tell (B4/B7) and a new CDP method. The operational
  mitigation (keep the agent window visible while pages load) covers form (a) only; form (b) has no mitigation yet.
- Open questions, deferred to `needs-user` #98: does an occluded but unminimised window on an unlocked screen report 0
  (one run of `evidence/issues/62-outer-zero-hidden/r1-coder/research_outer.py` on an unlocked screen), and how long,
  within its first ~150 ms, does form (b) last? Undo: delete the A12 row.

## File upload: click, intercept the chooser, answer it (2026-12-04, #8) — D-8
- `abx upload <eN> <file>...` clicks the ref like any click (Bezier path, hit-test guard, hold), with
  `Page.setInterceptFileChooserDialog {enabled:true}` on, so Chrome shows no native dialog and instead sends
  `Page.fileChooserOpened {backendNodeId, mode}`; after 1–3 s (a person picking the file) abx answers with
  `DOM.setFileInputFiles` on the input Chrome named. The ref can be the file input itself or the button/label that
  opens it (a hidden `<input type=file>` behind a styled button gets its files too). No chooser within 3 s →
  `error: no file chooser opened`; two files into a single-file input → `error: this input takes one file`.
  A folder input (`webkitdirectory`, read in the abx world on the input Chrome named) → `error: this input takes a
  folder`: Chrome drops files set there and fires `cancel`, so an `uploaded:` would be false (r1-verifier V-1).
- Rejected: `DOM.setFileInputFiles` alone, with no click. The spike (`evidence/issues/8-file-upload/r1-coder/
  spike-probe.jsonl`, page `7vz4r78a`) shows the page gets trusted `input`/`change` with no mousedown, no click and
  no user activation ever on the page — a file arrives from nowhere (TELLS C18; C16 before the rebase). It also cannot serve the common
  "styled button opens a hidden input" pattern without guessing which input.
- New CDP surface (allowlist, `abx/tests/test_allowlist.py`): `Page.enable`, `Page.disable`,
  `Page.setInterceptFileChooserDialog`, `DOM.setFileInputFiles`, and the event `Page.fileChooserOpened`. The spike
  (`spike-intercept.txt` vs `spike-intercept-2.txt`) shows the event is only sent with the Page domain enabled, so
  `Page.enable` is needed; it is scoped to `cmd_upload` (a unit test pins it there) and undone in a `finally`
  (interception off, `Page.disable`); the per-command CDP session also ends when abx exits. `Page.enable` has no
  page-visible effect we know of (unlike `Runtime.enable`, B1): with it on, the probe still reports cdpNow/cdpEver
  false, no untrusted input, no automation globals (`r1-coder/integration-upload.txt`). TELLS B11 (now B12, #11).
  Superseded by the c2 rebase (below): `Page.enable` now comes from every act (#11) and `Page.disable` is gone.
- The allowlist test's scan matches event names too, so `Page.fileChooserOpened` was added to `ALLOW` after the
  tests commit (`r1-coder/test-diff.txt`): an addition covered by this decision, nothing removed or loosened.
- Residuals (TELLS C18): no window blur/focus around the choice (a real macOS file sheet takes focus; not measured
  here — it needs a real dialog on an unlocked screen); a refused upload (no chooser / too many files) leaves a
  trusted click with no `cancel` event, where a person dismissing the dialog would fire `cancel`.
- Out of scope: drag-and-drop drop zones (no click opens a chooser; would need `Input.dispatchDragEvent`), file
  inputs inside cross-origin iframes (refused since c2: `upload inside a cross-site iframe is not supported`).
- See-through file inputs (r2-verifier V2-1): the common widget lays an `opacity:0` `<input type=file>` over a
  styled button; a person clicking the button clicks the input. For `upload` only, the click guard therefore treats
  a transparent file input as visible, and a file input covering the ref as not covering it (`file_ok` in
  `page.click_node`); size, `visibility:hidden`, off-screen and every other cover still refuse. `click` is unchanged.
  Cost: an `opacity:0` file input that covers nothing (a would-be honeypot) is no longer refused by `upload`; the
  off-screen honeypot still is (`evidence/issues/8-file-upload/r3-coder/integration-upload.txt`).
- Test-line ruling (r4-verifier, 2026-12-04): the changed lines in `abx/tests/test_upload.py` since the tests commit
  552fead are (1) the module docstring, which now cites TELLS C16 and `stealth-check/t_upload.py` (the entry and the
  proof script that exist) instead of C14 and `t_abx.py`, and (2) `FakeCDP.__init__`/`send`, which gain a `folder`
  flag and answer `Page.createIsolatedWorld`/`DOM.resolveNode`/`Runtime.callFunctionOn` so the r2 folder check can run
  against the fake. No assertion was removed or loosened; every pre-existing test still asserts what it did, and one
  test was added. Accepted. Evidence: `evidence/issues/8-file-upload/r4-verifier/test-diff.txt`. Undo: revert those
  lines (the folder test would then need another fake).
- **c2 coder, burn-down loop 3 (2026-12-05): rebase onto main and fixes.** Main gained #9 (iframes, `Ref` with a
  frame), #11 (every act sends `Page.enable`; a `Page.javascriptDialogOpening` handler answers dialogs during any
  call), #66/#42/#2 (click guard reworked). The branch's code commits were squashed into one and replayed by hand
  (`e5b2dff`), keeping both intents; then:
  - **Rebase defect, fixed: `upload` no longer sends `Page.enable`/`Page.disable`.** On main, the upload's
    `finally: Page.disable` switched off the Page domain the act enabled for dialogs, so a page that alerts after the
    file lands hung abx (`page not responding`, exit 3, dialog left open). Red: `c2-coder/red-port.txt` (case 7 on
    `e5b2dff`); green: `c2-coder/integration-upload.txt`. `Page.disable` is removed from the allowlist.
  - **V3-1 (blocking), fixed in `COVER_JS`:** a hit inside a file input counts as the target only when the ref is not
    itself a file input. A visible file input with another transparent one over it is now refused
    (`not clickable (covered …)`) before any click; before, the file went to the overlay and abx said `uploaded:`.
    Red `red-port.txt` case 6, green `integration-upload.txt` case 6.
  - **V3-2 (nit), fixed in `STYLE_JS`:** with `fileOk` only the file input's own opacity is skipped; an ancestor's
    still counts, so a file input inside an `opacity:0` section is `hidden` for `upload` as for `click`.
  - **Iframes:** `upload` acts through the ref's frame Tab (intercept, event, folder check, set files). A ref inside
    an out-of-process (cross-site) frame is refused before any click: Page is not enabled on that session, so no
    chooser event would come. Not exercised on a real frame page (unit tests only).
  - `CDP` keeps main's `handlers` and the branch's `events`; `event()` also runs handlers, so a dialog while waiting
    for the chooser is answered.
  - `STYLE_JS` gets the `fileOk` argument only when it is true, so main's call-argument tests stay unchanged.
  - **Test lines changed after the tests commit (`5937e99` after the rebase), for the next verifier to rule**
    (`c2-coder/test-diff.txt`): (1) `test_allowlist.py`: `test_page_domain_enabled_only_for_upload` replaced by
    `test_file_chooser_methods_only_in_upload` — the old test (Page.enable once in cli.py, inside `cmd_upload`)
    contradicts main's #11 (`ready_tab` enables Page for every act); the new one pins the chooser methods to
    `cmd_upload` and asserts `Page.disable` is never used; `"Page.disable"` dropped from `ALLOW`. (2)
    `test_upload.py`: the expected call order drops `Page.enable`/`Page.disable` and failure paths assert the
    interception is turned off last and `Page.disable` never sent (stricter); the fake `click_ref` takes `**kw`
    (cmd_upload passes `file_ok=True`); docstring cites C18. (3) `stealth-check/t_upload.py`: the ref regex accepts
    the `= "value"` that #105 snapshots print, and the scratch base defaults to the temp dir as `t_abx.py` does (#64).
    Added: 4 unit tests, integration cases 6–7, three sections in `upload.html`.
  - Undo: revert the c2 commit.
- **Test-line ruling (c2-verifier, burn-down loop 3 round 4, 2026-12-05): accepted.** Every removed or changed line in
  `git diff 5937e99 HEAD -- abx/tests stealth-check/t_abx.py stealth-check/t_upload.py stealth-check/www/upload.html`
  (`evidence/issues/8-file-upload/c2-verifier/test-diff.txt`; the tests commit itself removes no line of main's tests)
  was checked: (1) `test_page_domain_enabled_only_for_upload` → `test_file_chooser_methods_only_in_upload`: the dropped
  assertion (Page.enable used once, inside `cmd_upload`) cannot hold after #11, whose `ready_tab` enables Page for every
  act; that placement stays pinned by main's `test_dialog.py` (`ready_tab` → `Page.enable`). The new test still pins
  the chooser methods to `cmd_upload`, now also by `methods_used()`, and adds `Page.disable` never used — not weaker.
  `"Page.disable"` leaving `ALLOW` makes the allowlist stricter. (2) `test_upload.py` call-order and failure-path
  asserts drop only `Page.enable`/`Page.disable`; each still asserts the interception is turned off last and no
  `DOM.setFileInputFiles` on refusal, and `test_upload_never_disables_the_page_domain` is added. The fake
  `click_ref(ref, **kw)` records the kwargs (a new test asserts `file_ok=True`); docstring C16→C18 is a rename.
  (3) `t_upload.py`: the ref regex only widens to the `= "value"` suffix #105 prints (names and roles still exact); the
  scratch default moves to the temp dir (#64). No assertion was removed or loosened. Behaviour re-checked end to end:
  units 491 passed, `t_upload.py` 26/26, `t_abx.py` 98/0 (`c2-verifier/`). Undo: revert those lines.
- **Review fix wave 1 (rvf1-coder, burn-down loop 3, 2026-12-05), for findings R1-1..R1-4 of `r1-review/`:**
  - **R1-1:** `CDP.event()` put its timeout around the handlers it ran, so a dialog's human pause (0.7–4.3 s) could be
    cancelled by upload's 3 s chooser wait, leaving the dialog unanswered (the c2 note above, "event() also runs
    handlers, so a dialog … is answered", did not hold). `send()` and `event()` now share one read loop
    (`CDP._read_until`): only waiting for Chrome counts, handler time extends the deadline, capped at twice the
    timeout as before (#11 RV1). Red/green: `evidence/issues/8-file-upload/rvf1-coder/red-R1-1.txt`, `unit.txt`.
  - **R1-2:** with `fileOk`, `COVER_JS` accepted a hit inside any file input for a non-file-input ref, so a `<label>`
    (or its text) under an unrelated transparent file input uploaded into that input and printed `uploaded:`. Now a
    ref inside a `<label>` accepts only the label's own control (`label.control`); a foreign overlay is `covered`.
    Chosen over naming the receiving input in the output: it refuses before any click, as V3-1 does, and adds no
    output format. Refs not in a label (a styled button with an overlay input, the usual widget) are unchanged. Red
    `rvf1-coder/red-R1-2-integration.txt` (case 8, file lands in `decoy2`), green `rvf1-coder/integration-upload.txt`.
  - R1-4 (nit): SKILL.md's file-input example shows the `= "No file chosen"` value #105 prints. R1-5 (nit) left as is.
  - Test lines: only added (`rvf1-coder/test-diff.txt`: one `test_cdp.py` test with a fake `Page.reload` branch;
    `t_upload.py` case 8 and its `upload.html` section). Undo: revert the rvf1 commit.
- **Gatekeeper, burn-down loop 3 (2026-12-05): left open, not merged.** rvf1-verifier passed; r2-review gave
  pass-with-fixes with one should-fix (R2-1: the cross-site-iframe guard misses a same-process frame nested in an
  OOPIF). The loop cap is not reached, so by the merge rule R2-1 goes to a fix wave first. No test line is unruled
  (rvf1 added lines only). R2-3 (file-input cover named `#document-fragment`, pre-existing on main) filed as #152.
  Evidence: `evidence/issues/8-file-upload/gates.txt`, `REPORT.md`, `r2-review/verdict.json`. Undo: merge PR #65 as
  is and track R2-1 as a follow-up.
- **Review fix wave 2 (rvf2-coder, burn-down loop 4, 2026-12-05), for R2-1 of `r2-review/`:**
  - **Branch history.** The loop-3 rebase was never pushed (the force-push was refused), so this wave starts from the
    PR as pushed (9a84c02). It merges origin/main b2feab3 as `ebe3997`, with no rebase. Each conflicted file is
    resolved as the rebase resolved it, that is `git merge-tree f43bce2 origin/main`; DECISIONS.md and SKILL.md keep
    both sides, main first. The 8 loop-3 commits are then cherry-picked from tag `loop3-rebased-8`. The tree equals
    the tag merged with main. Only two DECISIONS.md sections are reordered, and SKILL.md keeps main's rewording of the
    `back` bullet. The rulings above cite tag SHAs, and their test patches are unchanged (same patch-id): tests commit
    5937e99 is 552fead here, c2 8a168f6 is 54c0171, rvf1 9c94bab is c1c447e. The full map is in
    `evidence/issues/8-file-upload/rvf2-coder/branch-state.txt`. Undo: reset the local branch to the tag; pushing that
    would need a force-push.
  - **R2-1 fixed:** `cmd_upload` now checks the ref frame's local root (`el.root().oopif`), not only the frame
    itself. A same-site frame nested in a cross-site one is refused before any click. Red: `rvf2-coder/red-R2-1-unit.txt`
    and `red-R2-1-e2e.txt`. In the e2e red run the page got a trusted click and `cancel` on the nested input, then
    `no file chooser opened` after 3.9 s. Green: `unit.txt` and `green-R2-1-e2e.txt` (refused in 0.2 s, no page
    event). Undo: revert 46e1579.
  - **Test lines for the next verifier to rule (the coder does not rule):** merge ebe3997 resolves
    `abx/tests/test_allowlist.py` (`git show --remerge-diff ebe3997`, in `rvf2-coder/test-diff.txt`). It drops the
    branch's `"Page.enable"` entry because main's #11 line already lists it; `ALLOW` is a set, so its members are the
    same. Its comment changes from "(needs Page.enable for the event)" to "(Page.enable delivers the event)". The tagged
    rebase made the same resolution. This wave's own test diff only adds lines (one unit test).
- **Test-line ruling (rvf2-verifier, burn-down loop 4, 2026-12-05): accepted.** Merge ebe3997's resolution of
  `abx/tests/test_allowlist.py` removes two lines, both the branch's own (from tests commit 552fead), never main's: the
  duplicate `"Page.enable"` entry, which main's #11 line still lists, and the comment wording. `ALLOW` at HEAD and at
  tag `loop3-rebased-8` parse to the same 26 members, `Page.enable` in and `Page.disable` out. The tagged rebase's
  tests commit 5937e99 made this exact resolution: its +/- lines differ from 552fead's only in these two lines. The
  c2 and rvf1 test patches are the ones already ruled (same patch-id as 8a168f6 and 9c94bab). End state:
  `git diff origin/main HEAD` on the test files removes or changes 0 lines of main's tests, and the fix wave's own
  commits (055fef1, 46e1579) remove 0. No assertion was removed or loosened. Evidence:
  `evidence/issues/8-file-upload/rvf2-verifier/test-diff.txt`. Undo: restore the two lines; the set is unchanged
  either way.

## Pacer.after keeps another agent's turn or hold (2026-12-05, #114, burn-down loop 4, r1 coder)
- **What.** `Pacer.before` remembers the `next_allowed` value it reserved (`(domain, slot + gap)`). `Pacer.after`
  writes `now + gap` over that value only. Any other value it finds keeps `max(next_allowed, now + gap)`: a turn another
  agent reserved while this act ran, a 429/503 hold another agent set meanwhile, or the landed domain's slot (the
  #108 landed-domain branch is now the same loop).
- **Why.** `after()` used to write `now + gap` over whatever was on the paced domain, so it moved back a turn or a
  hold set during the act. With main's code (eb74eca), a fake-clock run of two Pacers over 2000 seeds and a 0.3 s act
  put A's next slot before B's turn in 815 runs and inside B's sampled gap in 1796. Every hold set mid-act was cut,
  by up to 143 s. On the branch all three counts are 0 (`evidence/issues/114-pacer-turns/r1-coder/sim-main.txt`,
  `sim-branch.txt`; script `turns_sim.py`).
- **Not a plain max().** For a lone agent that would keep the later of `before()`'s reservation and `now + gap`,
  which pushes D1's lognormal gaps upward (the reason the #108 bullet above refused it). **Not the issue's first
  suggestion** (max() only while a backoff streak is active) either: it keeps holds but not turns. The single-agent gap
  from act end to the next slot has a median of 2.499 s and a CV of 0.433 on both main and the branch (`sim-*.txt`).
  `test_single_agent_next_slot_is_the_gap_after_its_act` guards that rule.
- **Match test.** The check is exact float equality. JSON stores a float as its `repr`, which reads back to the same
  float. A hold always ends after this act's own reservation, because holds are at least 120 s and the reservation is
  one gap.
- **V3 and R2 needed no change.** #89 (cb442d8) added `t_abx.py` check 57, which asserts
  `error: not clickable (not an element)` for `type` on a StaticText ref, so the guard has its test. #89 also removed
  the SKILL.md sentence R2 quoted. R1 is done in DESIGN-abx.md (click error list; pacing turns).
- **Test lines for the r1 verifier to rule (the coder does not rule).** Tests commit 4a9ec69 changes one line of
  `abx/tests/CONTRACT.md`, the `Pacer.after` row, so that it states the #114 rule. `test_pace.py` only adds lines.
  Nothing under `abx/tests` changed after 4a9ec69 (`r1-coder/tests-commit.txt`, `test-diff.txt`).
- **Undo.** Revert the fix commit. The two #114 tests in 4a9ec69 then fail again.

## Ruling: the `Pacer.after` row of abx/tests/CONTRACT.md (2026-12-05, #114, burn-down loop 4, r1 verifier)
- **What.** Tests commit 4a9ec69 changes one existing test line: the `Pacer.after` row of `abx/tests/CONTRACT.md`. It
  is the only removed or changed line under `abx/tests` and `stealth-check/t_abx.py` on the branch. `test_pace.py`
  only adds lines, nothing changed after 4a9ec69, and the branch has no merge commits
  (`evidence/issues/114-pacer-turns/r1-verifier/test-diff.txt`).
- **Ruling: accepted.** The old row said `next_allowed = clock() + gap` for the paced domain unconditionally. The new
  row extends the "never shorten a later slot" rule from the landed domain to the paced domain, and names the one
  value `after()` may still shorten: the reservation this Pacer's own `before()` left. That change is the #114 fix the
  issue asks for. Nothing was loosened for a lone agent. `test_single_agent_next_slot_is_the_gap_after_its_act`
  (added) still pins `clock() + gap`, and a real-process run measured next = act end + gap within 0.4 ms in 30/30 trials
  (`r1-verifier/e2e-branch.txt`, "single" line). The landed-domain obligations (max with a later slot, recorded as a
  slot there) are all still stated.
- **Undo.** Restore the old row; the code would then contradict it.

## Half an emoji in page text prints as `\ud83d` (2026-12-05, #163, burn-down loop 4, r1 coder)
- A page that cuts a string between the two halves of an emoji leaves a lone UTF-16 surrogate. CDP sends it as
  `\ud83d` and `json.loads` keeps it, and `cli.main`'s print raised `UnicodeEncodeError` after the command had run.
  `cli.main` now encodes its lines with `backslashreplace` before printing, so the half emoji prints as `\ud83d` and
  the rest of the line stays. Chosen over `replace` (a `?` reads like real page text) and over cleaning strings where
  CDP results enter (titles, AX names, innerText and dialog messages all come in separately; they leave through one
  print). Evidence: `evidence/issues/163-surrogate-output/r1-coder/`.
- Not taken from the issue's proposal: writing the log row before the print. Once the print cannot raise on
  encoding, the order does not change this bug, and logging first would print nothing when the log write fails.
  Other print failures (a closed pipe) stay out of scope. Undo: revert the `cli.main` print line.

## SKILL.md finds the repo root with `realpath`, not "two levels above this file" (2026-12-05, #184, burn-down loop 4, r1 coder)
- SKILL.md's setup named one checkout's absolute path. It now says `realpath "<this skill's directory>/../.."` prints
  the repo root and writes the uv and install commands as `"<root>/abx"`, quoted so a clone path with a space works.
  Evidence: `evidence/issues/184-skill-portable-path/r1-coder/`, `rvf1-coder/`.
- Not taken from the issue's proposal: "two directories above SKILL.md". Claude Code reports this skill's base
  directory as the `.claude/skills/browser` link (`r1-coder/skill-base-dir.txt`), and uv normalizes `..` without following the
  link, so `<link>/../../abx` is `.claude/abx` and uv exits 2 (`r1-coder/main-repro.txt` §4). `realpath` follows the link.
  Chosen over `git rev-parse --show-toplevel` (needs a git checkout) and over a launcher script (new shipped file).
- Undo: revert the SKILL.md setup paragraph.

## Unit guards for typed-text redaction and the hung-page hand-off (2026-12-05, #185, burn-down loop 4, r1 coder)
- `abx/tests/test_hung_page.py` drives `cli.main` against a fake Chrome on a local websocket whose page session never
  answers; the real CDP client times out (its timeout cut to 0.2 s). `abx snapshot` must exit 3 with the
  `page not responding` line naming the agent's window; `abx type` must log `<10 chars>` and no typed text. Each test
  fails when its guarded block in `cli.py` is removed (`evidence/issues/185-log-redaction-hang-tests/r1-coder/red.txt`).
- Not taken from the issue's proposal: asserts added to `test_frames.py`'s `log_row` test, and a fake CDP object whose
  `send` raises `TimeoutError`. Driving `cli.main` checks what `abx` writes and exits with, whichever function does the
  redaction, and a page that does not answer exercises the real timeout instead of assuming its exception type.
  No production code changed. Undo: delete the test file.

## Docs match the code: README, DESIGN-abx.md, TELLS.md, tests/CONTRACT.md (2026-12-05, #186, burn-down loop 4, r1 coder)
- Each line #186 cites now says what its cited code does. README drops the line count and the CDP method count
  instead of updating them (they drift; the allowlist test is the real limit). Evidence:
  `evidence/issues/186-docs-drift/r1-coder/` (`bullets.md` maps every bullet to the code line it was checked against).
- TELLS A7: "non-default port" is dropped, not made true. The default stays 9222, and the row now says so. Moving it
  would change where every existing agent Chrome listens, which is a behaviour change outside a docs fix. Undo: restore
  the A7 cell, or move the default in `cli.profile_settings` with its own DECISIONS entry.
- TELLS B6 and D4 no longer claim "one in-flight per domain". Pacing reserves each act's start under the lock and
  releases it before the act, so a second agent's act can start while the first is still running
  (`r1-coder/pacing-overlap.txt`: B starts at 3.2 s during A's 10 s act). D4 was not in the issue's list, but its
  Done-when grep matches it. Making acts truly one-at-a-time per domain is a code change, not taken here.
- DESIGN-abx.md's click guard names `DOM.getNodeForLocation`, the hit test the code runs (`page.py:590`). The
  `elementFromPoint` left in `page.py:45-50` is the stacked-modal check, which the guard text covers separately.
- The changed CONTRACT.md rows sit under `abx/tests/`, so the r1 verifier rules them (test-change rule); this entry is
  not that ruling. Undo for the whole change: revert the PR.

## Test-change ruling: abx/tests/CONTRACT.md rows in #186 (2026-12-05, burn-down loop 4, r1 verifier)
- Ruled: **accepted**, all three changed rows. Each row now states what the code already does at `origin/main` 14bb58a
  (the PR changes no code and no test `.py`; `r1-verifier/tests-diff.txt`). No assertion was weakened: the old rows
  described behaviour the code does not have, so a test written from them would have failed.
  - `Pacer.response`: adds `landed_domain`; both domains held on 429/503, longest wait returned, streaks reset on other
    statuses, nothing recorded when both are pace-skipped. Signature equals `inspect.signature`, behaviour reproduced
    (`r1-verifier/contract-main-vs-branch.txt`); `test_status.py::test_429_after_a_redirect_holds_the_act_domain_and_the_landed_one` already pins it.
  - `format_snapshot`: adds the `find`, `on_screen`, `frames` keyword-only parameters with their defaults; matches the
    code's signature and docstring (same file). Tests in `test_snapshot.py`/`test_frames.py` already call them.
  - `pick_new_tab`: the "exactly one new page with no `openerId` → adopt it" clause is removed. The code never adopts an
    orphan (`chrome.py:105-109`), DESIGN-abx.md "never adopt orphans" forbids it, and adopting would take over a user's
    tab. Reproduced: a lone orphan returns `None` (same file). No unit test pins the lone-orphan case
    (`test_cdp.py:223-228` covers two orphans only); proposed as a follow-up issue, not changed here.
- Undo: revert the three rows (they would again disagree with the code).

## `abx type` refuses what takes no text (2026-12-05, #164, burn-down loop 4, r1 coder)
- **What.** Before the act, `type` runs `NO_TEXT_JS` on the ref in its frame. A native control
  (`input, textarea, select, button, a[href]`) that does not match `:read-write` (nor, since rvf1,
  `button[role=combobox]:enabled`) is refused as
  `cannot type into <ref> (<why>)`, with why one of `disabled <tag>`, `read-only <tag>`, `button`, `link`, `select`,
  or the input's type (`checkbox`, `radio`, `file`, `submit`...). Nothing is clicked. After the click and before the
  first key (`--clear`'s keys included), `FOCUS_JS` runs on the clicked node. It refuses as
  `nothing typed (focus is on <what>)` when its document's deep active element is `<body>` (and not contenteditable),
  such a control, or a non-editable element whose explicit first ARIA role is one a key activates (`button`,
  `checkbox`, `link`, `menuitem`, `menuitemcheckbox`, `menuitemradio`, `radio`, `switch`, `tab`). The snapshot prints
  the AX `readonly` state. No new CDP method: both checks use `Runtime.callFunctionOn` in the isolated world, which
  pages cannot see, so TELLS.md is unchanged.
- **Why the post-click check refuses a list, not "anything not editable".** The issue proposed the strict check
  (focus must match `:read-write`). It would refuse elements main types into: a focused custom widget that handles keys
  itself (a `tabindex` listbox or combobox with type-ahead), a field in a closed shadow root (focus reads as its host),
  an editor iframe's `<iframe>` element. Those still get the keys, as on main, so the branch is never worse than main.
  Refused: `<body>` (keys reach page shortcuts), a native non-text control and a custom control a key activates (a
  space presses a `div role=button tabindex=0`, which real sites use often). Real Chrome 158 spikes:
  `evidence/issues/164-type-refuses-non-text/r1-coder/spike-read-write.txt` (`:read-write` holds for every text,
  number and date/time input type, textarea and contenteditable; not for disabled, read-only or non-text controls),
  `spike-focus.txt` (contenteditable and designMode `<body>` pass) and `spike-roles.txt` (role=button/switch/tab
  refused; combobox, listbox, plain `tabindex` and contenteditable pass).
- **Why ARIA-role controls are not refused before the click.** A `div role=button` may be a search icon that focuses a
  field when clicked, which the issue wants to keep working. Only the after-click check covers it: if its click
  leaves focus on `<body>` or on the custom button itself, nothing is typed, but it has been clicked. A native
  `<button>` or `<a href>` search icon is refused before the click (rvf1, review RV2): the issue's Done-when requires a
  plain button to get no click, and nothing on the element says whether its click focuses a field. Where main clicked
  such an icon and typed into the field it focused, `type` now fails with `(button)` or `(link)` and clicks nothing.
  SKILL.md tells the agent to `click` it, `snapshot`, then type into the textbox ref. Measured on
  `rvf1-coder/www/rvf1hunt.html`: main clicks a `<button>` and an `<a href>` icon and types `cats` into the field each
  focuses; the branch exits 1 with `(button)` / `(link)`, no mousedown, no key (`rvf1-coder/hunt-main.txt`,
  `hunt-branch.txt`).
- **Why a `<button role=combobox>` is not refused before the click (rvf1, review RV1).** It is the usual trigger of a
  custom select, and the snapshot calls it `combobox`. Its type-ahead takes keys, and `abx select` refuses it
  (`not a <select>`), so refusing it as `(button)` left the agent no keyboard path and made the claim above ("combobox
  with type-ahead ... still get the keys, as on main") false for it. `NO_TEXT_JS` now lets an enabled
  `button[role=combobox]` through, and `FOCUS_JS` reuses it, so the button is clicked and gets the keys whether focus
  stays on it or moves to its list, as on main. A disabled one is still refused before the click as
  `(disabled button)`; without `:enabled` it was clicked and refused `focus is on body` 1.3 s later
  (`rvf1-coder/hunt-branch-1850978.txt`). Proof: the t_abx `<button role=combobox>` check, red at the test commit
  and green with the fix (`evidence/issues/164-type-refuses-non-text/rvf1-coder/integration-red.txt`,
  `integration.txt`; main vs branch on both trigger kinds: `rvf1-coder/hunt-main.txt`, `hunt-branch.txt`). Undo: drop
  `button[role=combobox]:enabled` from `NO_TEXT_JS`.
- **Why the after-click check waits up to ~0.5 s (rf1, verifier finding V1).** Read once, a few ms after the click,
  it refused icons that focus their field from a timer: `setTimeout` 30 and 150 ms on a plain `div role=button`
  (`focus is on body`) and on a `tabindex=0` one (`focus is on button`), 3/3 each. Main typed part of the text into
  `<body>` and printed ok. Now focus is read up to 10 times, 50 ms apart, and any answer other than "editable" is
  read again. No input is sent while waiting, and the reads stay in the isolated world, so there is no new tell. Every
  late case types in full, and an icon that focuses nothing is still refused, about 0.5 s later:
  `evidence/issues/164-type-refuses-non-text/rf1-coder/late-{before,main,after}.txt`. Undo: drop the loop in
  `cmd_type`, which leaves one read.
- **Why `callFunctionOn` on the node, not `Runtime.evaluate`.** It is the issue's design. It reads the focus in the
  ref's own document, so a frame ref is checked in its frame. If the click removed the node and Chrome dropped it, the
  error is `stale ref, run snapshot` and nothing is typed.
- **Undo.** Revert the fix commit: `type` clicks and types into anything again, and `(readonly)` is no longer printed.

## Test-change ruling: abx/tests/CONTRACT.md:43 in #164 (2026-12-05, burn-down loop 4, rvf1 verifier)
- **What.** Fix wave 1850978 (review RV3) adds the word `readonly,` to the `format_snapshot` row's states list, between
  `disabled` and `focused`. It is the only removed or changed line under `abx/tests` and `stealth-check/t_abx.py`
  since tests commit 078441f: 7c23a1c and f799839 add lines only, and the merge e61116e of origin/main 8d4086f has an
  empty remerge-diff on those paths (`evidence/issues/164-type-refuses-non-text/rvf1-verifier/tests-diff.txt`).
- **Ruling: accepted.** The row now states what the code does: `STATES` in `abx/abx/page.py` is checked, selected,
  pressed, expanded, disabled, readonly, focused, the same order word for word
  (`rvf1-verifier/rv3-contract.txt`). No assertion is weakened: the change adds a state the snapshot prints, which
  `test_snapshot.py` (`(readonly)` line, added in 078441f) and the t_abx `(readonly)` check pin, and the hunt page
  shows `textbox "Readonly query" = "fixed" (readonly)` on the branch where main prints no state
  (`rvf1-verifier/hunt-branch.txt`, `hunt-main.txt`).
- **Undo.** Restore main's line; the contract would then omit a state the code prints.

## A challenge counts once per document (2026-12-05, #166, burn-down loop 4, r1 coder)
- **What.** `Run.check_challenge` still prints the `challenge:` line and exits 3 on every look, but raises the pacing
  multiplier only for a document it has not counted. The agent state keeps the last challenged document's
  `performance.timeOrigin` as `challenge_doc`, read with the existing `DOC_JS` in the isolated world (no new CDP
  method, no new tell). A new document (reload, next page) counts again.
- **Why.** The skill's `abx snapshot` after the user's hand-off was a second count when the check still showed, so
  open + snapshot of one block page put every domain at 4x for 24 h. Red at tests commit 3c1f1bc: 4.0 where 2.0 was
  expected (`evidence/issues/166-challenge-once-per-document/r1-coder/red.txt`).
- **A document whose identity cannot be read counts.** The read is a single try (`wait=0`, as `act`'s own first
  `DOC_JS` read). If it fails, the look counts rather than being taken as "already counted". That errs toward
  slowing down (D7).
- **Pacing off means no count.** A challenge on localhost/127.0.0.1 or with `ABX_PACE=0` leaves the multiplier alone.
  Pacing and the 429/503 hold already skip these. Before, a local test page titled "Just a moment..." slowed every real
  site. The domain is the page's URL (where the challenge is shown), not the domain the act paced.
- **Decision made without you: the multiplier stays global.** Round 1 above says "Pacing: adaptive per-domain … 2–4×
  slow-down after challenge/429". The 429/503 hold is per domain, but the code since 730a96a keeps one challenge
  multiplier for every domain, and so does DESIGN-abx.md. Kept global: it is the conservative option (after a
  challenge every site goes slower, never fewer), and a per-domain multiplier is a behaviour change beyond this fix.
  Undo: key `mult`/`last_challenge` by domain in `pace.Pacer` and pass the page's domain from `check_challenge`.
- **Integration.** No t_abx line changed (3c1f1bc adds lines only). The existing check "challenge: multiplier bumped
  + screenshot" still expects 2.0. It now reads the multiplier after two more steps: a second look at the 127.0.0.1
  page (no count, pacing off) and a block page on `[::1]` that is opened, then snapshotted twice (one count).
- **Undo.** Revert the fix commit. Every look counts again, and so do pages where pacing is off.
- **Amended in fix round 1 (V1): once per showing, not once per document.** Keyed on the document alone, a check
  that cleared and came back in the same document (a single-page app's in-page captcha after a submit) never counted
  again; main counted it (verifier S5: main 4.0, branch 2.0, `r1-verifier/main-vs-branch-repro.txt`). A look that
  finds no challenge now drops `challenge_doc`, so the next challenge in that document counts. The still-showing case
  the issue is about is unchanged: no look in between finds it gone. Red then green:
  `rf1-coder/red.txt`, `rf1-coder/unit.txt`; real Chrome S1-S5: `rf1-coder/repro-before.txt`, `rf1-coder/repro-after.txt`.
- **Known limit.** A check that clears and comes back between two looks that read its document (no look saw it gone)
  is the same, to abx, as one that never cleared, and counts once. Telling them apart would need a signal abx does not
  have. A captcha inside an iframe is seen only by `snapshot`, so with only acts in between this is the usual case.
- **Amended in fix round 2 (R2-1): a look forgets only the document it read.** Round 1's "a look that finds no
  challenge drops `challenge_doc`" also ran on an act's look, which checks only the page and not its frames. A captcha
  in a nested cross-site frame, counted by `snapshot`, was then dropped by any act and counted again by the next
  `snapshot` while it still showed (verifier S6: branch 4.0, before round 1's fix 2.0, main 4.0;
  `r2-verifier/probe-frame-*.txt`). Now a look with no challenge reads each looked-at document's identity, only while
  `challenge_doc` is set, and drops it only when one of them is the counted document. Same `DOC_JS` read in the
  isolated world, no new CDP method. A look at another tab no longer drops it either, so going back to the first tab's
  still-showing check does not count it again. A look whose identity read fails keeps `challenge_doc`: the read fails
  when the document is being replaced or its frame is gone, and a later document has a new identity, so it counts. Red then green:
  `rf2-coder/red.txt`, `rf2-coder/unit.txt`; real Chrome S6: `rf2-coder/probe-frame-*.txt`. Undo: restore round 1's
  `self.state.pop("challenge_doc", None)`.
- **Deferred at merge (gatekeeper): #214.** Four nits stay open: V3-1 (the frame-tab half of the forgetting loop has
  no test; mutant M3 survives, `r3-verifier/mutations.txt`), V3-2 ("only while `challenge_doc` is set" above reads
  rarer than it is: it stays set after the counted document is gone, until the next challenge), RV1-1 (two tab walks
  and a leaked loop variable in `check_challenge`) and RV1-2 (its docstring repeats DESIGN-abx.md). None changes what
  a user sees, and the last verifier and reviewer gates pass, so they did not hold the merge.

## `text` and `wait --text` read open shadow roots and the frames `snapshot` lists (2026-12-05, #167, burn-down loop 4, r1 coder)
- **What.** One page-text reader, `page.TEXT_JS`, run in the abx isolated world: `document.body.innerText`, then the
  text of each open shadow root, nested ones too. `text` prints it for the page, then for each frame `read_frames`
  lists (the frames `snapshot` lists: captcha/vendor frames are still never attached or read) under the frame's
  `- iframe "<name>" -> <url>` line, built by the helper `format_snapshot` uses (`page.iframe_line`). A frame with no
  text gets no line; `--max` caps the whole output. `wait --text` matches `TEXT_JS` on the page every 0.3 s; once that
  misses it also lists the frames and matches each one's text, listing them again when the page's frames change and
  otherwise after max(1 s, 9 x the last listing's time); a page with no rendered frame is never listed (rf1, below).
  No new CDP method: `Accessibility.getFullAXTree`, `DOM.describeNode`, `Target.attachToTarget`, `Runtime.evaluate`
  are what `snapshot` already sends for frames (TELLS B13, mitigation widened to `text`/`wait`).
- **Why the shadow-root rules.** `innerText` does not enter shadow roots, and a shadow root has no `innerText`, so the
  reader walks each root's children: an element with a box gives its `innerText` (on its own line unless it is
  inline), a `display:contents` element (a `<slot>`, a wrapper) its children's text, a text node its text only if it
  has a client rect. Without the box test a `<style>`'s CSS and a `display:none` host's content came through, since
  `innerText` of an element with no box is its `textContent`. Real Chrome 158:
  `evidence/issues/167-frame-shadow-text/r1-coder/spike/spike-shadow.txt` (main's `text` shows none of the shadow
  text; the reader keeps rendered, nested, `display:contents` and inline-mixed text, drops CSS, hidden hosts and
  `visibility:hidden`; slotted light text appears once, in the page's text), and `spike/spike-shipped-reader.txt`
  (the committed `TEXT_JS`, plus an `<svg>` icon, which has no `innerText`, beside text in a shadow root). Cost:
  ~2.8 ms a call against ~0.9 ms for `body.innerText` on a 20 000-element page, so the 0.3 s poll stays cheap.
- **Why frame and shadow text follow the page's text, not in place.** `innerText` gives no position for an iframe or
  a shadow host. Putting each frame under the snapshot's own `- iframe` line lets the agent match text to refs.
- **Why `wait` lists frames only after the page's text misses.** On the usual page (text in the page itself) `wait`
  sends exactly what main sent: no AX read, no attach (unit test
  `test_wait_lists_no_frames_when_the_page_has_the_text`). When it lists again: rf1, below.
- **Why no guard on the listing's AX read.** `wait` rides out navigations (its text reads return "not yet" on a CDP
  error). The AX read did not fail once in 76 reads every 50 ms across a 2 s pending navigation and its commit
  (`evidence/issues/167-frame-shadow-text/r1-coder/spike/spike-nav-ax.txt`), so no guard was added.
- **Why settle is unchanged.** The issue left it out unless a test shows the need, and #136 is open on settle.
- **Known limits.** Closed shadow roots stay unread (page script cannot reach them, isolated world included). Text in
  a frame nested in a captcha/vendor frame is never read, as in `snapshot`.
- **Undo.** Revert the fix commit: `text` and `wait --text` read `document.body.innerText` of the page only again.
- **rf1 coder: no listing on a page with no frame, and a bounded one elsewhere (r1-verifier V1 blocking, V2
  should-fix).** Reproduced at c025383 on local pages (`evidence/issues/167-frame-shadow-text/rf1-coder/repro.txt`):
  on a 16 000-element page with no iframe a 6 s `wait` froze it 4.7-5.0 s in ~1 s gaps (5 AX reads; main 0), `text`
  took 1.21-1.28 s (main 0.17-0.18 s); with 12 cross-site iframes a 5 s `wait` attached 61 times. "About once a
  second" bounded the rate of AX reads, not their share, once a read takes ~1 s. Now:
  - `listed_frames` first runs `page.FRAMES_SEEN_JS` in the page's isolated world and lists nothing, with no AX read,
    when it finds no rendered `<iframe>`/`<frame>` in the document or its open shadow roots. Hidden frames are left out
    because AX lists none of them (display:none, visibility:hidden, a hidden parent: `rf1-coder/spike-frames.txt`),
    and real pages carry hidden tracker iframes that would otherwise cost a listing for nothing.
  - `wait` lists again as soon as `FRAMES_SEEN_JS` changes, else after max(1 s, 9 x the last listing's time). The
    check gives one character per frame, `1` while its document is readable from the page and `0` once not, so a widget
    iframe listed while still its initial about:blank (in process) is listed again when its cross-site page commits
    and it moves out of process, instead of waiting out the slow periodic listing. The periodic listing stays for what
    the check cannot see (a frame added inside a frame, an aria-hidden toggle), and keeps the r1 test that lists a
    cheap page about once a second; 9x keeps the AX reads to about a tenth of a wait on a big page.
  - `read_frames` keeps each frame's Tab across listings in one command, keyed by (frame id, out of process): one
    attach and one isolated world per frame. A Tab whose AX read fails is dropped, so the next listing attaches anew.
  - Measured, 5 alternating trials each, main / r1 / rf1 (`rf1-coder/bench/summary.txt`): no-frame page, 6 s wait:
    page-logged stall (gaps > 250 ms) 0-337 ms / 4.57-5.11 s / 0-284 ms, median 0 / 4.66 s / 0, AX reads 0 / 5 / 0;
    `text` 0.15-0.17 / 1.20-1.34 / 0.15-0.19 s. Same page plus one cross-site iframe, 6 s wait: stall 0 / 4.4-4.9 s / 0.79-0.94 s (the
    one listing); `text` 0.16-0.17 / 1.21-1.54 / 1.24-1.30 s. 12 iframes, 5 s wait: attaches 1 / 61 / 13. Late widget
    iframe on the big page: found 1.03-1.33 s after it is added (r1 1.25-1.60; main never); one that stays
    about:blank 1.5 s first: 1.17-1.31 s after its src is set (r1 0.24-1.26; main never). Page text that arrives late
    on the big page: returned at the first page-text poll after it in every main and rf1 trial, 0.10-0.35 / 0.13-0.37
    s; the spread is poll phase (`rf1-coder/bench/latency-phase.txt`).
  - Accepted cost: a page with a rendered iframe still pays one AX read per `text` and per `wait` listing (~0.9 s on
    the 16 000-element page), as `snapshot` does; that is what reading the frames costs (TELLS B14).
  - New known limit: an iframe inside a closed shadow root on a page with no other rendered frame is not read by
    `text` or `wait` (page script cannot see it, nor `window.length`: `rf1-coder/spike-frames.txt`); `snapshot` still
    lists it. An aria-hidden iframe costs a listing that finds nothing.
  - Undo: revert 7e9bc3c (the fix) and 0c8a176 (its tests and `FRAMES_SEEN_JS`).

## Harness focus checks: every new-tab click gated, front restored by PID (2026-12-06, #168, burn-down loop 4, r1 coder)
- `stealth-check/t_abx.py` step 14 is now `check_focus(launch_end)`, moved verbatim first (commit c06b6ee) so the
  tests can drive main's logic on recorded-shape data. Every `click` whose output has `new tab:` (step 8 and both #106
  leave-guard clicks) is left out of the gating "no focus steal" list, gets its own INFO line naming the command, and
  its own "frontmost app restored after new-tab click" line. No new-tab click at all still FAILs that check, as before.
  Replay of the recorded #106 run with Chrome frontmost during each new-tab click: main's logic FAILs
  `stolen during=['click e8', 'click e8']`, the branch passes (`evidence/issues/168-newtab-focus-checks/r1-coder/`
  `replay-main-logic.txt`, `replay-branch.txt`).
- The harness restores the app recorded before launch with abx's `chrome.frontmost()` and `chrome.activate_cmd()`,
  so by PID when it is the operator's Chrome (same bundle id as the test Chrome); its own `front_info()` copy and the
  `open -b` call are gone. Trade-off: the monitor now shares abx's lsappinfo parsing (`chrome.parse_front`, unit
  tested in `test_focus.py`) instead of an independent copy.
- Not in the issue's proposal: `HARNESS_RESTORES` records each time the harness itself gives the front back before a
  command, and a restore within 1 s after a new-tab click fails that click's restored check. Why: the harness restores
  right after the click returns, so the 0.7-1.0 s samples showed the restored app whether or not abx gave the front
  back. Once the harness restores by PID that holds on every machine, and the check could no longer fail. Replay with
  Chrome left in front after a click until the harness restore: main's logic PASSes, the branch FAILs that click
  (`replay-main-logic.txt`, `replay-branch.txt` `--left N`). Undo: drop `HARNESS_RESTORES` and `by_harness`.
- Test change (needs the r1 verifier's ruling): every changed line is in the harness `stealth-check/t_abx.py` after
  the tests commit 8c18cf0 (`r1-coder/tests-diff.txt`); `abx/tests` changed by additions only (`test_it_focus.py`).
- Not exercised: an unlocked run where the operator's Chrome is frontmost and really comes back by PID (screen locked,
  `r1-coder/screen-state.txt`); left for #158 as the issue says. Undo for the whole change: revert the PR.

## #168 test-change ruling: `t_abx.py` focus checks and front restore (2026-12-06, burn-down loop 4, r1 verifier)

Ruled by the r1 verifier (not the coder), against the tests commit `8c18cf0`. `abx/tests/` gained
`test_it_focus.py` only (additions); every removed or changed line is in the integration harness
`stealth-check/t_abx.py`, commits `c06b6ee` and `ccc45c1`, no merges (`r1-verifier/tests-diff.txt`). **Accepted**, all:
- `c06b6ee`: step 14 moved verbatim into `check_focus(launch_end)`; the only lines that are not a move are the `def`, the
  call and two blank lines (`r1-verifier/move-verbatim.txt`).
- `front_info()` deleted and its three callers use `chrome.frontmost()`: the same (pid, bundle) from one `lsappinfo info`
  call, parsed by abx's unit-tested `chrome.parse_front`. The run prints the same `frontmost before launch` line.
- `restore_front_if_chrome`: `open -b PRE_FRONT["bundle"]` became `chrome.activate_cmd(pid, bundle)`, still `open -b`
  for any other app and by PID only for another Chrome (the issue's point 2); its guard moved from the bundle to the pid.
- `newtab_cmd` (first new-tab click) became `newtabs` (every one): two more clicks leave the gating steal list, but each
  is now held to its own gating "restored after new-tab click" line (one became three), which also fails when the
  harness, not abx, put the front back within 1 s. No click without a new tab is exempted, and no new-tab click at all
  still FAILs. Not a weakening: on 9 recorded unlocked runs main's and the branch's step 14 give the same statuses
  (`r1-verifier/replay-unlocked-compare.txt`); on the same abx code the branch keeps every check main passes
  (`r1-verifier/regression-compare.txt`).
Evidence: `evidence/issues/168-newtab-focus-checks/r1-verifier/`. Undo: revert `ccc45c1` and `c06b6ee`.

## Harness focus checks fail on samples with no front pid (2026-12-06, #168, burn-down loop 4, rvf1 coder)
- R168-1 (r1 review, should-fix): the focus monitor reads abx's `chrome.frontmost()`, the function abx uses to decide
  whether to restore the front. If it loses the pid, abx stops restoring and every harness sample has front pid None,
  and the no-steal and restored-after-new-tab checks passed on samples that saw no app
  (`evidence/issues/168-newtab-focus-checks/rvf1-coder/repro-before.txt`: 0 gating FAILs).
- `check_focus` now gates "no focus steal" on more than 10 samples that carry a front pid (was: more than 10 samples
  taken) and prints that count, and each "restored after new-tab click" line needs at least one pid in its 0.7-1.0 s
  window (`any(after)`, was `bool(after)`). The same blind samples now FAIL both (`repro-after.txt`). On 9 recorded
  unlocked runs every sample carries a pid and the statuses are unchanged (`replay-unlocked-compare.txt`).
- Left alone: the launch check (`fp != cp` after `abx open`) reads `chrome.frontmost()` once. A blind `frontmost()`
  also blinds the monitor for the whole run, so the no-steal gate already fails that run.
- Test change (needs this round's verifier's ruling): `stealth-check/t_abx.py` lines 784 and 799 changed in 313acb1;
  `abx/tests/test_it_focus.py` gained one test, additions only (`rvf1-coder/tests-diff.txt`). Undo: revert 313acb1.

## #168 test-change ruling: `t_abx.py` focus checks need a front pid (2026-12-06, burn-down loop 4, rvf1 verifier)

Ruled by the rvf1 verifier (not the coder), for the fix wave `a2c720a..3ba5e23`, no merges
(`evidence/issues/168-newtab-focus-checks/rvf1-verifier/tests-diff.txt`). `abx/tests/test_it_focus.py` gained one test,
additions only. Two changed lines in the harness `stealth-check/t_abx.py` (313acb1). **Accepted**, both:
- No-steal gate `len(SAMPLES) > 10` became `seen > 10`, where `seen` counts samples whose front pid is set. `seen` is at
  most `len(SAMPLES)`, so the new condition implies the old one: the check can only fail more often, never less.
- Restored-after-new-tab gate `bool(after)` became `any(after)`. `any(after)` implies `bool(after)`, so again only a
  stricter condition. A window whose samples are all None now FAILs instead of passing.
Not a weakening: pid-less samples give 2 gating FAILs where the old harness gave 0 (`rvf1-verifier/repro-blind.txt`);
the new test is red on the old harness and on each one-line revert (`rvf1-verifier/test-pinned.txt`); on 9 recorded
unlocked runs every sample carries a pid and all statuses are unchanged (`rvf1-verifier/replay-unlocked-compare.txt`).
Undo: revert 313acb1.

## #168 gatekeeper: merged before the loop cap with two nits deferred (2026-12-06, burn-down loop 4)
- Last verifier (rvf1, round 3) pass; last reviewer (r2) pass-with-fixes with one should-fix, R168-3: `REPORT.md` and
  the PR body said the R168-1 harness lines awaited a ruling that the rvf1 verifier had already made. It touched only
  the report, so the gatekeeper fixed it while writing `REPORT.md` and the PR body instead of a coder fix wave.
- Two nits stay open and are deferred to #222: V168-2 (identical `click e8` details) and R168-2 (restore test takes its
  expected argv from `chrome.activate_cmd`). Neither changes what a check decides, and nits do not get a fix wave.
- The three focus checks were NOT-EXERCISED on the final code (screen locked); left for #158 as the issue says.
  Evidence: `evidence/issues/168-newtab-focus-checks/gates.txt`, `rebased-tests.txt`, `REPORT.md`. Undo: revert the
  squash commit of PR #221.

## `press` sends Mac editing commands, and no text with Alt, Control or Meta held (2026-12-06, #169, burn-down loop 4, r1 coder)
- What: the main key's down of `abx press` carries `commands` from `human._MAC_COMMANDS`, the editing commands macOS
  binds to the chord as Playwright's `macEditingCommands` lists them, `insert*` dropped as Chrome drops them. Enter and
  Space carry `text` only when no modifier but Shift is held; otherwise the down is a `rawKeyDown` with no text, so no
  `keypress`. `type --clear` reads its `selectAll` from the same table. No new CDP method: `commands` is a parameter of
  the allowlisted `Input.dispatchKeyEvent`, which `type --clear` already sent.
- Why: without the commands Blink ignores Cmd chords (`Meta+ArrowUp` printed ok and moved nothing), and the text made
  the page see a `keypress` with the Cmd/Ctrl/Option flag set (TELLS C19). Measured before/after on headless Chrome 158
  with the same page: `evidence/issues/169-mac-editing-commands/r1-coder/repro-main.txt`, `repro-branch.txt`.
- Rows: every Playwright row for the keys the issue lists (Backspace, the arrows, Home, End, PageUp, PageDown), Control
  rows included: the issue's "plain/Shift/Alt/Meta" left them unnamed, but they are in the same table and Chrome on a Mac
  sends them when the chord reaches it. Checked against patchright 1.64.4's source by `r1-coder/table_check.py` (55 rows,
  MATCH). Left out: the Escape and Tab rows (`cancelOperation`, `complete`, `selectNext/PreviousKeyView`); the issue does
  not list those keys, and whether Blink acts on those commands is unmeasured. Undo: add them to the table.
- Option chords follow the issue and Playwright: `Alt+Enter` and `Alt+Space` send no text. On a Mac `Option+Space`
  types a no-break space (a keypress with U+00A0); abx sends none. Unmeasured with a real keyboard; TELLS C19 residual.
- Plain keys now carry commands too (`ArrowLeft` `moveLeft`, `Home` `scrollToBeginningOfDocument`, ...). Plain
  ArrowLeft, ArrowUp, ArrowDown, Backspace, PageUp and PageDown do what they did before (`r1-verifier/compare.txt`).
  Home and End do not, in a focused field (corrected in the rf1 fix wave; r1 said they were unchanged, but its repro
  pressed End only with the caret already at the end): as on a Mac they scroll the page and move the caret only when
  nothing scrolls, and `Shift+Home`/`Shift+End` select to the start/end of the whole text, not the line. `press End`
  in a textarea with the caret at 3: main caret 3->10, branch caret stays 3 and scrollY 0->5324; `Shift+End` there:
  main selects 3-10, branch 3-22 (`r1-verifier/home-end-change.txt`, `rf1-coder/homeend-compare.txt`). Kept, because
  they are macOS's bindings as Playwright lists them and the issue lists the Home/End rows; SKILL.md sends agents to
  the Meta chords for the caret in a field. Undo: drop the `Home`, `End`, `Shift+Home`, `Shift+End` rows and their
  `test_human.py` rows.
- Integration checks run on a new page, `stealth-check/www/keys.html`, without `probe.js`: a key that scrolls the page
  has no wheel before it, which the probe's C7/C11 check counts as a programmatic scroll.
- Tier high (input behaviour). The design note is `evidence/issues/169-mac-editing-commands/INTENT.md`; this role cannot
  spawn a fresh design reviewer, so the r1 verifier and reviewer are its first independent readers.
- Tests: commit 4e2a186 adds lines only (`abx/tests/test_human.py`, one `abx/tests/CONTRACT.md` paragraph,
  `stealth-check/t_abx.py` three checks and `check_mac_keys`); nothing under `abx/tests` or in `t_abx.py` changed after
  it (`r1-coder/tests-diff.txt`). Undo: revert the fix commit, then 4e2a186.

## `type` appends to what a field holds; chord keys go out 50-120 ms apart (2026-12-06, #170, burn-down loop 4, r1 coder)
- What: after the click and the focus check, `abx type` without `--clear` asks the page `END_KEY_JS` which chord puts
  the caret at the end of the text the focused field (open shadow roots crossed, `:read-write`) already holds, and
  sends it before the text: `Meta+ArrowRight` (`moveToRightEndOfLine`) in a text, search, url, tel, email, password or
  number input and in any `role=combobox` field, `Meta+ArrowDown` (`moveToEndOfDocument`) in a textarea or
  contenteditable, nothing when the field is empty or a date/time input. An empty field gets only the text's keys, as
  before. No new CDP method: `Input.dispatchKeyEvent` and its `commands` parameter are already in use.
- Why: the click point is random inside the inner 60 % of the box, and the caret goes where it lands, so main typed
  into the middle of a prefilled value and printed ok. Same commands through the real CLI on `www/fields.html`, main vs
  branch (`evidence/issues/170-type-appends/r1-coder/repro-compare.txt`): main scrambled the input, the textarea, the
  contenteditable and the combobox in 3 of 3 runs, and SKILL.md's type / press Enter / type recipe in 3 of 3; the
  branch appended in every run.
- Deviation from the issue's proposed fix (Cmd+ArrowDown everywhere): a one-line field gets Cmd+ArrowRight. Both reach
  the end of one line (`r1-coder/stepcheck.txt`), but an ARIA combobox, the usual search box with suggestions, takes
  ArrowDown to move to a suggestion (the WAI-ARIA APG combobox pattern) and its handler may not look at metaKey: on a
  page that follows the pattern, Cmd+ArrowDown replaced the value with a suggestion, Cmd+ArrowRight moved the caret
  to the end (`stepcheck.txt` rows `cbin`, `cbta`; t_abx.py "type: three runs into an ARIA combobox …"). How real
  sites' comboboxes treat Cmd+ArrowDown is not measured (no real site in this loop). A textarea built as a combobox
  gets Cmd+ArrowRight too, which ends its current line only: a multi-line value there may still get text mid-way.
  Undo: return `Meta+ArrowDown` for every field in `END_KEY_JS`.
- Left out: date/time inputs. An arrow steps them (Cmd+ArrowDown: date 2026-12-07 -> 2026-11-07, time 10:30 ->
  09:30; `stepcheck.txt`) and they have no free caret; they keep main's behaviour, and SKILL.md says to use `--clear`
  there. Number inputs are in: Cmd+ArrowDown steps them (57 -> 56) but Cmd+ArrowRight keeps the value and a typed
  digit lands at the end (57 -> 579, `stepcheck.txt`). Contenteditable is in although the issue measured only an input: the same bug
  reproduced there on main, and Cmd+ArrowDown moved the caret to the end of the editing host.
- Timing: `Tab.keys` is the chord sender, and its default gap (15-45 ms) was the cause of the short `--clear` keys;
  `press` had passed 50-120 ms by hand. The default is now 50-120 ms, `press` drops its argument, and `type_text`
  passes 15-45 ms for the Shift lead and release around a character, which keep main's timing (the character's own
  dwell is `key_timings`'s 50-120 ms). Page-measured, `--clear`'s KeyA and Backspace were held 42.0 and 24.4 ms on
  main, 82.3 and 94.3 ms on the branch (`repro-compare.txt`); the exact check is the unit test on a clock only abx's sleeps move (the page's
  timestamps include CDP round trips). Undo: restore the default and `press`'s argument.
- Tier high (input behaviour). The design note is `evidence/issues/170-type-appends/INTENT.md`; this role has no
  subagent tool, so the r1 verifier and reviewer are its first independent readers.
- Tests: commit c51947c adds lines only (`abx/tests/test_type.py`, `stealth-check/t_abx.py` five checks and
  `check_type_appends`, `stealth-check/www/fields.html` five fields); nothing under `abx/tests` or in `t_abx.py`
  changed after it (`r1-coder/tests-diff.txt`). Undo: revert the fix commit 8941d96, then c51947c.
- Fix wave rf1 (verifier r1 V1, should-fix): Chrome's `moveToRightEndOfLine` goes to the line's visual right end,
  which in a right-to-left field is the start of the text, so `type` prepended there. `END_KEY_JS` now returns
  `Meta+ArrowLeft` (`moveToLeftEndOfLine`, already in `_MAC_COMMANDS`) for a one-line field or combobox whose computed
  CSS `direction` is `rtl`. Computed `direction`, not the verifier's suggested `:dir(rtl)`: it was the one property
  that matched where Meta+ArrowRight put the caret in all 11 fields of `rf1-coder/www/dir.html` (dir attribute,
  inherited dir, CSS-only `direction:rtl`, dir=auto with Hebrew, Latin or digits, `unicode-bidi:plaintext`, an rtl
  combobox), and `:dir(rtl)` misses the CSS-only field. Before: every rtl field 0/3 (`rf1-coder/repro-before.txt`);
  after: all 11 fields 3/3 (`rf1-coder/repro-after.txt`). No new CDP method or key class: the same chord #169 sends
  for `press Meta+ArrowLeft`. Tests: commit da9036c adds lines only (one t_abx.py check, two fields in
  `www/fields.html`). Undo: revert the fix commit, then da9036c.
- Gatekeeper (merge): merged with the r1 reviewer's nits R1-R4 and the r1 verifier's nit V2 open. The loop cap was
  not reached and no should-fix was open, so the merge rule held without another fix wave; the nits are #231. Found
  along the way and filed, not caused by this PR: #227 (real-site combobox check, needs-user), #228 (chip
  contenteditable drops text with ok, main too), #229 (click-to-first-key gap), #230 (SKILL.md Meta+Arrow in rtl).
  Undo: reopen #170 and work #231 as a fix wave.

## A tab that closes continues in its opener (2026-12-06, #146, burn-down loop 4, r1 coder)
- What: when the agent's tab closes without abx closing it, abx continues in the tab that opened it. (1) During an
  act (a picker's `window.close()` in its click handler), the act prints `closed tab: <url>` and ends in the opener
  with its `url=` line. (2) Gone by the next command (a late `window.close()`, the user choosing "Leave" after `back`
  handed a "Leave site?" to them, a close slower than `back`'s 2 s wait, or the user closing it), that command prints
  `closed tab: <url>` and runs in the opener. A new window opens only when no opener is open. No new CDP method.
- Why: main took 26.1 s for the closing click (`settle: timeout`, `url=?`), its next snapshot was `about:blank` in a
  new window and `back` refused; a late close left `text` empty and added a window (pages 4 -> 5). The branch: 1.1 s,
  `closed tab:` and the opener's `url=`, next snapshot the opener with the picked seat and the typed notes; late
  close, `closed tab:` then the opener's text, pages 3 -> 3. Same `repro.py` both times
  (`evidence/issues/146-closed-tab-opener/r1-coder/repro-main.txt`, `repro-branch.txt`).
- Signal for "the tab closed": Chrome's error code -32001 ("Session with given id not found.") on the page's own
  session, which `Tab.send` turns into `TabClosed`, an exception that is not a `CDPError`. Chrome sends it on every
  call after `Target.detachedFromTarget` (`repro-main.txt`, spike). Rejected: the `Target.detachedFromTarget` event
  (an event name is a token the allowlist scan in `test_allowlist.py` would need added, for no gain), and asking
  `Target.getTargets` on each failed read (extra browser calls on every navigation). An out-of-process frame's
  session going away (the iframe was removed) stays a `CDPError`: only the page's own session decides.
- State: the agent state keeps `opener` (Chrome's `openerId` for the current tab) and `url`, written when abx makes a
  tab current (`switch_to`, from `Target.getTargets`); `url` is also written at the end of each command from the URL
  it read. A chain closes back one tab at a time because continuing in the opener records the opener's own
  `openerId`; no list is kept. A state file from before this change has no `opener`: a closed tab then opens a new
  window, as on main. Undo: revert the fix commit (the extra keys are ignored by main).
- Deviation from the issue's suggestion: at the start of a command (`attach`), abx prints only `closed tab: <url>`, not
  also the opener's `url=` line. The `new tab:` line `attach` prints for a late tab is one line too. An act already ends
  with `url=`, and `snapshot` with its header, so a second `url=` line there would only add noise. SKILL.md says the
  agent is back in the tab that opened the closed one. Undo: append the opener's location in `attach`'s branch.
- `back`'s exit-3 message now reads `this tab did not close: it asks before leaving ("Leave site?"), or it is slow to
  close — …` (#146 item 2). The wait stays 2 s: no slow close was reproduced, and a tab that closes later is now
  handled by the next command.
- R106-1: `back` re-reads the history inside the act, after the pacer's wait. Residual, not handled: if the page goes
  back to its first entry by itself during that wait, `currentIndex - 1` is -1 and `back` goes to the last entry. Not
  observed; it needs a page that navigates back on its own mid-wait. Undo: move the read back above `act`.
- R106-2: the visibility scaffolding in `test_back_close.py` (`FakeTab.visible`, its `read` branch, the fixture
  setattr) stays. It is what makes `test_opener_reported_hidden_after_the_close_still_continues_there` fail if a
  visibility check comes back, which is what its docstring says it guards. No test line changed.
- Out of scope: a non-act command (`snapshot`, `text`, `wait`, `screenshot`) whose tab closes while it runs ends with
  `error: TabClosed: …` (exit 1); the next command continues in the opener.
- Tier standard (`evidence/issues/146-closed-tab-opener/INTENT.md`, design note there). Tests: commit 3d15ce5 adds
  lines only (`abx/tests/test_tabs.py`, `test_back_close.py`, new `test_tab_closes.py`, `stealth-check/t_abx.py` checks
  131/132 and `check_self_close`, pages `www/selfclose.html`, `selfclose-popup.html`); red run `r1-coder/red.txt`.
  TELLS B11 residual (a) now also names this path. This role has no subagent tool, so Comment Sicko
  (`no-comments`) did not run; the r1 reviewer reads the comments.
- Test change needing the r1 verifier's ruling (test-change rule): `stealth-check/t_abx.py` check 132, one line
  changed after the tests commit 3d15ce5. `header(n).startswith(opener)` read output line 1, which on that snapshot is
  the `closed tab:` line `attach` prints before the `<url> · <title>` header (as it prints `new tab:`; SKILL.md "After
  `ok` (and any `new tab:` line) comes `<url> · <title>`"). It became `n.out.splitlines()[1:3] == [f"closed tab:
  {popup}", f"{opener} · Seat"]`, which asserts the same header and also the line order, replacing the looser
  `closed tab:` anywhere in the output. Evidence: the full run failed only on that line, with every behaviour in the
  raw transcript (`r1-coder/integration.txt`, `integration-run/transcript.txt`, the snapshot after `click e36`). The
  corrected check passes on the fix (`r1-coder/self-close-only.txt`) and fails on main's code
  (`r1-coder/self-close-only-main.txt`). Undo: restore that line from 3d15ce5.

## #146 test-change ruling: `t_abx.py` check 132 reads the header after `closed tab:` (2026-12-06, burn-down loop 4, r1 verifier)

Ruled by the r1 verifier (not the coder), against the tests commit `3d15ce5`. The tests commit adds lines only; after it,
`abx/tests/` is untouched and one line of `stealth-check/t_abx.py` changed, in `3fc62ab`, no merges
(`evidence/issues/146-closed-tab-opener/r1-verifier/tests-diff.txt`). **Accepted**:
- `f"closed tab: {popup}" in n.out and header(n).startswith(opener)` became
  `n.out.splitlines()[1:3] == [f"closed tab: {popup}", f"{opener} · Seat"]`. The new line implies both old conditions'
  intent and more: `closed tab:` must be line 1 (not anywhere), and the header must equal `<opener> · Seat` (not only
  start with the opener URL). The old pair could not both hold for any output where `attach` prints its line before the
  snapshot, which is where `attach` already prints `new tab:` (SKILL.md: "After `ok` (and any `new tab:` line) comes
  `<url> · <title>`"); it pinned an output order, not a behaviour. Not a weakening: the check still fails on main's code
  (`r1-coder/self-close-only-main.txt`) and passes at the branch head in this round's own integration run
  (`r1-verifier/integration.txt`).
Undo: restore that line from `3d15ce5`.

## #146 rf1: an act cut off by its tab closing is an error; a read command says the tab closed (2026-12-06, burn-down loop 4, rf1 coder)
- What (V146-1, blocking): the line between "abx was still sending the action" and "the action was sent and its page
  closed the tab" is the act's settle. `TabClosed` caught in `Run.settle` continues in the opener and the act ends `ok`
  as in r1 (the picker case). `TabClosed` that escapes `fn` before its settle (`type` mid-text, a pointer move the user
  cut short, a reply refused for the up event of a click or key) still switches to the opener and prints
  `closed tab: <url>`, but the act ends exit 1 `error: the tab closed before <command> finished: it may have happened
  in part or not at all; snapshot to check`. abx cannot know how much reached the page, so it never claims `ok`.
- What (V146-2, should-fix): `TabClosed` that reaches `Run.main` (a read command such as `wait`, or an act's reads
  before its action or after its settle) prints `error: this tab closed; the next command continues in the tab that
  opened it (a new window if that is closed too)`, exit 1, no screenshot (the tab is gone), instead of
  `error: TabClosed: Runtime.evaluate: Session with given id not found.` Both errors are in SKILL.md's error list.
  This supersedes the r1 coder's "Out of scope" bullet above.
- Why: before the fix, at 53a9696, `abx type <Code> hello` into a tab whose input handler closes it at two characters
  printed `ok`, `closed tab:`, the opener's `url=`, and the page got `he`; `wait` printed the internal exception
  (`evidence/issues/146-closed-tab-opener/rf1-coder/repro-before.txt` S7, S8). Red unit run on the tests commit:
  `rf1-coder/red.txt`.
- Rejected: (a) treating only a refused `Input.*` call as cut off: `type`'s focus reads sit between the click and the
  first key, so a close there would end `ok` with nothing typed; (b) moving each command's settle out of its `fn` into
  `act`: eight commands change (one, `scroll`, has no settle) to draw the same line.
- Residuals, conservative (never a false `ok`): `type` and `scroll` have no settle, so a tab that closes after their
  last input was acknowledged but before the act reads the url ends with `error: this tab closed; …` though the input
  all arrived (before this round: `error: TabClosed: …`, same path). A page that closes its tab on mousedown or keydown,
  so that the matching up event is refused, is reported as cut off.
- Tests: commit a406ec4 adds lines only (`abx/tests/test_tab_closes.py`: `CodeField`, `ClosesWhileWaiting`, two
  tests). Undo: revert the rf1 fix commit; the two tests then fail.

## #146 gatekeeper: left open for one fix wave on R2-1 (2026-12-06, burn-down loop 4)
- What: PR #232 is left open and ready (not draft, not merged). The merge rule's four conditions hold at `3400951`
  (no blocking finding or failed check; the r2 reviewer read the final diff; 604 unit tests pass with nothing to merge
  from `origin/main`; REPORT.md exists), but the r2 reviewer's R2-1 is a reproduced `should-fix` and the loop cap is
  not reached, so by the merge rule it goes to a fix wave first. R2-1: after a self-closing tab, `act` reports the
  opener's old HTTP status as its own (`evidence/issues/146-closed-tab-opener/r2-review/repro-status-branch.txt`).
- Why: deferring a reproduced, user-visible should-fix is what the rule allows only at the cap; the gatekeeper writes
  no code. Next: one coder round on R2-1 (nits R2-2, R2-3 if cheap), narrowed re-verify, one reviewer round.
- No test-change ruling needed: the only changed test line (check 132) is ruled above; nothing new since.
- Undo: merge PR #232 as it stands and file R2-1 as a follow-up. Evidence:
  `evidence/issues/146-closed-tab-opener/REPORT.md`, `gates.txt`.

## Profile settings are checked once: a non-numeric `ABX_PORT` is exit 2, the profile dir is absolute (2026-12-06, #172, burn-down loop 4, r1 coder)
- `profile_settings` checks `ABX_PORT` with `str.isdecimal()` once, before the name branch, so both branches share
  it. `isdecimal`, not the named branch's old `isdigit`: `isdigit` accepts superscript digits (`9²22`) that `int`
  rejects, so a named profile with that port crashed too. A non-numeric `ABX_PORT` with a name now says `is not a
  port number` instead of `contradicts profile`; both are exit 2. Undo: revert the fix commit.
- `Path(profile).expanduser().absolute()`, not `resolve()`: every absolute dir reaches Chrome exactly as before
  (`t_abx.py` and `t_profiles.py` argv checks, existing `Run.profile` tests), and only a relative one changes, to
  abx's cwd, the dir the everyday-Chrome guard already checked. Main handed Chrome the relative path, and Chrome
  (started by `open`) runs in `/`: from a scratch cwd, the default data dir spelled relative to `/` passed the guard
  and named the everyday dir from Chrome's cwd (`evidence/issues/172-port-profile-boundary/r1-coder/repro-main-relative.txt`).
- Deviation from the issue's proposed fix: `check_profile` keeps its `resolved()` calls. They also make a symlinked
  or firmlinked dir equal to its target; without them `test_match_prints_nothing[symlink]` fails
  (`r1-coder/deviation-check-profile.txt`).
- An empty `ABX_PROFILE` or profiles.json `dir` is exit 2 (r1 verifier V1, fix wave rf1). `Path('')` is `.`, so
  `absolute()` made abx's cwd the profile and a real Chrome wrote `Default/` there
  (`r1-verifier/real-chrome-branch.txt`); main passed `.` to a Chrome running in `/`. Exit 2, like an empty
  `ABX_PORT`, rather than falling back to `~/.agent-chrome`: an empty value is a mistake to report, not a request
  for the default (`rf1-coder/repro-after-cli.txt`). Undo: revert the rf1 fix commit.
- A relative profiles.json `dir` is joined to `$ABX_HOME`, the folder that holds profiles.json, not abx's cwd
  (r1 review RV1, fix wave rvf1). A named profile is one set of logins: with the cwd rule, `--profile work` with
  `{"dir": "work-chrome"}` was `<repoA>/work-chrome` from repoA and `<repoB>/work-chrome` from repoB
  (`r1-review/named-relative.txt`). The join comes before the `ABX_PROFILE` contradiction check, so an
  `ABX_PROFILE` of `$ABX_HOME/work-chrome` matches. Joined, not refused: refusing a relative `dir` would turn the
  named case of `test_relative_dir_is_taken_from_the_working_directory` red (a changed test needs a ruling), and
  a path relative to its config file is the common convention. That named case still passes because its cwd is
  `$ABX_HOME`; its name now describes only the `ABX_PROFILE` case, and it is left as is (a coder does not edit
  tests). Absolute and `~` dirs are unchanged (`rvf1-coder/`). Undo: revert the rvf1 fix commit.
- Out of scope, filed as #238: a port outside 1-65535 still reaches `ensure`, where `ws_url(99999)`
  raises an `OSError` and so launches Chrome (measured, `r1-coder/out-of-scope-edges.txt`; inferred, not run: that
  Chrome never answers on the port).
- Deferred at the gatekeeper (merged with nits open, none blocking or should-fix): r2 review nits RV2-1 (the named
  case of `test_relative_dir_is_taken_from_the_working_directory` passes only because its cwd is `$ABX_HOME`) and
  RV2-2 (`profile` is a str or a Path by branch) go to #238, which edits the same function. A `~name` profile dir
  crashing `expanduser` (on main too, `rvf1-coder/out-of-scope-tilde.txt`) is #239. Undo: reopen as part of #172.

## `chrome_pid` asks `lsof -b` and gives up after 2 s (2026-12-06, #173, burn-down loop 4, r1 coder and gatekeeper)
- The issue proposed `lsof -b -w`; `-w` is left out. `man lsof`: "The -t option selects the -w option", and the
  output is the same with or without it (`evidence/issues/173-lsof-timeout/r1-coder/lsof-man-b.txt`,
  `r1-coder/lsof-flags.txt`). Undo: add `-w` to the argv in `chrome.chrome_pid`.
- A timeout returns None, which both callers already handle: no profile-mismatch warning and no focus restore for
  that call. The cost during a stall (a fresh launch stays frontmost; 2 s per call) is deferred to #242. The same
  lsof call in `stealth-check/t_profiles.py` is #241.
- Gatekeeper: merged in round 1, before the loop cap. Last verifier and reviewer gates pass with nits only; no test
  line removed or changed, so nothing to rule. Nits V1/R1 (timeout wording) and V2 (a 2.0 s figure cited to a file
  without it) touched only the report, so the gatekeeper fixed them in `REPORT.md` and the PR body. The focus checks
  were NOT-EXERCISED (screen locked) and the diff changes `chrome_pid`, which `restore_front` calls. Evidence:
  `evidence/issues/173-lsof-timeout/gates.txt`, `rebased-tests.txt`, `REPORT.md`. Undo: revert the squash commit of
  PR #240.

## A click point under a fixed or sticky bar is wheeled toward the middle (2026-12-06, #174, burn-down loop 4, r1 coder)
- `Tab.click_node`: when the point is in the viewport but the hit test lands on something else, abx wheels the
  element toward the middle of the innermost scroll container or frame around it (else the page) with the existing
  `_wheel_toward` (C7/C11 wheel steps), re-measures and hit-tests again, as a person scrolls a result out from under a
  sticky header or a "Continue" bar. Main refused at once (`evidence/issues/174-sticky-bar-click/r1-coder/repro-main.txt`
  vs `repro-branch.txt`). No new CDP method.
- Refused at once, no wheel: the hit node spans its frame's viewport (`SPANS_JS`, a backdrop: D9 unchanged), or the
  browser hits the same node at the click point's x on the wheel area's middle row, where a wheel would bring the
  point (a cover no wheel can clear: a mid-screen dialog, or an overlay on the element once one trip has brought it
  there). Refused with the cover's reason, not `off-screen`: the last wheel left the point under the same cover (end
  of the page, or a cover that moves with the element). Before each such wheel the pointer goes to a random point on
  that middle row, so it never rests on the strip under a page-level bar that overlaps a pane and sends the wheel to
  the page instead of the pane.
- A cover in a frame around the element's (a same-origin iframe under the page's sticky header) is judged in that
  frame, as what covers the `<iframe>` there, the way an out-of-process frame already was, and named by that frame.
  It is wheeled with the pointer over the cover itself, so the frame that scrolls gets the wheel event: over the
  element's frame, a frame that cannot scroll chains the scroll to the page, which then scrolls with no wheel event
  of its own (the C7/C11 probe signature; measured at e8ddcee, `rf1-coder/repro-branch-e8ddcee.txt` B2,
  scrollNoWheel=2; r1's out-of-process path put the pointer in the frame box the same way). Still refused at once, as
  on main: a cover in a frame that is neither the element's nor around
  it (`covered by iframe`, `covered (by something outside its frame)`), or a hit in a frame around it that lands on
  the `<iframe>` itself. Not measured: whether Chrome reports a cross-site (out-of-process) iframe bar as its
  `<iframe>` element in this frame, which would be wheeled like any bar.
- rf1 (verifier r1 V1-V3, `evidence/issues/174-sticky-bar-click/r1-verifier/repro-branch.txt` B2, B4, B5): r1 refused
  without a wheel when the point was within a quarter of the area's height of its middle (a header taller than a
  quarter of the viewport), kept a pointer resting on the bar inside the pane's box (the pane never moved), and
  refused every cover from a frame around the element's at once. The landing hit test, the pointer on the middle row
  and the frame-around rule replace those three. Proof: `rf1-coder/repro-branch.txt`.
- rf2 (verifier r2 R2-1, `r2-verifier/repro-branch.txt` C1): a same-origin frame that cannot scroll, under its own
  fixed bar, carries the bar along with the element on every wheel (each chains to the page), so the box kept moving
  and only the page's top stopped it: 10 wheels, the page scrolled 500 to 0, then main's refusal. The stop is now
  "the same cover as at the last wheel", which also covers the box that stopped moving. Not the verifier's suggested
  "no nearer the middle": once the frame's box runs past the viewport edge its visible middle moves half as far as the
  element, the distance shrinks, and the page still scrolled to its top (`rf2-coder/gap-rule-trace.txt`).
- Cost: `name_cover`'s AX read now runs on each covered pass, and each wheel pays one more hit test, so a click under
  a bar pays one AX read and two hit tests before its wheel (main paid the same read to refuse).
- Undo: revert the #174 squash commit; `cover()` keeps its string contract, so only `click_node`, `hit_at`,
  `hit_cover`, `name_cover`'s return and `_wheel_toward`'s `cover` change. rf2 alone: revert its fix commit.

## `open` refuses a URL with no scheme or no site (2026-12-06, #176, burn-down loop 4, r1 coder, rf1)
- The `open` argument has `type=url_arg` (abx/abx/cli.py): it keeps a URL only when `urlsplit(url).scheme` is
  non-empty and so is `pace.domain_of(url)` or the scheme is `about`, `data` or `file`, else argparse prints
  `abx open: error: argument url: expected a full URL like https://example.com/, got '<url>'` and exits 2 before
  Chrome is touched. Main gave `example.com` the domain `''`, so `act` paced, recorded and capped the open on the
  site the tab was on, slept out that site's hold, then Chrome answered `CDPError: Page.navigate: Cannot navigate
  to invalid URL`, exit 1 (`evidence/issues/176-open-needs-scheme/r1-coder/repro-main.txt` vs `repro-branch.txt`,
  `cli-branch.txt`).
- rf1, after the r1 verifier's V1 (r1 refused every hostless URL, and main loads `about:blank` and a `file:///` page:
  `r1-verifier/hostless-main-vs-branch.txt`): `about:`, `data:` and `file:` URLs are accepted again, and `act` takes
  the issue's `domain if domain is not None else pace.domain_of(<current page>)`. Such a URL reaches no site, so
  `open` paces it on the empty domain `''`, never on the site the tab is on (`rf1-coder/red.txt` run 2: with only the
  parser change, `open about:blank` from a held a.test slept its 1800 s). `''` is not a new bucket: main paces every
  act on a page with no host there. `pace_skipped` stays as it is, since `check_challenge` and acts whose page
  location is unreadable also use `''`, and skipping it would stop pacing those.
- Other hostless schemes stay refused: `view-source:https://a.test/` loads a.test and `javascript:` runs in the
  current site, both of which would then be paced on `''`. Undo for one: add its scheme to the tuple in `url_arg`.
- Test change for the r1 verifier to rule (not ruled here): `abx/tests/test_site_notes.py` `act_on` parsed
  `["open", href]`, and `test_no_line_when_the_url_is_unreadable` passes `href=""` (the fake's unreadable location),
  which the parser now refuses. The line parses `href or "https://example.com/"`; every other test's argv is
  unchanged, the fake still reports `""`, and `act` was always given the domain `example.com`.
- Undo: revert the #176 squash commit.
- Ruling, r1 verifier (2026-12-06): the `abx/tests/test_site_notes.py:38` change is accepted. It is the only removed
  or changed test line since the tests commit 0857d83 (`r1-verifier/tests-diff.txt`; no merge commits). With the old
  line `test_no_line_when_the_url_is_unreadable` dies in argparse (`SystemExit: 2`, "got ''") before the code it
  tests runs (`r1-verifier/test-line-ruling.txt`). The argv URL is read only by `cmd_open`, which `act_on` never
  calls: the act gets the domain `example.com` and the location `""` from the fake, so every assertion still checks
  what it checked before. Undo: none needed; reverting the fix reverts the line with it.
- Deferred at merge, gatekeeper (2026-12-06): the nits left open after the r2 verifier and r1 reviewer passed
  (R2-1 = RV4 the ValueError message for `http://[::1`, R2-2 / RV1 which URLs `open` takes in `-h` and SKILL.md,
  RV2 duplicated setup in `test_open_url.py`) go to one follow-up, #246, instead of another fix wave: none is
  blocking or should-fix under the Severity rule, each exits 2 with Chrome untouched, and the two proposed
  follow-ups overlapped, so they were merged into one issue. RV3 (the "red before each fix" wording) was corrected
  in REPORT.md. Evidence: `evidence/issues/176-open-needs-scheme/r2-verifier/verdict.json`, `r1-review/verdict.json`.
  Undo: work #246, or reopen #176.

## `ensure` launches Chrome only when nothing listens on the port (2026-12-06, #177, burn-down loop 4, r1 coder)
- `chrome.ws_url` sorts a probe of `127.0.0.1:<port>/json/version` three ways, and `chrome.ensure` launches only on
  the first. A refused connection (`URLError` whose reason is `ConnectionRefusedError`) means nothing listens.
  An answer that is not Chrome's (`HTTPError`, a 200 that is not a JSON object with a non-empty
  `webSocketDebuggerUrl` string, a non-HTTP banner: `BadStatusLine`) is `chrome.Unavailable("port N is in use by another program (pid P: <command>); free it
  or use another port")` at once. Every other `OSError` is no answer yet: keep polling, never launch. Each class
  was measured with local sockets (`evidence/issues/177-ensure-port-busy/r1-coder/probe-kinds.txt`,
  `ws-url-kinds.txt`). Undo: revert the #177 squash commit.
- Why every other `OSError` waits, where the issue named only the timeout: a listener whose queue is full (a
  Chrome that stopped accepting) does not time out on macOS. It surfaces as a `ConnectionResetError`, a
  `BrokenPipeError`, or `URLError(EINVAL)` from `setsockopt(TCP_NODELAY)` on the reset socket, varying run to run
  (`r1-coder/ws-url-kinds-first-fix.txt`, `ws-url-kinds.txt`, `unit-einval-fail.txt`; the added test
  `test_a_chrome_that_stopped_accepting_is_waited_for_and_not_launched_again`, red on main in
  `red-queue-full.txt`, passed 30 of 30 in `flake-queue-full.txt`). Chasing errnos one by one failed once, so the
  rule is the complement: refused launches, a real answer fails, the rest waits. Costs: a program that accepts and
  closes every connection unanswered costs 15 s per command before it is named; an invalid port (99999, 0) waits
  15 s and fails without launching (the range check stays with #238).
- A non-Chrome answer after the launch also fails at once, not after 15 s: three throwaway launches gave only
  refused connections until Chrome's answer, never another kind (`r1-coder/startup-probe.txt`).
- Before launching, `profile_pid` reads `<profile>/SingletonLock` (a symlink to `<host>-<pid>`, measured:
  `studio-42000` in `r1-coder/repro-main.txt`) and fails only if `ps` shows that pid's command line with this
  `--user-data-dir`. Not `os.kill(pid, 0)`: Chrome leaves the lock behind when it crashes, and a pid now owned by
  another program must not block every launch (`test_a_stale_profile_lock_does_not_stop_the_launch`). Undo: drop
  the `profile_pid` check in `chrome.launch`.
- Wording differs from the issue's proposal: "Chrome pid P already runs profile X but does not answer on port N",
  not "without the debugging port", because on main the Chrome abx launched while `http.server` held
  127.0.0.1:9367 listened on `[::1]:9367` (`r1-coder/repro-main.txt`, lsof); abx only probes 127.0.0.1. And "free it
  or use another port", not "set ABX_PORT": with a named profile, an `ABX_PORT` that differs from the entry is a
  usage error, so the port is changed in profiles.json there.
- These errors print as `error: <reason>`, exit 1, through `except chrome.Unavailable` in `Run.main` (chrome.py
  cannot import `cli.Fail`). The 15 s timeout is `Unavailable` too: `error: nothing answered on port N within 15 s`,
  plus ` (pid P: <command>)` when something listens, instead of `error: RuntimeError: Chrome did not open port N
  within 15 s`.
- No focus restore on the 15 s failure path: if the port never opened, `restore_front` cannot find our Chrome
  (`chrome_pid` asks lsof for the port's listener), so the loop could not act. The pre-launch profile check removes
  the case the issue measured (a retry forwarded to a port-less Chrome).
- The 15 s budget now runs from the first probe, not from the launch, so a wait before the launch counts toward
  it; a launch takes about 0.4 s to answer (`r1-coder/startup-probe.txt`).
- Fix wave 1 (verifier r1 V1, V2): `ws_url` returned whatever `webSocketDebuggerUrl` held, so a holder answering
  `{"webSocketDebuggerUrl": null}` (or `""`) read as "nothing listens" and got a launch onto its port, 15 s and a
  Chrome left on the profile, where main failed in 0.15 s. JSON that is not an object raised `TypeError`. Only a
  non-empty string now counts as Chrome's answer, and the rest is the port-in-use error
  (`evidence/issues/177-ensure-port-busy/r1-verifier/repro-main.txt`, `repro-branch.txt` case 2;
  `rf1-coder/red.txt`, `rf1-coder/repro-after.txt`). Undo: revert the fix-wave commit.
- Review fix wave 1 (review r1 R1, R2): `ws_url`'s `except OSError: raise` is now `except
  http.client.RemoteDisconnected: raise`. A listener that hangs up unanswered raises `RemoteDisconnected`, which is an
  `OSError` and also an `HTTPException`, so without the clause it would be the port-in-use error, not a wait. Of the
  loaded classes, two more are both (`io.UnsupportedOperation`, `ssl.SSLCertVerificationError`). Neither can come from
  this plain-HTTP probe after connect, so this is inferred to change no behaviour (`rvf1-coder/oserror-overlap.txt`).
  The hang-up test checks the wait by a listener that answers on the third connection, not by the 15 s timeout, to
  keep the unit suite fast. Two added tests now fail when this clause or the launch-once guard is broken
  (`rvf1-coder/mutation-*.txt`, `repeat-red.txt`). Undo: revert the commit.
- Gatekeeper: merged with nits V3 (README "at once"), R3 (`Unavailable` falls through `error_shot`) and R4 (a test
  calls a test) open, filed as #248 instead of another fix wave, since the merge rule holds a merge only for
  blocking findings and failed checks (`evidence/issues/177-ensure-port-busy/REPORT.md`, Deferred). Undo: work #248.

## Snapshot lists grid/menu/tree/summary states and text a control's name hides (2026-12-06, #178) — coder r1
- `gridcell`, `menuitemcheckbox`, `menuitemradio`, `treeitem` and `DisclosureTriangle` (Chrome's role for `<summary>`)
  joined `INTERACTIVE`, so the default snapshot gives them their own line and their states. The role strings are the
  ones real Chrome 158 reports for `stealth-check/www/roles.html` (`abx/tests/ax_roles.json`). Collapsed or unticked
  ones still print no state, as #105 decided.
- Static text inside a control is left out only when it adds nothing to that control's line. The issue proposed
  checking the control's name alone; this also checks its AX value and drops text with no letter or digit. Why: Chrome
  puts a filled field's text in a StaticText under the field, so the name-only rule printed 12 field values twice on
  `fields.html`, and it gave each `aria-label="Close"` button's `×` a line of its own on 7 of the 29 local pages captured. On
  `drawermodal.html` and `headlessmodal.html` that `×` line pushes the dialog note past the line t_abx.py checks 70/71
  allow. With both checks added, `roles.html` is the only local page whose render changes. Matching is case-sensitive,
  as proposed. Evidence: `evidence/issues/178-snapshot-control-states/r1-coder/render-diff-issue-rule.txt`,
  `render-diff-main-vs-branch.txt`. Undo: revert the #178 squash commit.
- The tests commit was made again before the first push, once the render diff had found the `×` case, so that the
  baseline holds every test. `red.txt` is the run at that commit.
- Test-change ruling (r1 verifier, #178): **accepted**. Only one existing test line changed, in the tests commit
  800ea71: the `abx/tests/CONTRACT.md` `format_snapshot` row. Its clause "except static text inside a kept
  interactive/heading node, which would repeat its name" became "except static text inside a kept interactive/heading
  node that the nearest such node's name or AX value already contains, or that has no letter or digit, ...". That is
  prose describing the new behaviour, not an assertion; the rest of the row is verbatim. `test_snapshot.py` and
  `t_abx.py` have only added lines (0 removed or changed vs main), so the existing
  `test_named_static_text_kept_but_not_duplicated_inside_controls` runs unchanged and passes. No test line changed
  after the tests commit (`git log -p --first-parent --no-merges 800ea71..HEAD -- abx/tests stealth-check/t_abx.py`
  is empty). Evidence: `evidence/issues/178-snapshot-control-states/r1-verifier/tests-diff.txt`, `unit.txt`.
- Coder rf1, V1 (r1 verifier, should-fix): a control with a non-empty AX value now hides all the text under it, not
  only text its value contains. Chrome draws each part of a date or time field as text under the part while the
  part's value holds the number: `"01"` for a month of 1, `"January"` in a month field, `"07"` for 7 o'clock, and the
  `"mm"`/`"dd"`/`"yyyy"` of an empty field (value `"0"`). The r1 rule printed each as an extra line under the part's
  `= "1"` line; main printed none. The value rule replaces the value-substring test rather than adding a case. With
  it, every valued control on the 30 local pages (new `dates.html` included), the r1 hunt page and the rf1 hunt page
  renders as on main; only text under valueless controls is new (`roles.html`'s links, aria-labelled buttons' visible
  text). The changed `abx/tests/CONTRACT.md` row needs the round-2 verifier's ruling. Evidence:
  `evidence/issues/178-snapshot-control-states/rf1-coder/` (`red.txt`, `unit.txt`, `render-diff-main-vs-branch.txt`,
  `render-diff-r1-vs-rf1.txt`, `hunt/render-diff.txt`). Undo: restore the value-substring test in `_repeats`.
- Coder rf1, V2 (r1 verifier, should-fix): a collapsed treeitem keeps printing no state, as #105 decided, and
  SKILL.md now says a closed tree item shows none. A treeitem-only `collapsed` would fix one instance of a gap #105's
  "absence = collapsed" rule has for every role: a `button` with `aria-expanded=false` (fields.html "More") also
  reads like a plain button. Printing `collapsed` wherever AX `expanded` is false fixes the pattern but prints it on
  every native `<select>`, since Chrome reports `expanded=false` on all of them (fields, select and index pages,
  `r1-verifier/expanded-false.txt`). Either way changes the tests commit's assertions that a closed tree item and
  summary print no state (`abx/tests/test_snapshot.py:673,675`, `stealth-check/t_abx.py:755`), which a coder may not
  edit. An agent can still check a tree item: click it and snapshot again; once the page opens it, the line shows
  `(expanded)` and its child items follow. The pattern is proposed as its own issue. Undo: print `collapsed` in `_extra` for the roles chosen there.
- Test-change ruling (r2 verifier, #178): **accepted**. The rf1 tests commit `eb567ee` changed one existing line under
  `abx/tests`: the `abx/tests/CONTRACT.md` `format_snapshot` row's static-text clause (text inside a kept control is
  now left out when the nearest control has a non-empty AX value, instead of when that value contains the text). It is
  prose describing the V1 fix, not an assertion. No test line was removed or changed since the tests commit `800ea71`:
  `test_snapshot.py` gained 13 lines, `ax_dates.json` is new, `t_abx.py` is untouched, and there is no merge on the
  branch. The new clause hides only what main also hid (main left out every text under a control): the r2 render of
  30 local pages and 3 hunt pages matches main on every valued control. Evidence:
  `evidence/issues/178-snapshot-control-states/r2-verifier/tests-diff.txt`,
  `render-diff-main-ae01769-vs-head-pages.txt`, `render-diff-main-ae01769-vs-head-hunt.txt`. Undo: restore the old
  clause together with the value-substring test in `_repeats`.
- Gatekeeper (#178): cleared for merge with no blocking or should-fix finding open. The collapsed-state gap (V2, rf1 C2) is
  #250; the open nits V3, V4, R1, R2 (with R2-N1) are deferred to #251. Evidence:
  `evidence/issues/178-snapshot-control-states/REPORT.md` (Deferred), `gatekeeper/gates.txt`. Undo: work #250/#251.

## A pacing wait over `ABX_MAX_WAIT` is refused, not slept (2026-12-05, #189, burn-down loop 4, r1 coder)
- **What.** `Pacer.before` computes the slot as before, then, if `slot - now` is over `max_wait`, raises
  `pace.TooLong` inside the locked block before anything is written. `pacing.json` stays byte-identical, nothing is
  reserved and nothing goes into `hist`. `cli.Run` passes `max_wait` from `ABX_MAX_WAIT` (default 540; since rf1,
  anything but a number of seconds >= 0, such as `10m`, `nan` or `-1`, is a usage error, `error: ABX_MAX_WAIT must
  be …`, exit 2, before Chrome is touched, like a bad profile setting; V1 in `r1-verifier/verdict.json`, proof in
  `evidence/issues/189-paced-wait-limit/rf1-coder/repro-after.txt`) and turns `TooLong` into
  `error: paced: next act on <domain> allowed in Ns (<cap N per W | backoff after HTTP 429/503>); not waiting` with
  exit 1 and no error screenshot (nothing reached the page). The `paced: waiting` line now names a backoff the way it
  already named a cap.
- **Why.** The slot was reserved before the sleep, and a command killed by the agent's tool timeout (600 s at most in
  Claude Code) kept it. Under a cap, each retry then waited a full window longer. On main's `pace.py`, a cap of 1 per
  1h with a retry every 600 s asked for 3600, 6600, 9600 … 24600 s and never acted in 8 attempts. On the branch every
  attempt is refused at once, `hist` stays `[0]`, and the act runs at +3600 s
  (`evidence/issues/189-paced-wait-limit/r1-coder/killed-wait-main.txt`, `killed-wait-branch.txt`).
- **Default 540 s (decided without the user).** Claude Code's foreground commands stop at 600 s. 540 s leaves a minute
  for a Chrome launch and the act itself, so SKILL.md can give one rule: run act commands with a 10-minute timeout.
  The first two 429/503 backoffs (120-144 s, 240-288 s) are always slept and the third (480-576 s) about 5 times in
  8. A harness with a shorter timeout sets `ABX_MAX_WAIT` lower.
- **The limit lives in the CLI, not in `Pacer`.** `Pacer(max_wait=math.inf)` by default, so the existing FakeTime tests
  that wait an hour (`test_history_persists_and_is_pruned`, `test_default_caps_never_exceeded`) keep testing the
  pacing rule unchanged. Exit 1, not 3: nothing needs the user, and the agent can work elsewhere.
- **"backoff" label.** It is shown whenever the domain has a 429/503 streak and no cap set the slot. After a hold, an
  act that loads no new document (a scroll on the 429 page) leaves the streak, so the next plain gap is labelled
  backoff too. Storing which slot was a hold would change the `backoff` state format, so this was left.
- **Not taken.** Releasing the slot when the command is killed: SIGKILL cannot be caught, and the slot is already
  wrong while the sleep runs. A `--max-wait` flag: every other knob is an `ABX_*` variable.
- **Test lines for the r1 verifier to rule (the coder does not rule).** Tests commit 9cc503a changes two rows of
  `abx/tests/CONTRACT.md`: `Pacer` (adds `max_wait=math.inf`) and `Pacer.before` (adds the backoff label and the
  `TooLong` refusal). `test_pace.py` only adds lines, and `test_paced_refusal.py` is new.
- **Undo.** Revert the fix commit. The seven #189 tests then fail again.

## Ruling: the two `CONTRACT.md` rows changed by the #189 tests commit (2026-12-05, #189, r1 verifier)
- **What.** Tests commit 9cc503a replaces the `Pacer` and `Pacer.before` rows of `abx/tests/CONTRACT.md`; no other
  test line is removed or changed (`test_pace.py` adds lines only, `test_paced_refusal.py` is new), and nothing under
  `abx/tests` or `stealth-check/t_abx.py` changed after 9cc503a
  (`evidence/issues/189-paced-wait-limit/r1-verifier/test-diff.txt`).
- **Ruling: accepted.** Both rows keep every earlier clause. `Pacer` gains the `max_wait=math.inf` keyword, whose
  default keeps the old behaviour. `Pacer.before` gains the backoff label on the `paced: waiting` line and the
  `TooLong` refusal over `max_wait`. Neither weakens a promise: with the default `max_wait` the row describes exactly
  what it did before, and the full suite, including every pre-#189 pace test, passes unchanged at 6c82482
  (`r1-verifier/unit.txt`).
- **Undo.** Revert 9cc503a together with the fix commit.

## #189 merged at the review cap (2026-12-07, gatekeeper, at the user's request)
- **What.** PR #204 is squash-merged with one should-fix (RR1, the shipped 540 s `ABX_MAX_WAIT` default is not pinned
  by any test) and the nits RR2, RV2, RV3, RV4, R2-1, V2 and V4 still open. They are deferred to #256 (`Follow-up to
  #189`), which gives each one's id, claim, evidence path and suggested fix. RR3 (REPORT.md lacked the last rounds) was
  closed when REPORT.md was rewritten for the merge.
- **Why.** The review loop used both of its reviewer rounds (r1-review, r2-review) and ended with one should-fix, so the
  "at the cap" branch of the merge rule applies: open should-fix, nit and not-exercised items do not stop the merge once
  they are filed in one follow-up issue. The earlier gatekeeper pass (`gatekeeper/`, commit 6864f28) was given "loop cap
  reached: false" by mistake and therefore left the PR open for a fix wave on RR1. The user asked in their own words to
  merge under the cap branch.
- **Gates at merge.** rvf1-verifier `pass` and r2-review `pass-with-fixes` (0 blocking, no failed check). Merge 46bd009
  of origin/main 53960da resolved conflicts in `abx/abx/cli.py` (both `except` clauses kept: `pace.TooLong` and
  `chrome.Unavailable`) and DECISIONS.md (both sides' entries kept). The unit suite passed 665 on macOS
  (`evidence/issues/189-paced-wait-limit/rebased-tests.txt`). The tests-untouched check found 0 removed or changed lines
  after tests commit 9cc503a, and the merge's remerge-diff on the test paths is empty
  (`gatekeeper/tests-untouched-merged.txt`).
- **Undo.** Revert the squash commit on main, or work #256 to close RR1.

## An item scrolled out of a sideways strip is wheeled across it (2026-12-07, #182, burn-down loop 4, r1 coder)
- `Tab.click_node`: a click point outside the on-screen part of the element's strip (its nearest ancestor with
  `overflow-x` auto|scroll and more to scroll, found by the new isolated-world `STRIP_JS`) is no longer hit-tested.
  Once nothing cuts the point off vertically (the viewport and every rect `clips` returns hold its y),
  `_wheel_across` moves the pointer onto the strip on the point's row, unless it is already over the strip, and
  wheels the strip with deltaX steps from `human.scroll_steps` (deltaY 0) toward the middle of the strip's on-screen
  part, at most 0.7 of that width per gesture, then re-measures, as a person swipes a date strip. Main refused these
  items with `covered by body` (past the strip's edge, inside the viewport) or `off-screen` (past the viewport's
  edge); branch clicks them: `evidence/issues/182-horizontal-strip-wheel/r1-coder/repro-main.txt` vs
  `repro-branch.txt` (also a strip below a pane's fold, a scroll-snap carousel and a right-to-left strip). No new CDP
  method: `Input.dispatchMouseEvent` mouseWheel already carried `deltaX` (always 0). TELLS.md C7 records the deltaX
  steps and the residual (momentum or stray deltaY in a person's sideways input is not imitated; unmeasured).
- Conservative choices, made without asking:
  (1) The page itself is never wheeled sideways: an element off screen with no strip around it keeps main's
  `off-screen` (D9), as the issue proposes. (2) Only ancestors on the element's containing-block chain count as its
  strip (an absolute box skips static ancestors, a fixed one escapes them all), so a menu that escapes a strip and
  sits beside it is clicked as on main, with no sideways wheel (t_abx "strip: a position:fixed menu item …";
  `repro-branch.txt` C, an absolute dropdown). Residual: a static ancestor that is a containing block only through
  `transform`, `filter` or `contain` is skipped for an absolute box, which then keeps main's behaviour. (3) The
  vertical wheel runs first when the point is also cut off vertically; a strip with no part on screen on the point's
  row is refused `off-screen` with no pointer move and no wheel. (4) Only the strip in the element's own frame
  counts (a strip inside an iframe works, unit test); a strip around an `<iframe>` keeps main's behaviour.
  `SCROLLER_JS`, the vertical walk, is unchanged. (5) An item more than 30 gestures away still ends `off-screen` at
  the existing 30-pass cap.
- Fixture fix after the tests commit (`stealth-check/www/strip.html`, its own commit): the status paragraph's id
  `status` is shadowed by `window.status`, so the page never showed `picked N`, and the fixed menu sat over the spot
  where `Dec 8` is hidden, so main's refusal named the menu (`r1-coder/repro-main-fixture-bug.txt`). Neither
  `abx/tests` nor `t_abx.py` changed; the tests diff since the tests commit is added lines only
  (`r1-coder/tests-untouched.txt`).
- Overlap with #181 (draft PR #258): a button partly shown at a strip's edge whose click point falls on its hidden
  part is now wheeled into the strip rather than refused; #258's clipped-box click point edits the same loop in
  `click_node`, so whichever lands second resolves a textual conflict.
- Undo: revert the `fix(click)` commit of #182; `STRIP_JS`, `Tab.strip`, `_wheel_across` and `wheel(sideways=)` go
  with it (the #182 tests then fail again).
- **Test-change ruling (verifier r1, #182).** `git diff c5bfaa9 HEAD -- abx/tests stealth-check/t_abx.py` is empty
  (`r1-verifier/tests-untouched.txt`), so no test line in those paths changed after the tests commits. The fixture
  `stealth-check/www/strip.html`, added in tests commit 24f540f, changed in f73fc05 (5 lines). Ruling: **accepted**.
  (1) `id=status` → `id=picked`: `status` resolves to `window.status`, not the paragraph, so the page never showed
  `picked N` even after a real click (`r1-coder/repro-main-fixture-bug.txt`: mousedown on `d3`, page still
  `picked=none`); t_abx.py's `strip:` checks read `picked N` and could not pass on any code before the fix.
  (2) `#menu` `top:16px` → `top:200px`: at y 16 the fixed menu sat over the spot where `Dec 8` is hidden, so main's
  refusal named the menu rather than the issue's `covered by body`. The fixed-menu check keeps its power: with
  STRIP_JS's `fixed` rule removed, the menu at y 200 is cut off on x and `_wheel_across` refuses it (`py` outside the
  strip's row), so `strip: a position:fixed menu item …` (exit 0 required) still fails (inferred from the code, not
  run as a mutant). Neither change makes a check easier to pass for a wrong reason. Undo: revert f73fc05 (the five
  `strip:` checks then fail on every build).
- **Fix wave rf1 (coder, after verifier r1), V2: a strip wider than its iframe.** `Tab.strip` now returns the strip's
  on-screen part as `[left, top, right, bottom]` inside the viewport and every frame clip around the element's frame
  (each `<iframe>` content box and what clips it, `Tab.frame_clips`, the same rects `clips` ends with). The `cut` test
  and `_wheel_across` both use it, so a point past the frame's edge is swiped toward the middle of the part that
  shows, and the pointer lands inside the frame, never on the page beside it. Before, the strip was bounded by the
  viewport only: `Dec 5` (inside the strip's box, past the frame) took the vertical branch and stopped, and a pointer
  left beside the frame sent the wheel to the page (`rf1-coder/repro-before.txt` N2: 8 of 8 refused, `wheels=0` in
  the frame). Choice made without asking: the element's own vertical scroll container (`clips[0]`) does not bound
  the strip, because it may sit inside the strip and scroll with it (a board's lists). Bounding by it, as V2 suggested,
  would refuse a card whose list is off screen (unit `test_card_in_a_list_that_scrolls_with_its_board…`; mutant M2 in
  `rf1-coder/mutants-v2.txt`). Residual: an ancestor in the strip's own document that is narrower than the strip and
  clips it (overflow hidden, a pane) is not counted, as `clips` does not count it for the vertical path either. (4)
  above now holds for a frame narrower than its strip. Undo: revert the rf1 `fix(click)` commit.
- **Fix wave rf1, V1: a full-width scroll-snap carousel. No code change.** Measured cause
  (`rf1-coder/snap-before.txt`, the page's own wheel/scroll/scrollend log): each wheel step abx sends ends its own
  scroll gesture, and Chrome snaps the strip to the nearest slide before the next step arrives. A gesture advances one
  slide only when the steps add up to more than half a slide before the snap pulls them back. The refusal comes after
  the snap has settled at the start (scrollend at the old offset before the 0.3 s re-measure), so waiting longer does
  not help. Wheeling a larger total does not fix it either (`rf1-coder/snap-proto.txt`, abx's own
  `Tab.wheel(sideways=True)`, 10 fresh tries each): a 300 px strip moved one slide 10/10 at 0.7 width, 9/10 at 1.0 and
  10/10 at 1.5, but a 900 px strip moved 0/30 at every size. A trackpad-like 8-16 ms cadence also gives 0/30
  (`snap-proto-fast.txt`). Main's vertical wheel has the same limit on a y-mandatory container (0/30,
  `snap-proto-vertical.txt`). The fix would need input that Chrome treats as one gesture, which is a stealth design
  question beyond this issue (proposed as a follow-up). Instead `skills/browser/SKILL.md` tells agents that a
  snapping carousel may not move for the swipe and to use its next/previous buttons when an item stays
  `(off-screen)`. Undo: revert that sentence.
- **Gatekeeper (#182, burn-down loop 4).** Merged before any loop cap: the last verifier (r2) and reviewer (r1) passed
  with no blocking or should-fix finding open. The six open nits (R1-R4, V3, V4) are recorded in #263 rather than
  sent to another fix wave. The two snap-carousel proposals (rf1 coder, r2 verifier) were merged into one issue,
  #262. The RV1 type-check flake was added to #209 as a comment (same cause and fix) instead of a new issue. The
  scroller-walk gaps (r1 coder C4) are #261. Evidence: `evidence/issues/182-horizontal-strip-wheel/gates.txt`,
  `gatekeeper/`. Undo: reopen or close those issues.

## Pointer paths stay inside the viewport; a click where the pointer rests sends no move (2026-12-07, #183, burn-down loop 4, r1 coder)
- `human.mouse_path(..., viewport=(w, h))` keeps both Bezier control points inside `[0, w] x [0, h]`: the drawn side
  when it fits, else the other side when that fits (same bow size), else the side with more room with both offsets
  shrunk to fit. A cubic Bezier stays in the hull of its four points, so a path between two on-screen points never
  leaves the document, and the page sees no document/`<html>` mouseleave or mouseout to no element (what exit-intent
  overlays listen for). Main: 5 of 10 alternating top-bar clicks left it, 15 leave events at y -2..-6
  (`evidence/issues/183-mouse-path-viewport/r1-coder/repro-main.txt`); branch: 0 (`repro-branch.txt`).
- `start == end` returns that one point, so `move_to` sends no `mouseMoved` (the dispatcher sends points `[1:]`). A
  repeated `click x,y` at one point in the same document now has 0 moves before its mousedown (main: 18 and 22, all
  at one position). On a document that loaded under the resting pointer the click arrives from nearby instead (fix
  wave 1 below). t_abx.py "probe: every mousedown preceded by >=10 moves" still holds: no t_abx command clicks where
  the pointer rests in the same document. A future check that does must exempt that click (TELLS C2).
- `Tab.move_to` reads the viewport on every move (`Page.getLayoutMetrics`: allowlisted, answered by the browser, no
  page-visible effect), not only for the first pointer. Cost: one CDP round trip per move. No new CDP method or tell.
- Choices made without asking. (1) `viewport` is an optional keyword (default unbounded), so the existing seeded path
  tests need no change; the rng is drawn in the same order, so a path whose control points fit is the one main draws
  for that seed (a path whose curve fit but a control point did not now bows the other way, r1-verifier `sim.txt`).
  The one production caller, `move_to`, always passes it. (2) Only an exact zero-length move collapses; a sub-pixel
  move keeps the full path (not observed in use). (3) A start or end outside the viewport (a pointer saved before a
  window shrank) gets the flattest bow that helps, no clamp: the path still crosses the edge where its own end is
  outside. (4) The bow side near an edge is no longer 50/50: a move along the top bar now always bows downward, the
  price of never leaving the document.
- Fixture fixed after the tests commit (720a26e): `stealth-check/www/topbar.html` links prevent navigation, as a
  single-page app's router does. Its hash links had made every ref stale after the first click, so the t_abx topbar
  check could not pass on any code (`r1-coder/repro-main-fixture-bug.txt`). abx/tests and t_abx.py unchanged.
- Undo: revert the #183 squash commit.

### #183 r1 verifier ruling on the test changes (2026-12-07)

- **Ruled: accepted.** After the tests commit `b9314fc4`, `abx/tests` and `stealth-check/t_abx.py` have added lines
  only (`b7dba9da`, two tests); no line removed or changed, and the branch has no merge commits. One test fixture
  changed: `stealth-check/www/topbar.html` (`720a26ee`, 2 lines) adds `onclick="event.preventDefault()"` to the nav,
  so a click keeps the URL and one snapshot's refs stay valid (with hash links every ref after the first click was
  stale, `r1-coder/repro-main-fixture-bug.txt`). The gating `topbar:` check asserts the same thing as before (ten
  clicks land, zero document leaves), and main still fails it on the fixed page: 18 leave events over the same ten
  clicks (`evidence/issues/183-mouse-path-viewport/r1-verifier/verify-main.txt` block A; branch 0, `verify-branch.txt`).
  Evidence: `r1-verifier/tests-untouched.txt`. Undo: revert `720a26ee`, then the t_abx topbar check needs another way
  to keep its refs.

### #183 fix wave 1: a click at rest on a document that loaded under the pointer still arrives (2026-12-07, r1 verifier V1)

- **What.** r1 sent no move for a click where the pointer rests, in any document. After `click x,y`, a navigation and
  `click x,y` again, the new document got a trusted mousedown with no mousemove ever (`firstMove=None`, the TELLS C2
  teleport; main sent 20-23 moves there, all at one position). Measured: `r1-verifier/rest-nav-branch.txt`,
  `rest-nav-main.txt`, reproduced at `70609b8d` in `rf1-coder/repro-before.txt`. Now `Run.act` compares the document's
  `performance.timeOrigin` (the `DOC_JS` read every act already makes, in the abx isolated world) with the agent
  state's `mouse_doc`, the document the pointer last moved in. Another document, or one whose identity cannot be read,
  sets `Tab.new_doc`; `move_to` then starts a move to the resting point 20-40 px away (`human.approach_start`, mirrored
  back inside the viewport) and sends the path from there. Same document: no move, as in r1.
- **Why this shape.** The act already reads the document identity, so no CDP call and no new method (the verifier's
  candidates: `Page.getNavigationHistory` keeps its entry id across a reload; `Page.getFrameTree` is not allowlisted).
  `timeOrigin` changes on a reload and stays on a same-document navigation (pushState, hash), which never unloads
  what the page saw. 20-40 px: 2000 seeded approaches at each of eight rest points (centre, edges, corners) give at
  least 21 moves through at least 15 distinct pixels, none outside the viewport (`rf1-coder/dist.txt`), so the
  probe's `>=10 moves` holds; a fixed 10 px approach passes only 9 distinct pixels (the eased ends repeat pixels).
- **Choices made without asking.** (1) Only the top document's identity is kept: an iframe that navigates under the
  resting pointer while its page stays is still treated as having seen it. (2) A document whose identity read fails
  (mid-navigation) is treated as new: a short approach where none was needed costs a 20-40 px jump in a document that
  saw the pointer rest; no move where one was needed costs a click with no move at all. (3) Whether Chrome sends a
  mousemove to a document loaded under a physical resting mouse is not measured (locked screen, no physical mouse).
- **Tests.** Added only: `test_move.py` (whole commands through `Run.main`/`Run.close`: same page no move; new page
  `>=10` moves through `>=10` distinct pixels, then none), t_abx.py "rest: …" (ALL_CHECKS[143]). No test line removed
  or changed. Undo: revert the fix-wave commits; the `mouse_doc` key left in an agent state file is ignored.

### #183 gatekeeper: merged with two review nits deferred to #265 (2026-12-07, burn-down loop 4)

- **What.** PR #264 merged under the merge rule before the loop cap: last verifier (r2) and reviewer (r1) gates pass
  with 0 blocking, 0 should-fix and no failed check; the reviewer read the final code (later commits add evidence
  only); `git merge origin/main` was a no-op and the unit suite is green after it. The reviewer's two readability nits
  (R1 `mouse_path` side tie-break and reused `s`, R2 `new_doc` split across cli.py and page.py) went to one follow-up,
  #265, instead of a fix wave: nits do not get fix waves, and behaviour is correct in both.
- **Not exercised.** The three focus checks (screen locked in every run). The diff adds two lines in `Run.act` around
  `chrome.restore_front` (an agent-state write after it in `finally`), so this PR belongs in the unlocked-run list.
- Evidence: `evidence/issues/183-mouse-path-viewport/gates.txt`, `rebased-tests.txt`, `REPORT.md`. Undo: revert the
  #183 squash commit; close #265.

## The probe runs inside frames; abx asks for its isolated world's id before every call (2026-12-07, #187, burn-down loop 4, r1 coder)
- **What.** `stealth-check/www/frame.html` (both iframes on `frames.html`, the late frame, the fake captcha frame)
  loads `probe.js`, so each frame document posts its own rows and every probe-wide check in `t_abx.py` judges them.
  Before, the frames posted nothing and those checks passed without seeing any input abx sends into a frame
  (`evidence/issues/187-frame-probe/r1-coder/red.txt`: 0 `/frame.html` rows).
- **`probe.js`: inside a frame (`window !== top`) a `mousedown` is not counted as unfocused input.** The mousedown that
  enters a frame is dispatched before Chrome moves focus into that frame, so `document.hasFocus()` is false there for
  a person's click too (the issue's scan: `inputUnfocused` 2 per frame, one per mousedown that entered it). The
  `mouseup`, `click` and keys that follow still count, and a top-level mousedown still counts: input into an unfocused
  window is still caught. Choice made without asking: the exemption is per event type, not "the first mousedown
  after the frame lost focus", which would need state the probe does not keep.
- **`t_abx.py` "every mousedown preceded by >=10 moves, buttons==1"** keeps `buttons == 1` for every click, frames
  included, and judges the move count only outside frames. A frame's move count prints as INFO ("probe: moves before
  each mousedown inside an iframe …"): the path is planned in the top page, so a frame sees only the moves after the
  pointer crosses its edge, which depends on where the pointer came from (TELLS B13 residual). Frame clicks were
  never under this check (no rows), so no case it judged before is dropped. Changed in the tests commit `d2c9bb08`,
  with the new gating check "frames: the same-origin and the cross-site iframe documents each post probe rows …".
- **Found by the new coverage, fixed here: abx kept its isolated world's execution context id across a navigation to
  another site.** The first t_abx run with frame rows failed "no foreign stack frames (B3)": the same-origin frame
  logged 9 calls from `<anonymous>:1:154/172/203`, the columns of `page.SETTLE_JS`'s `readyState` and `innerText`
  (`r1-coder/integration.txt`). `Tab._world` created the `abx` world once and kept its id. Chrome numbers execution
  contexts per renderer process: after `open` to another site the kept id named another context in the new process,
  here the same-origin iframe's main world, so `settle` polled there and `open` printed the iframe's url and title.
  Measured: `r1-coder/mechanism.txt` (one CDP session: id 4 made on localhost/page2.html evaluates
  `[location.href, document.title, window === top]` as `[…/frame.html?name=same, Frame, false]` after the tab
  navigates to 127.0.0.1/frames.html; a fresh `createIsolatedWorld` answers 9 and reads frames.html);
  `r1-coder/repro-b3-cross-first.txt` (real abx at main's code: `open` prints `url=…/frame.html?…` and 9 foreign
  frames; with no cross-site page first, `repro-b3.txt`, 0). Main's t_abx shows the same wrong url= line for the
  frames.html open (it follows the 429 check on `[::1]`) in 109 of 156 distinct saved transcripts (541 of 907 files,
  counting copies across worktrees, `r1-verifier/count-frames-url.txt`); no check read that line.
- **Fix.** `Tab._world` asks `Page.createIsolatedWorld` for the id before every call and keeps nothing (the `ctx`
  attribute and its reset-on-error are gone). Chrome answers with the world the document already has
  (`mechanism.txt` step 5: 9, 9, 9), so nothing new is created and nothing page-visible changes; the cost is one
  local CDP round trip per evaluate or node resolve. No new CDP method. Residual (not observed): a cross-process
  commit landing between the id request and the call it serves, one round trip apart. Closing it needs
  `uniqueContextId`, which only `Runtime.executionContextCreated` events give (`Runtime.enable`, B1), or calls by
  object id; both are larger designs, recorded here rather than built. Choice made without asking: fix it in this PR,
  because #187's Done-when (every probe-wide check passes with the frame rows) cannot hold without it, and the fix is
  a deletion in one method.
- **Tests.** Added: `abx/tests/test_world.py` (a fake Chrome that numbers contexts per process; red at main's code,
  `r1-coder/red.txt`), t_abx.py "frames: `open` of frames.html from a page on another site reports frames.html's url
  and title …" (ALL_CHECKS[145]; its precondition is the rf1 entry below). **Changed, for the verifier to rule:** `abx/tests/test_frames.py::
  test_wait_attaches_to_a_frame_and_makes_its_world_once_however_often_it_lists`, its last two lines. It counted
  `Page.createIsolatedWorld` calls (`["FA", "FB", "T"]`, one call per frame), which pinned the cache. It now asserts
  the set of (session, frame) pairs the calls went to, `[("S", "FA"), ("S", "T"), ("S-FB", "FB")]`: Chrome keeps one
  world per frame per session, so one pair per frame is still one world per frame, and `attached == ["FB"]` still
  pins one attach. The #167 regression it guards (a new session, so a new world, per listing) still fails it.
- Out of scope, proposed as a follow-up: the other `www/` pages `t_abx.py` drives that load no probe (`frames.html`'s
  top page, `fields`, `roles`, `showmodal`, `stackedmodal`, `tabs`, `waitpopup`, `leaveguard`).
- Undo: revert the #187 squash commit.

### #187 r1 verifier ruling on the test changes (2026-12-07)
- Changed after the tests commit `d2c9bb08` (in fix commit `612e3bf4`): `abx/tests/test_frames.py::
  test_wait_attaches_to_a_frame_and_makes_its_world_once_however_often_it_lists`, its last two lines (the only removed
  lines, `evidence/issues/187-frame-probe/r1-verifier/tests-untouched.txt`). **Ruling: accepted.** The old lines counted
  `Page.createIsolatedWorld` calls, one per frame, which pinned the id cache this PR deletes on purpose; with the id
  asked for before every call the count is no longer a property anyone can observe. Repeated calls in one session
  return the same context id and create nothing (`r1-verifier/mechanism.txt` step 5: `[9, 9, 9]`), so "one world per
  frame" is now "calls only in each frame's own (session, frame) pair", which the new lines assert. The #167
  regression the test is named for (a new attach per listing) is still caught by the unchanged `attached == ["FB"]`.
  The full suite passes with it (`r1-verifier/unit.txt`, 688 passed).
- Reviewed, no ruling needed (inside the tests commit itself): the four lines of t_abx's "every mousedown preceded by
  >=10 moves, buttons==1" check. Frame clicks keep the `buttons == 1` gate and their move count is INFO; frames posted
  no rows before #187, so no click the check judged on main is dropped.

### #187 rf1 coder: t_abx check 145 now fails with main's abx (finding V1, 2026-12-07)
- **Finding.** With only `page2.html` on localhost before it, check 145 passed with main's abx in a full run, so the
  integration suite did not catch the kept-id tell. The r1 claim that this made the precondition independent of
  order was wrong. Reproduced: `evidence/issues/187-frame-probe/rf1-coder/precondition-main.txt`, main's abx, page2
  alone: tell 0/5 from five prior pages.
- **Why (measured, `rf1-coder/ctxmap.txt`).** In a fresh renderer (Chrome 158), a page with scripts gets abx world 5.
  On frames.html the top main world is 1, the same-origin iframe's main world is 4 and the abx world is 8. page2 opened
  from another site gets a fresh renderer, so main's kept 5 names nothing on frames.html and its retry recovers. The
  tell needs a kept 4. page2 gets world 4 when it reuses a renderer that about:blank started (about:blank main 1, abx
  2, page2 main 3, abx 4). about:blank gets that fresh renderer only when it leaves an ordinary 200 page. After
  t_abx's 429 page, or a 404, it stays in that page's renderer (`rf1-coder/long-run-ctxmap.txt`: live ids 5 and 6).
  Inferred cause: a non-2xx page cannot enter the back/forward cache, so Chrome does not swap processes.
- **Change.** `check_frames` opens page2, about:blank and page2 again, then frames.html. The diff adds 3 lines and a
  comment and removes or changes no test line (`rf1-coder/tests-untouched.txt`). Main's abx shows the tell 5/5 from
  five prior pages, the 429 and 404 pages included (`precondition-main.txt`). A full t_abx run with main's abx FAILs
  check 145 (`url=…/frame.html?name=same`) and B3, where the same-origin frame logs 9 foreign stack frames
  (`main-abx-integration.txt`). The branch shows the tell 0/5 and its full run is 145 PASS, 0 FAIL
  (`precondition-branch.txt`, `integration.txt`).
- **Limit.** The precondition depends on Chrome 158's context numbering and process reuse. If a later Chrome numbers
  contexts differently, check 145 could pass with an abx that keeps the id. `abx/tests/test_world.py` (a fake Chrome)
  is the guard that does not depend on Chrome.
- Undo: revert the rf1 tests commit (`tests for #187: check 145 starts from page2, about:blank, page2 …`).

## `abx upload` runs in the gated t_abx.py; t_upload.py deleted (2026-12-07, #188 and #161, burn-down loop 4, r1 coder)
- **What.** t_upload.py's eight upload cases move into `stealth-check/t_abx.py` as `check_upload()` on t_abx's own
  runner, `check()`, `ref()`, `page_line()` and `wait_for()`, as 27 gating checks. Three more gating checks are the
  #161 iframe cases, which had lived only in evidence scripts: a same-origin iframe's file input is filled, and a
  cross-site iframe's input, or a same-site frame's inside it, is refused before any click. They run on two new pages,
  `www/upframes.html` and `www/upframe.html`. `stealth-check/t_upload.py` and its README line are deleted.
  `abx/tests/test_it_coverage.py` fails when t_abx.py stops running any `abx` subcommand.
- **Placement (decided without the user).** `check_upload()` runs after the probe-wide checks (step 13b) and before the
  focus checks, with its own agent and ABX_HOME, as `check_leave_guard` does. Reason: in the button flow, upload.html
  calls its hidden input's `click()` itself. That is an untrusted click, so "probe: no untrusted input" would fail on
  that page (`evidence/issues/8-file-upload/rvf2-coder/t_upload-run/probe.jsonl`, tag up2: `untrustedInput` true, the
  other seven tags false). Exempting that page needs a changed line in an existing check, which needs a verifier ruling.
  As a result the upload pages stay outside the probe-wide checks, as they were in t_upload.py. The plain-input page
  keeps t_upload's own probe check (webdriver, CDP, untrusted input, globals). Covering every upload page is proposed as a
  follow-up. The focus-steal check samples every command, uploads included, so t_upload's "focus: frontmost app
  unchanged by upload" is dropped. B6's per-command INFO lines show `none` for the upload commands, because B6 reads page
  rows captured before them. The upload's own focus/blur INFO line stays.
- **Tightened.** The off-screen honeypot refusal now always runs (t_upload skipped it when the snapshot did not list the
  ref), and its ref is required by the first upload check.
- **Tests commit.** `57aecf45` adds the coverage test and changes one docstring line in `abx/tests/test_upload.py` (it
  named t_upload.py). After that commit, `abx/tests` and t_abx.py change only by added lines.
- Undo: revert the #188 squash commit. That restores t_upload.py, which still runs on its own ports, 9339 and 8783.
- **Test-line ruling (r1-verifier, burn-down loop 4, 2026-12-07): accepted.** (1) `abx/tests/test_upload.py`, one
  changed line in the tests commit `57aecf45`: the module docstring names t_abx.py instead of t_upload.py as the
  real-Chrome proof. No assertion or test body changed. (2) After `57aecf45`, `abx/tests` and t_abx.py change only by
  added lines (188 added, 0 removed; no merge commits): `evidence/issues/188-upload-in-t-abx/r1-verifier/tests-untouched.txt`.
  (3) `stealth-check/t_upload.py` is deleted. Each of its gating checks maps to a t_abx.py `upload:` check that asserts
  the same or more: open and snapshot merge into one check that now also requires the honeypot's ref; the honeypot
  refusal always runs; the probe check compares exact values; the "no file" checks also require the page's row. The one
  check dropped is "focus: frontmost app unchanged by upload": the focus-steal check covers every command, the uploads
  included, because `check_upload()` runs before `check_focus()`. Main's t_upload.py (28/28, focus check INFO on a locked
  screen: `r1-verifier/t_upload-main.txt`) and the branch's 30 `upload:` checks (all PASS:
  `r1-verifier/integration-branch.txt`) were run the same evening. Undo: revert the #188 squash commit.
- **Gatekeeper (burn-down loop 4, 2026-12-07).** No unruled test change (`evidence/issues/188-upload-in-t-abx/r1-gatekeeper/tests-untouched.txt`).
  Nits and proposals filed, not fixed here: #269 (upload pages outside the probe-wide checks; two proposals merged
  into one), #270 (V1), #271 (chrome_main_pid helper flake), #272 (RV2). RV1 is left as the file's convention.

## #273 `wait --text` and whitespace (burn-down loop 4, 2026-12-07)
- **Any run of whitespace matches one space, on both sides, by one rule.** The page text and the wanted string are
  both collapsed in the isolated world with `.replace(/\s+/g, ' ')`, the page text with a space added at each end
  first. Why: a name `snapshot` prints with one space (a no-break space, a `<br>`, two table cells in the page) timed
  out. One rule on both sides keeps every match main made, since a substring of the raw text is still a substring once
  both are collapsed the same way. Round 1 collapsed the wanted string with Python `split()`, which disagrees with JS
  `\s` on U+FEFF and U+001C–U+001F, and three waits that pass on main timed out (`r1-verifier/compare.txt`). Edges
  accepted: text now matches across a line or cell boundary (`spots Book`); a string copied from `snapshot` across
  U+0085 or U+001C–U+001F still misses, as on main (`snapshot` splits names on them, JS `\s` does not). `abx text`
  output is unchanged. Evidence: `evidence/issues/273-wait-text-whitespace/rf1-coder/compare.txt` (raw
  `repro-main.txt`, `repro-fix.txt`).
- **A space at an edge of the wanted string is kept (RV2-1, burn-down loop 5, 2026-12-18).** Review round 1 had the
  wanted string trimmed, so that a string copied with a line break at the page's start or end still matched (RV1).
  Review round 2 found that the trim also dropped a space the agent typed at an edge: `wait --text ' 4 spots'` exited
  0 on a page with only `14 spots`, where main times out (`r2-review/trim-repro.txt`). Now the wanted string keeps its
  edges, and the page text gets a space at each end instead: a space at an edge matches whitespace on the page or the
  page's start or end, never the middle of a word. Evidence: `evidence/issues/273-wait-text-whitespace/c2-coder/`
  (`red.txt`, `unit.txt`). Undo: revert the #273 squash commit.
- **A unit test runs page JS in node (decided without the user).** `abx/tests/test_wait_text.py` answers each
  `Runtime.evaluate` by running the expression abx sends in `node`, so the test checks what JS's `\s` really matches
  rather than a Python model of it. The unit suite now needs `node` on PATH (README "Development"; GitHub's
  ubuntu-latest image has it; locally fnm). Undo: revert the #273 squash commit.
- **Test-line ruling (r2-verifier, burn-down loop 4, 2026-12-07): accepted.** `abx/tests/test_frames.py:93`, one
  changed line in 2a11bfc2: the FakeChrome reader finds wait's string with `\.includes\(("…")` and no longer requires
  the call to end the expression (`\)\s*$` dropped). Why it is not a weakening: the fake is a parser of the expression
  abx sends, and the fix wave's expression ends in `.replace(/\s+/g, ' ').trim())`, so the anchored regex found no
  string and answered every wait with the whole page text (truthy), which fails 6 frame tests at the head; the new
  regex on main's code passes all 37, so the change alone moves no result, and on the head all 37 pass
  (`evidence/issues/273-wait-text-whitespace/r2-verifier/test-change.txt`). Only the wait expression has
  `.includes("`; the other `.includes(` calls in page.py take no string literal. No assertion changed. Undo: revert
  2a11bfc2 together with 319efa6a.
- **Test-line ruling (r4-verifier, burn-down loop 5, 2026-12-18): accepted.** `abx/tests/test_slow_page.py`, three
  changed lines in d8783c10. Main's #235 fake Chrome answered wait's expression only when it starts with
  `(TEXT_JS).includes(`. The new fake answers any expression that holds `TEXT_JS` and `.includes(`, and reads the
  JSON string right after the first `.includes(`. Why it is not a weakening: #273's expression starts with `(' ' + `,
  so with the old fake `test_wait_keeps_waiting_while_chrome_holds_the_page_for_a_navigation` fails at the head; the
  new fake passes all 9 tests on main's code, so the change alone moves no result; and the fake still decides by the
  string, since that test fails when it asks for `took 18`, which the page does not have
  (`evidence/issues/273-wait-text-whitespace/r4-verifier/ruling-mutations.txt`, variants A, B and C). `TEXT_JS` has
  no `.includes(` of its own, so the first one is wait's. No assertion changed. Undo: revert d8783c10 together with
  cda09b30.
- **Test-line ruling (r4-verifier, burn-down loop 5, 2026-12-18): accepted.** `stealth-check/t_abx.py`, the conflict
  resolution in merge eca30258. The #273 check name moves from `ALL_CHECKS[176]` to the end of the list, and
  `check_wait_spaces` reports it as `ALL_CHECKS[230]`. Why: main added checks that use indices 176 to 229. The name's
  text is unchanged and every line from main is kept: at the head, index 230 is the #273 name and index 176 is main's
  #274 name (`r4-verifier/t_abx-index-ruling.txt`, `r4-verifier/tests-untouched.txt`). Four integration runs at the
  head report the #273 check PASS under that name (`r4-verifier/integration-flake.txt`). Undo: revert the #273
  squash commit.

## Test-change ruling: abx/tests/CONTRACT.md:50 in #274 (2026-12-07, burn-down loop 4, r2 verifier)
- **What.** Fix wave rf1 (4283f3c7, finding V2) adds the words `required, invalid,` to the `format_snapshot` row's
  states list, between `readonly` and `focused`. No other word on the line changes. It is the only removed or changed
  line under `abx/tests` and `stealth-check/t_abx.py` since tests commit 4f572f5c, and the branch has no merge commits
  (`evidence/issues/274-required-invalid-states/r2-verifier/tests-untouched.txt`).
- **Ruling: accepted.** The row now states what the code does: the order it lists equals `STATES` in `abx/abx/page.py`
  word for word (`r2-verifier/contract-ruling.txt`). No assertion is weakened. The change names two states the snapshot
  now prints, which `test_snapshot.py` (two cases added in 4f572f5c) and t_abx check 176 pin. The same steps on main and
  the branch differ only by these two words (`r2-verifier/main-vs-branch.txt`). Same shape as the #164 ruling on
  `readonly`.
- **Undo.** Restore main's line; the contract would then omit two states the code prints.

### #274 rvf1 verifier ruling on the RV2 test change (2026-12-07, burn-down loop 4)
- **What.** Review fix wave rvf1 (619fbfaa, finding RV2) changes `test_required_and_invalid_fields_are_marked` in
  `abx/tests/test_snapshot.py`: it drops the docstring sentence "A spelling mark is not a refusal.", the Notes node
  that carried `invalid: "spelling"`, Notes from the root's children, and `- textbox "Notes" [e6]` from the expected
  lines (5 lines removed, 3 added). The Name, I agree and Phone nodes and their expected lines are unchanged. Apart from
  4283f3c7 (CONTRACT.md:50, ruled above), these are the only removed or changed lines under `abx/tests` and
  `stealth-check/t_abx.py` since tests commit 4f572f5c; the branch has no merge commits
  (`evidence/issues/274-required-invalid-states/rvf1-verifier/tests-untouched.txt`).
- **Ruling: accepted.** The removed case asserted a shape Chrome never sends. Chrome 158 sends `aria-invalid="spelling"`
  as `invalid: "true"` (`rf1-coder/v1-ax-raw.txt`), and at HEAD acfbd773 a real snapshot of that field prints
  `- textbox "Spelling" = "teh" (invalid)` (`rvf1-verifier/main-vs-branch.txt`), as `DESIGN-abx.md` says. The kept
  case still fails when `required`/`invalid` leave `STATES` and when `invalid: "false"` counts as set
  (`rvf1-verifier/mutation.txt`, mutants 1 and 2). The one mutant only the Notes node caught prints any token other
  than `"false"` (mutant 3); on Chrome 158 every non-"false" `aria-invalid` value arrives as `"true"`, so that mutant
  prints the same `invalid` marks as the code for every value Chrome sends. No assertion a user can observe is weakened.
- **Undo.** Revert 619fbfaa; the test would again say a spelling mark prints nothing, which Chrome contradicts.
- **Gatekeeper (burn-down loop 4, 2026-12-08).** No unruled test change
  (`evidence/issues/274-required-invalid-states/r1-gatekeeper/tests-untouched.txt`). The verify loop did not reach its
  cap; the last verifier and reviewer gates pass with only the reviewer's nit R2-1 (DESIGN-abx.md:112-113 wording)
  open, deferred to #293 rather than run another fix wave for one doc line. The r2 verifier's proposal about the
  `invalid: "spelling"` test node was dropped as stale: 619fbfaa removed that node. Undo: fix #293, or revert the
  squash commit.

### #276 a block page's HTTP status counts like any other page's (2026-12-08, burn-down loop 4, coder r1)
- **What.** `Run.act` now reads the new document's HTTP status before its challenge check (`abx/abx/cli.py`), so a
  block page served with 429/503 holds the site, prints `backoff:` under the hand-off and logs its status. Side effect:
  a block page with any other status (a 403, a 200) now ends the domain's 429/503 streak, by DESIGN's rule "any other
  status resets n" (`Pacer.response`, `abx/abx/pace.py:149-151`). Main never read a block page's status, so it left the
  streak alone.
- **Why.** Main's exception was the bug, not a decision. Keeping the streak for block pages only would need the
  challenge known inside the status check, a second path, for one sequence: a 429, then a non-429/503 block page, then
  another 429 with no ordinary page between. There the second hold is 2 min (n=1) instead of 4 min (n=2); the block
  page has already doubled the pacing multiplier. Inferred from the code; not run.
- **Evidence.** `evidence/issues/276-challenge-status-backoff/r1-coder/unit.txt`
  (`test_a_block_page_served_with_403_logs_its_status`: a 403 block page logs 403 and starts no hold).
- **Undo.** In `check_status`, skip `Pacer.response` for a non-429/503 status when the page is a block page; or revert
  the squash commit.
- **Cost on the 503 side (gatekeeper, from verifier nit V1-N2).** A block page served with 503 now holds the site
  2-2.4 min even after the user clears it (`r1-verifier/e2e-branch.txt` scenario b: held 132 s). A third 429/503 in a
  row (n=3, 480-576 s) can pass the 540 s default `ABX_MAX_WAIT`, so that act is refused instead of slept. This is
  DESIGN's 429/503 rule as written, and SKILL.md tells the agent; whether real challenge pages are served with 503 is
  not checked.
- **Deferred (gatekeeper).** Not at the loop cap; open nits only. R1-N1 (SKILL.md:104 says the act succeeded when a
  block page prints `HTTP 403` under exit 3) is #298. The proposed follow-up "an act whose command fails after a
  navigation skips the status read" (two proposals, one finding, not reproduced) shares #207's root (work after `fn`
  is skipped when it raises), so it went onto #207 as a comment instead of a new issue. Undo: file it on its own.

### #280 a block page is a vendor's whole title (2026-12-08, burn-down loop 4, coder r1)
- **What.** `detect_challenge` (`abx/abx/page.py`) now matches the whole title, in any letter case, against the
  vendors' block-page titles (`Just a moment...`, `Attention Required! | Cloudflare`, `Access denied` alone or as
  `Access denied | <site> used Cloudflare to restrict access`, `Access to this page has been denied` with or without
  its `.`, `Pardon Our Interruption`) instead of finding one of four phrases anywhere in the title, in one case only.
  That adds Akamai's `Access Denied` and PerimeterX's title. Cost: a site's own deny page whose title only contains a
  phrase (`Access denied - Example Shop`, `Access denied | Example Shop`) no longer hands off; abx reads it as an
  ordinary page, as it already reads `403 Forbidden` or any other wording outside the list.
- **Fix wave rf1 (verifier V1).** r1 accepted `Access denied` followed by any ` | …`; under `re.I` that handed off an
  ordinary `Access Denied | Example Docs` page, which main reads as ordinary. The suffix is now Cloudflare's own
  wording only (`r1-verifier/e2e-branch.txt` docs row; `rf1-coder/e2e-after.txt`).
- **Why.** The issue's proposed fix. A phrase match hands off ordinary pages that quote an error (a Stack Overflow
  question, a GitHub issue): exit 3 on every look, and each one doubles every site's pacing for 24 h. A missed custom
  deny page leaves the agent reading a page that says it is denied (inferred, not run). The vendor titles come from
  their stock pages, as the issue says, not from a run here.
- **Evidence.** `evidence/issues/280-block-title-match/r1-coder/titles-main.txt` and `titles-branch.txt` (every title
  from the issue, main vs branch), `unit.txt`, `integration.txt` (check 186).
- **Undo.** Revert the squash commit, or add the missed title to `BLOCK_TITLES`.
- **Deferred (gatekeeper).** Not at the loop cap; open nits only. R1-N1 (REPORT.md and the PR body showed the
  fix-wave CONTRACT.md:51 ruling as pending) is fixed in both. R1-N2 (no unit row pins PerimeterX's title without its
  final `.`) is #305; it is a test addition the gatekeeper does not write, and the behaviour is shown in
  `r1-review/titles-edge.txt`. Undo: add the row to `test_akamai_and_perimeterx_block_titles` and close #305.

## Test-change ruling: abx/tests/CONTRACT.md:51 in #280 (2026-12-08, burn-down loop 4, r1 verifier)
- **What.** Tests commit f5a8ad4c rewrites the `detect_challenge` row's title rule: a whole title, any letter case, from
  the list `Just a moment...`, `Attention Required! | Cloudflare`, `Access denied` alone or followed by ` | …`,
  `Access to this page has been denied` with or without its `.`, `Pardon Our Interruption`, where main's row listed four
  phrases. It is the only removed or changed line under `abx/tests` and `stealth-check/t_abx.py`; `test_snapshot.py`
  and `t_abx.py` only gain lines, nothing changed after the tests commit, and the branch has no merge commits
  (`evidence/issues/280-block-title-match/r1-verifier/tests-untouched.txt`).
- **Ruling: accepted.** The issue asks for this row to be updated (#280, "Update ... abx/tests/CONTRACT.md:51"). It is
  the spec text, not an assertion: `test_block_page_titles` keeps its four titles and its negative row unchanged and
  still passes (`r1-verifier/unit.txt`). The row inherits finding V1 of the same round (the ` | …` suffix form, with
  any letter case, also catches an ordinary `Access Denied | Example Docs`); the fix wave that narrows the regex narrows
  this row too, and that change is ruled in its round.
- **Undo.** Restore main's line; the contract would then describe the phrase match #280 removes.

## Test-change ruling: abx/tests/CONTRACT.md:51 in #280 fix wave rf1 (2026-12-08, burn-down loop 4, r2 verifier)
- **What.** Fix-wave commit cc623e20 changes the `detect_challenge` row again: Cloudflare's `Access denied` form is now
  "alone or as `Access denied | <site> used Cloudflare to restrict access`" where the r1 row said "alone or followed by
  ` | …`". It is the only removed or changed test line after the tests commit f5a8ad4c; `test_snapshot.py` only gains
  the new `test_a_site_page_titled_access_denied_then_its_name_is_not_a_block_page` (66f9b6f3), `t_abx.py` is untouched
  in the fix wave, and the branch has no merge commits
  (`evidence/issues/280-block-title-match/r2-verifier/tests-untouched.txt`).
- **Ruling: accepted.** The r1 ruling foresaw it: the row narrows exactly as finding V1's fix narrows `BLOCK_TITLES`
  (`abx/abx/page.py:19`), so spec and code agree. It is spec text, not an assertion; no existing test row changes, and
  `test_cloudflare_access_denied_with_its_site_suffix` (the 1020 title) still passes (`r2-verifier/unit.txt`).
- **Undo.** Restore the r1 line; it would then describe the open ` | …` suffix that V1 showed hands off an ordinary
  `Access Denied | Example Docs` page.

## abx never reaches its own Chrome through a proxy (2026-12-08, #281, burn-down loop 4, r1 coder)
- **What.** `chrome.ws_url` opens `/json/version` with `urllib.request.build_opener(ProxyHandler({}))`, and
  `CDP.connect` passes `proxy=None` to websockets' `connect`. Neither honours `http_proxy`/`https_proxy` nor macOS's
  system web proxy for `127.0.0.1:<port>` any more. `abx/pyproject.toml` requires `websockets>=15`: 13.1 and 14.2
  have no `proxy=` (`evidence/issues/281-loopback-no-proxy/r1-coder/websockets-proxy-arg.txt`); the lock already
  pinned 17.4, so only its specifier line changed.
- **Why.** A proxy answered for Chrome. One that refused made a healthy Chrome read as `port N is in use by another
  program`; one that was not running read as no Chrome, so abx launched a second one and failed after 15 s (#177's
  stray launch). The macOS system-proxy path was simulated by patching urllib's sysconf lookups, not by changing the
  machine's settings (`r1-coder/proof-main.txt`, `proof-branch.txt`, mode `system`).
- **Why at the two call sites**, not `no_proxy` set in `os.environ` at start: an environment change reaches every
  child process abx starts, and these two are the only connections to the debugging port in `abx/abx`.
- **Not a tell.** Only the hop between abx and its own Chrome changes; page traffic still follows Chrome's own proxy
  settings. No CDP method, flag or allowlist change.
- **Test fixture.** `urlopen` keeps the opener of its first call, with that call's proxies, for the life of the
  process, so the fixture clears it (`urllib.request.install_opener(None)`) as each abx command starts fresh. Without
  that the `ensure` cases passed on main in a whole-file run (`r1-coder/red-order-dependence.txt`).
- **Undo.** Revert the #281 squash commit.

## Ruling: #281 test lines changed (2026-12-08, burn-down loop 4, r1 verifier)
- **Lines.** One: `abx/tests/test_launch.py` import `from abx import chrome, cli` became `from abx import cdp, chrome, cli`
  inside the tests commit `0aad8021` itself. No test line was added, removed or changed after it
  (`evidence/issues/281-loopback-no-proxy/r1-verifier/tests-diff.txt`). The tests commit was amended once before any
  push (`189d3845` → `0aad8021`, added lines only: `r1-coder/tests-amend.diff`); the branch was pushed once.
- **Ruling.** Accepted. The import only widens to the module the new websocket cases call (`cdp.CDP.connect`); no
  assertion, fixture or existing case changed, and every pre-existing `test_launch.py` case still runs and passes
  (`r1-verifier/unit.txt`, 707 passed; `r1-verifier/red-on-main.txt`, 13 old cases pass on main's code).
- **Undo.** None needed; reverting the #281 squash commit restores the old import.

## Refs bind to the document a snapshot read, not to its URL (2026-12-08, #282, burn-down loop 4, r1 coder)
- **What.** `snapshot` saves `snapshot: {targetId, doc, frames}`. `doc` is the page document's identity,
  `performance.timeOrigin` (`DOC_JS[0]`, which `act` already reads), read before its AX tree; each out-of-process
  frame's entry gains its own `doc`, also read before its AX tree. `check_ref` refuses a ref when the tab now reads
  another document, or none; `frame_tab` does the same for each out-of-process frame on a frame ref's way to its node.
  The URL compare and the saved `url` are gone.
- **Why.** Backend node ids restart in each renderer process, so the same URL loaded in another process gave an old ref
  to another node, and abx pressed it and printed ok: `Cancel 9:20 AM` pressed `Cancel 8:10 AM`, and step 1's `Help`
  pressed step 2's `Pay $450 now` in a booking frame
  (`evidence/issues/282-ref-document-binding/r1-coder/repro-main.txt`).
  A click whose handler only called `history.replaceState` made the next ref on the same live document read as stale.
- **Choices made without you.** (1) `timeOrigin` as the identity: one per document; unchanged by `pushState`,
  `replaceState`, `#hash` and a back/forward-cache restore, which brings back the same document
  (`r1-coder/repro-branch.txt`, back case: the old ref still clicks its own row). (2) Read before the AX tree, so a load
  in between makes the refs stale, never wrong (`test_refs_of_a_document_replaced_while_snapshot_read_it_are_refused`).
  (3) An in-process frame is not bound itself: its nodes are numbered in its parent's process, which never reuses a
  number, and the parent is checked; reading its identity before its AX tree would run script in an in-process
  vendor frame before the vendor check, which needs that AX tree (TELLS B13). (4) A document whose identity cannot be
  read binds nothing: its refs are refused. (5) An agent state saved by an older abx (`url`, no `doc`) refuses its
  refs once; the agent takes a new snapshot.
- **Not a tell.** No new CDP method: the identity read is the abx isolated-world eval (`Page.createIsolatedWorld`,
  `Runtime.evaluate`) that `snapshot` already ran in every listed frame for its challenge check. `text` and
  `wait --text` listings now read each out-of-process frame's identity too: one more eval per such frame per listing.
- **Residual (inferred, not run).** As on main, the page check runs before the act's pacing wait; a load of the same
  URL in a new process during that wait is not caught for the page. Deferred to #309 (gatekeeper, loop 4).
- **Test change (needs the r1 verifier's ruling).** Tests commit `1b72c51b` changes seven existing lines. After it,
  `test_stale_ref.py` only gains lines (a fake page whose identity cannot be read, and the test that its refs are
  refused, which pins the `doc is not None` guard: `r1-coder/mutants.txt`).
  `test_frames.py:189` and `test_snapshot.py:256` asserted the saved `url` and now assert the saved `doc` (the
  snapshot stores the identity instead). `test_frames.py:214,216` (`STATE`), `test_select.py:141` and
  `test_type.py:64,201` hand-build a snapshot state for an act and gain `"doc": 1.0`, the identity their fake tabs now
  answer (their `url` is kept, so they still pass on main's code: `r1-coder/red.txt`). The fake tabs that could not
  answer the read gain lines only (`test_select.py` `FakeTab.eval`, `test_type.py` `answers[cli.DOC_JS]`, two
  `test_snapshot.py` `FakeTab.read`).
- **Undo.** Revert the #282 squash commit; agents' next refs are then checked by URL again.

## Ruling: #282 test lines changed (2026-12-08, burn-down loop 4, r1 verifier)
- **Lines.** Seven existing lines, all inside the tests commit `1b72c51b`; after it the branch only adds lines
  (`5d1719ff`: 14 added to `test_stale_ref.py`, 0 removed; no merge commits:
  `evidence/issues/282-ref-document-binding/r1-verifier/tests-diff.txt`). Two assertions on the saved snapshot state
  (`test_frames.py:189`, `test_snapshot.py:256`) read `doc` where they read `url`; five hand-built snapshot states
  (`test_frames.py` `STATE`, two lines; `test_select.py:141`; `test_type.py:64,201`) gain `"doc": 1.0` and keep `url`.
- **Ruling.** Accepted. The state the two assertions pin changed shape by design (the identity replaces the URL), and
  each still pins the same contract with the same strength: the snapshot saves what later acts check, and `--find`
  saves it too. The five fixtures only add the field the new check reads; nothing is removed from them, no case is
  skipped or loosened. On main's code the branch's versions of the four touched files pass except the two state
  assertions, which fail on the missing `doc` as expected (`r1-verifier/changed-tests-on-main.txt`: 160 passed; the
  other 10 failures are the new `test_stale_ref.py` cases), so the fixture edits hide no behaviour main had.
- **Undo.** None needed; reverting the #282 squash commit restores the old lines.

## `type` clicks a date or time field's first part (2026-12-08, #283, burn-down loop 4, r1 coder)
- **What.** `type` on an `<input type=date|time|month|week|datetime-local>` presses inside the field's first part
  (the first `role=spinbutton` element in its user-agent shadow tree: Month in an en-US date field, Hours in a time
  field), not at a random point of the whole box. Chrome sends keys to the part a click lands on, so a click on Day or
  Year started the date there and abx printed `ok` (`02/16/2029` set `162029-01-02`:
  `evidence/issues/283-date-field-type/r1-coder/main-repro.txt`, 2 of 5 runs wrong). Branch: 5 of 5 dates
  (`r1-coder/branch-repro.txt`) and 5 of 5 times (`r1-coder/branch-repro-time.txt`).
- **Why this and not the issue's fallback (refuse the field's ref).** The field's ref is the one an agent finds by
  label, and the one #134 will list by default; a refusal would send every agent to the Month ref. Clicking the first
  part is what a person filling the field does.
- **Not a tell.** No new CDP method. `DOM.describeNode` (allowlisted since #9) now also reads a date or time input's
  subtree (`depth -1, pierce`): read-only, no domain enabled, no script in the page (TELLS B13, probe:
  `r1-coder/probe-describe.txt`). `type` makes one more isolated-world call (`DATE_FIELD_JS`), like `NO_TEXT_JS`, and
  on a date or time field the guarded click's own `STYLE_JS` check on each part until one is shown. The click is the
  ordinary guarded path at a random point 20-80% inside the part's box.
- **Limits.** The parts come in the locale's order (en-US: month first); the SKILL recipe's `MM/DD/YYYY` assumes it.
  A part the page hides (`::-webkit-datetime-edit-month-field{display:none}`) is skipped for the next one it shows,
  as a person would click Day there; with no shown part, `type` clicks the box as before (rf1, after r1 verifier V1:
  the first cut pressed the hidden Month part and refused `not clickable (hidden)` where main set the date,
  `r1-verifier/edge/main/edge.txt` vs `edge/branch/edge.txt`, Nomonth rows).
- **Undo.** Revert the #283 squash commit.

## Ruling: #283 test lines changed in fix wave rf1 (2026-12-08, burn-down loop 4, r2 verifier)
- **What changed.** `b18d4c88` changes two lines of `abx/tests/test_type.py` that `880e3fe8` added after the tests
  commit `1cdfdd9a`: the hidden-first-part test now builds its field from `NOMONTH_PARTS` (Day where a hidden Month
  leaves it, as Chrome lays out a `display:none` Month) instead of `DATE_PARTS`, and asserts the press inside that Day
  box. No line of the `1cdfdd9a` baseline is removed or changed (`git diff 1cdfdd9a HEAD` on the tests: 43 added, 0
  removed; `evidence/issues/283-date-field-type/r2-verifier/tests-untouched.txt`, `tests-log-p.txt`).
- **Ruling.** Accepted. The test pins the same contract (press the first shown part, then type every key) and gets
  stricter: Day now sits left of the 20-80% band a whole-box click lands in, so a fix that clicks the box when Month is
  hidden fails every run. Measured with that mutant: the `880e3fe8` version caught it in 15 of 20 runs, the `b18d4c88`
  version in 20 of 20 (`r2-verifier/test-ruling-mutant.txt`). The layout also matches Chrome's, where a hidden Month
  leaves no gap.
- **Undo.** None needed; reverting the #283 squash commit removes both versions.

## #283 merged with open nits deferred to #313 (2026-12-08, burn-down loop 4, gatekeeper)
- **What.** PR #310 merges with five nits open (RV1, R2-1, r1 R2/V2, R3, R4) and two pre-existing bugs the rounds
  found filed on their own (#311 month and datetime-local, #312 a date field with every part hidden). The nits are
  in #313.
- **Why.** The merge rule holds: the last verifier (rvf1) and reviewer (r2) gates pass with no blocking finding and
  no failed check, and main does no better than the branch on any case (`r2-verifier/main-vs-branch.txt`). Nits do
  not need a fix wave, and #311/#312 happen on main too.
- **Evidence.** `evidence/issues/283-date-field-type/gates.txt`, `rebased-tests.txt`, `REPORT.md`.
- **Undo.** Reopen #283, or work #313.

## A "Leave site?" an act raises is answered Stay and handed to the user (2026-12-08, #284, burn-down loop 4, r1 coder)
- **What.** `Run.on_dialog`: when abx dismisses a `beforeunload` (the default answer, after the usual
  `human.dialog_ms` pause), the act ends there with exit 3, line 1 `error: this page asks before leaving ("Leave
  site?") and abx stayed on it — ask the user whether to leave (changes made there may not be saved), then continue`,
  then `dialog: beforeunload "" -> dismissed` with no `--dialog accept` hint. Every act gets it: `back` through
  history, `open`, a link click, an Enter that submits. `--dialog accept` still leaves, as on main.
- **Why.** On main `back` printed `ok` on a page it never left and `open` exited 1 `navigation failed:
  net::ERR_ABORTED`, each with a hint to rerun with `--dialog accept`, which drops what the page holds without the
  user (`evidence/issues/284-leave-guard-handoff/r1-coder/repro-main.txt`). SKILL.md already gave that choice to the
  user on the close path (#106). Branch: `r1-coder/repro-branch.txt`, `r1-coder/repro-click-key-branch.txt`.
- **Decided without the user: answer Stay, then hand off, instead of leaving Chrome's dialog up as the close path
  does.** A spike that raised before answering (`r1-coder/spike-option-leave-open.txt`) left the dialog up and the
  tab blocked: every later command times out (`page not responding`) until someone clicks in the agent window, a user
  following from another device cannot answer at all, and `/json/list` already shows the `open` target's URL while the
  page has not left. Answering Cancel keeps the page, its data and the agent window usable, and the user answers in
  chat; the agent leaves only on their word, with `--dialog accept`. The close path keeps its #106 behaviour: abx does
  not enable Page on the tab it closes, so it never sees that dialog; changing that is a TELLS B11 decision outside
  this issue.
- **Not a tell.** No new CDP method and no new call: the same `Page.handleJavaScriptDialog {accept: false}` after the
  same pause as on main; the act only stops sooner.
- **Undo.** Revert the #284 squash commit.

## #284 merged with open nits deferred to #316 (2026-12-08, burn-down loop 4, gatekeeper)
- **What.** PR #314 merges with four nits open (V284-1, R284-1, R284-2, R284-3), which are in #316. The coder's
  C284-1 (the close path still leaves Chrome's "Leave site?" up) is filed as #315, because it needs a TELLS B11 ruling.
- **Why.** The merge rule holds. The r1 verifier and r1 reviewer gates pass with no blocking finding and no failed
  check. The reviewer read the final code, since only evidence commits follow it. The tests commit only adds lines.
  The unit suite passes on the branch after `git merge origin/main` (728 passed). Main does no better than the branch
  on any step (`r1-verifier/main-vs-branch.txt`). Nits do not need a fix wave.
- **Evidence.** `evidence/issues/284-leave-guard-handoff/gates.txt`, `rebased-tests.txt`, `gk-tests-untouched.txt`,
  `REPORT.md`.
- **Undo.** Reopen #284, or work #316.

## A page Chrome shows from its cache is no answer from the site (2026-12-08, #285, burn-down loop 4, r1 coder)
- **What.** `Run.check_status` calls `Pacer.response` only for a document the site sent for this act. Two kinds of
  document are skipped. One has a navigation entry with `transferSize` 0 (`TRANSFER_JS`, one more isolated-world read
  after a new document). The other has a `performance.timeOrigin` older than the document the act left (a
  back/forward-cache restore). The status is still logged, and an error status prints as
  `HTTP <status> (from Chrome's cache; nothing was sent)`.
- **Decided without the user: compare the two documents instead of the issue's `type == "back_forward"` after `back`.**
  A restore keeps its first load's `navigate` entry whether `abx back` or the page's own `history.back()` caused it
  (`evidence/issues/285-cached-entry-pacing/r1-coder/repro/entries.txt` C, D). The type rule misses the second one, a
  click on a site's own Back button. The `timeOrigin` rule needs no command name in `check_status`. Its blind spot is a
  restore going *forward* (`history.forward()` from a page script), which still counts as it does on main.
  Chrome 158's `back-forward-cache-restoration` entries stay empty, so they cannot be used.
- **Decided without the user: Chrome's own error page always counts as sent.** For an empty-body 429, that page reads
  `transferSize` 0 and `deliveryType` "cache" even on a fresh fetch (`r1-coder/repro/empty429.txt`). The issue's
  `transferSize > 0` rule alone would stop holding the site after a real empty-body 429, an early retry (TELLS D12).
  The cost: a cached empty-body 429 shown again by `back` still counts, as on main. For the same reason a value that
  cannot be read counts as sent.
- **Not a tell.** No new CDP method. `Runtime.evaluate` in abx's isolated world is already used for `DOC_JS`.
- **Undo.** Revert the #285 squash commit.

## Ruling: #285 test lines changed (2026-12-08, burn-down loop 4, r1 verifier)
- **Lines.** `stealth-check/t_abx.py` check 195 only, in `a9027aa2` after the tests commit `35334b98` (10 lines removed
  or changed, 15 added; `abx/tests` untouched; no merge commits:
  `evidence/issues/285-cached-entry-pacing/r1-verifier/tests-diff.txt`). The check now goes back to a cacheable 200
  page `/ok` that writes "restored from the back/forward cache" on `pageshow(persisted)`, where it went back to a
  no-store `/ok-ns`. It also reads `abx text` and requires that text. Only `/busy-ns` and `/empty` stay no-store.
- **Ruling.** Accepted. The old premise was wrong for the headed integration Chrome. It never keeps a no-store page in
  its back/forward cache, so `back` fetched `/ok-ns` again, a real 200 (`r1-coder/integration-1.txt`: server hits
  during back `['/ok-ns']`; `r1-coder/repro/replay195-nostore.txt`: `MainResourceHasCacheControlNoStore`). Ending the
  streak there is correct. Every earlier condition stays (exit 0, url, no request, streak `{::1: 1}` before and after),
  and the page's own proof of a restore is added, so the check is stricter. It still fails on main's code: the same
  headed replay on main ends the streak (`r1-verifier/replay195-main.txt`: backoff `{}`, page restored, no request)
  and keeps it on the branch (`r1-verifier/replay195-branch.txt`: `{'::1': 1}`). Checks 194 and 196 are unchanged.
- **Undo.** None needed; reverting the #285 squash commit removes the check.

## #285 fix wave: a document that reads older is timed on its own clock (2026-12-08, burn-down loop 4, rf1 coder)
- **What.** V285-1 (r1 verifier). `check_status` took any document whose `performance.timeOrigin` is older than the
  page the act left for a back/forward-cache restore. Now such a document must also be older on its own clock: its
  `performance.now()` (`AGE_JS`, one more isolated-world read, only for a document that reads older) exceeds the time
  abx's `time.monotonic()` saw pass since the command began (`Run.started`). Otherwise it counts as sent.
- **Why.** The premise V285-1 assumed, measured: each renderer process fixes the wall-clock offset behind
  `timeOrigin` once. Tabs opened about 20 to 90 s after a first one read later by the wall-vs-monotonic drift Python measured
  at their opening (95/163/242/320 us against 90/169/248/326 us), and keep that offset
  (`evidence/issues/285-cached-entry-pacing/rf1-coder/repro/skew-short.txt`). This Mac's wall clock drifts 3.65 ppm
  against `mach_absolute_time` now and 1.5 s since boot, and `mach_absolute_time` (Chrome's and Python's monotonic
  clock) stops in a sleep (`rf1-coder/repro/clocks.txt`). So after days of uptime or a sleep, a fresh 429 in an older
  renderer process could read older than the page left and set no hold (TELLS D12). Not reproduced end to end: that
  needs a skew larger than the gap between two acts, i.e. days-old processes or a machine sleep, and this run may not
  sleep the shared machine. Real Chrome: fetched pages are younger than the step, restores older
  (`rf1-coder/repro/age.txt`).
- **Decided without the user: keep the order as the first test, and time only a document that reads older.** The order
  can now only make a document count as sent, never drop a hold. A rule on the age alone would also catch a restore
  going forward (`age.txt` J; the r1 nit V285-3), but every act test fake in five more files answers unknown reads with
  a non-number and would need to answer this read too. That blind spot stays as on main.
- **Test lines changed after the tests commit, for the rf1 verifier to rule (not the coder).** `abx/tests/test_status.py`
  in `5cdb075c`: `EntryCDP` also answers the age read (docstring and signature changed, lines added), and
  `test_a_page_restored_from_the_back_forward_cache_keeps_the_streak` gives its restored page `age=60_000`, since a
  restore is now also told by its own clock. Its assertions are unchanged. One test added, red on the unfixed code
  (`rf1-coder/red.txt`).
- **Undo.** Revert the fix commit; the test commit then fails one test.

## Ruling: #285 test lines changed in fix wave rf1 (2026-12-08, burn-down loop 4, r2 verifier)
- **Lines.** `abx/tests/test_status.py` in `5cdb075c`, after the tests commit `35334b98`: 3 lines changed, 20 added;
  `stealth-check/t_abx.py` untouched in this wave; no merge commits
  (`evidence/issues/285-cached-entry-pacing/r2-verifier/tests-diff.txt`). The `EntryCDP` docstring gains a sentence,
  its signature gains `age=0`, and `test_a_page_restored_from_the_back_forward_cache_keeps_the_streak` gives its
  restored page `age=60_000`. Assertions unchanged.
- **Ruling.** Accepted. The fake now answers the age read the fixed code makes, and `age=60_000` models what real
  Chrome reports for a restore: its own clock says it began before the command (`rf1-coder/repro/age.txt` C, D, H:
  3618 to 3623 ms against a 1208 ms step; `r2-verifier/age-margin.txt`: 7.3 s and 10.9 s against 1.0 s and 2.6 s
  commands). The line is load-bearing. With `age=0` put back, both parametrized cases fail at HEAD
  (`r2-verifier/test-change-mutation.txt`). The test still fails on main (`r2-verifier/red-green.txt`), and a restore
  now has to pass two signals, not one, so it asks more of the code.
- **Undo.** None needed; reverting the #285 squash commit removes both versions.

## An editing host with no control role is a textbox line (2026-12-08, #286, burn-down loop 4, r1 coder)
- **Decision.** `format_snapshot` lists a node whose AX properties carry both `editable` and `focusable` as `textbox`
  when Chrome gave it no control role (not in `INTERACTIVE`) and it is not the document (`RootWebArea`). No new CDP
  method, no new input: the line only gives `type` a ref it already handles.
- **Why that test.** Chrome 158 marks the editing host itself editable and focusable, and the paragraphs, text and
  line breaks inside it editable only; a text input's inner wrapper is editable only too
  (`evidence/issues/286-contenteditable-textbox/r1-coder/ax-editable-nodes.txt`). The pair alone does not pick one node
  per editor, though: an element inside an editor that is focusable of its own (a `tabindex` child, a mention chip) is
  editable and focusable too (verifier r1 V2, `r1-verifier/edges-render.txt`; `rf1-coder/caps/ax_nested.html.json`).
  Such a node sits under an editable control (the editor's own line, or a link or heading inside it), and rf1 rules it
  out on that.
- **Decided without the user (rf1): the control above, not the AX parent.** The verifier proposed "its AX parent is not
  editable". Chrome ignores some wrappers inside an editor, and an ignored node carries no properties: in
  `<div contenteditable><div><div tabindex=0>` the middle `<div>` is ignored, so the parent test lists the tabindex
  child again (`rf1-coder/repro-main-vs-head.txt`, nested.html e50). The control the walk is inside is never ignored.
  The cost: an editor nested in a `contenteditable=false` island of another editor (a widget caption) gets no line of
  its own; its text stays in the outer editor's value. On main it had no line either
  (`rf1-coder/render-main-vs-fix.txt`, nested.html).
- **Text past the cut keeps its lines (rf1, verifier V1; narrowed in rf2, verifier R2V1).** An editor this entry
  lists as textbox shows its text as the value only when its line shows the whole value (`VALUE_CUT`, 100 chars). One
  holding more lists its text under its line, as main listed it, so `--find` still reaches it
  (`rf1-coder/find-main-head-fix.txt`). A field Chrome gives a control role (a textarea, an input, a role=textbox
  editor) keeps main's rule: its cut value, no text lines. rf1 had listed their text too, and a long one filled the
  12000-char snapshot and pushed out the buttons after it (`r2-verifier/e2e/`, `rf2-coder/e2e/`).
- **Decided without the user (rf1): `--find` reads a line's value too.** A short editor's text is its line's value
  with no text line under it (the r1 test pins that), and `--find` read role and name only, so `--find "has text"` on
  fields.html found main's `StaticText "has text"` line and nothing on the branch (`rf1-coder/find-main-head-fix.txt`).
  `--find` now also matches the whole value, so it finds an editor by its text and a filled field by what it holds; it
  only ever adds hits, never removes one. Refs, urls and states are still not matched. SKILL.md and `--help` say so.
- **Decided without the user: any non-control role, not only `generic`.** The issue proposed `generic`. A
  `<p contenteditable>` is `paragraph`, a named `<section contenteditable>` is `region` and a contenteditable heading is
  `heading` (`r1-coder/ax_shapes.json`, rendered on main and the branch in
  `r1-coder/shapes-render-main-vs-branch.txt`); the first two have no line on main either. A contenteditable heading,
  listed as `heading` on main, is now `textbox` with its text as the value, under the same ref: the line now says the
  agent can type there.
- **Decided without the user: the document is left out.** A designMode document's `RootWebArea` is editable and
  focusable too (`ax_shapes.json`), and so is its body; leaving the document out gives that editor one line, its
  body's, not two nested ones.
- **Undo.** Revert the fix commit; the #286 tests then fail.

## #286 merged with open nits deferred to #321 (2026-12-08, burn-down loop 4, gatekeeper)
- **What.** PR #319 merges with three review nits open (R1-N1, R1-N2, R1-N3), which are in #321. R3V-N1 is the #34
  flake, already in #149.
- **Why.** The merge rule holds. The r3 verifier and r1 reviewer gates pass with no blocking finding and no failed
  check. The reviewer read the final code, since only evidence commits follow it. Test lines were only added since the
  tests commit, so nothing needs a ruling. The unit suite passes on the branch after `git merge origin/main` (739
  passed). Main does no better than the branch on any of the 17 regression rows. Nits do not need a fix wave.
- **Evidence.** `evidence/issues/286-contenteditable-textbox/gates.txt`, `rebased-tests.txt`, `REPORT.md`,
  `r3-verifier/e2e/regression-main-vs-branch.txt`.
- **Undo.** Reopen #286, or work #321.

## #287: a far act wheels from a point that moves the target's container (2026-12-08, burn-down loop 4, r1 coder)
- **What.** Before `click`/`hover`/`type` wheels a far target into view, `Tab._wheel_point` hit-tests the point
  (`DOM.getNodeForLocation`, already allowed) and runs `WHEEL_JS` on the node there: the wheel goes from it only when
  the node is in the page's own document, outside the focused element, and its scroll container (itself included) is
  the one to move (the page, or the target's scroll box). Tried in order: where the pointer rests, then near the
  target's column on rows from the middle out. With none, main's choice stands. A wheel that left the box where it was
  is tried once more from a point off the node the pointer rests on before `off-screen`. No new CDP method, no new
  input event type. Evidence: `evidence/issues/287-wheel-under-pointer/r1-coder/repro-main.txt` (main: 12 of 12
  far acts `off-screen`) and `repro-branch.txt`.
- **Decided without the user: one more try after any wheel that moved nothing**, not only after one at a pointer that
  was kept (the issue's proposal). On map.html the pointer rests on the focused `Zoom in` button, so it is moved; the
  first new point, in the target's column on the middle row, is over the map, which zooms and cancels the wheel. The
  issue's rule would still end in `off-screen` there.
- **Decided without the user: the map's zoom.** The issue's Done-when names three pages and also says "the map's zoom
  ... stay unchanged". A map that is not focused shows nothing that says it takes the wheel; seeing its listener needs
  `DOMDebugger.getEventListeners`, off the allowlist (a stealth decision this issue does not take). So the map check
  (t_abx.py check 202) proves the click lands in one command and records the zoom. Whether the zoom moves depends on
  where the middle row falls: in the integration Chrome it stays 11 in 3 of 3 runs (`r1-coder/integration.txt`); in
  a headless 1200x800 window the middle row is over the map and it moves for one wheel burst, 11 -> 5 or 6
  (`r1-coder/repro-branch.txt`). A map that keeps focus after a click on it (a `tabindex` container) is moved off by
  the focus rule.
- **Decided without the user: the focused element counts as taking the wheel whatever it is** (a button, a text
  field), not only a number field. Cost: one pointer move before the wheel after a click on such an element. Why: a
  focusable widget that takes the wheel is caught the same way, and the move is the usual path.
- **Decided without the user: no fixed spot.** Rows at 0.5, 0.7, 0.3, 0.9, 0.1 of the area, each +-0.05, and an x
  within 12 px of the target's click x: the wheel's position is never exactly the later click's x or a fixed row.
- **Not judged: a point in a frame.** A point over an in-process iframe hits a node of that frame, so it is never
  chosen; with no other point, main's choice stands, so a target inside an iframe is wheeled as on main. A resting
  pointer over such an iframe is now moved onto the page's own content for a page scroll. An out-of-process iframe
  hit-tests as its `<iframe>` element in the page and is judged as page content, as on main. Both are #244's ground;
  `scroll` itself is unchanged.
- **Undo.** Revert the fix commit; t_abx.py checks 199-202 and `abx/tests/test_wheel_point.py` fail again.

## #287 fix wave: a lost wheel step ends the burst and is never repeated (2026-12-08, burn-down loop 4, rf1 coder)
- **What.** The four r1 verifier findings (`evidence/issues/287-wheel-under-pointer/r1-verifier/verdict.json`), and
  what fixing them showed. `Tab.wheel` reads the target's box after every step (`click_node`'s `moved`, through
  `_wheel_toward`): a step that left it where it was ends the burst, and the node under the pointer then goes in the
  act's `ate` set. `_wheel_point` never approves a point over a node in `ate`, and once `ate` holds one,
  `_wheel_toward` wheels only from a point that passes, else returns False: `off-screen` at once (V287-1: r1 wheeled
  the same wrong box again from a random point of it, twice main's scroll). This replaces r1's `away`, which avoided
  the rested-on node for one retry only. V287-2: `WHEEL_JS` gets the act's target (or the `<iframe>` in the page that
  holds it) and counts a focused element only when it does not hold the target (a focused `<main tabindex=-1>` no
  longer rules out every point). V287-3: after the target's column, four more points, 2-10 px inside the area's top
  and bottom edges in that column and its left and right edges on the middle row. V287-4: what takes the wheel unseen
  (a map that zooms) gets one step, not a burst.
- **Found while fixing: a wheel step goes to what is under the pointer when it fires.** With only the first step
  checked, map.html?tall zoomed 11 -> 3 or 4 and grid90.html's grid scrolled 401 and 412 though the click landed
  (`rf1-coder/superseded-first-step-probe/repro-fix-1200x800.txt`): the pointer moved above the map or the grid, and
  the page carried it under the pointer mid-burst. So each candidate is first judged with the points whose content
  the wheel will carry under it (half and all of the burst along its column, inside the area), then alone, so a page
  with only such points still scrolls (`test_the_wheel_does_not_start_above_a_map_...`); the per-step read catches
  what was below the viewport (`test_a_scroll_box_the_page_carries_under_the_pointer_mid_burst_ends_that_burst`).
- **Why the box, not the page's scroll offset.** Measured in headless Chrome 158: a far element's box moves 11-14 ms
  after one wheel step's `Input.dispatchMouseEvent` returns, and on a page whose `<body>` is the scroller
  `cssVisualViewport.pageY` stays 0 while the box moves (`rf1-coder/latency.txt`). The read waits up to 0.3 s (every
  40 ms), the settle `_wheel_toward` already gives a burst; when the box moved, it is one `DOM.getContentQuads`.
- **Decided without the user: "holds the target", not "only inputs" (V287-2 offered both).** Inputs only would stop
  counting the focused `Zoom in` button on map.html, so the pointer would stay over the map.
- **Decided without the user: the map's zoom moves one step at most, not none.** With the map under the first point
  tried (map.html?tall in any window, map.html in a 1200x800 or 1440x900 one) the zoom goes 11 -> 10; r1 and main
  went 11 -> 5 or 6. None would need the page's wheel listeners (`DOMDebugger.getEventListeners`, off the
  allowlist). The issue's Done-when says the zoom stays unchanged: that holds where the first point is off the map
  (t_abx check 202); check 205 asserts "one step at most". The orchestrator may amend the Done-when to match.
- **Decided without the user: no read on the covered-in-place wheel (#174's path).** It already ends at the next
  measure when the cover did not move (`cover == held`).
- **Found by the integration run: a hit shadow root.** Over a file input, `DOM.getNodeForLocation` returns its
  user-agent shadow root, and `SCROLLER_JS` with `own` passed that to `getComputedStyle`: the act failed with a
  TypeError instead of main's `not clickable (covered by #document-fragment)` (t_abx check 171 at 1f216743, whose
  path samples reach the covered point; r1 fails the same way in a headless 1200x800 window,
  `rf1-coder/upload-shadowroot.txt`). It now starts at the node only when that is an Element (4cc60df5).
- **Not fixed: a map drawn as tiles.** `ate` holds the node that took the step, so a map of many tile nodes (as
  Leaflet draws one) can take one step per tile it brings under the pointer (`rf1-coder/www-extra/maptiles.html`,
  `regression-main-vs-branch.txt`). Proposed as a follow-up issue.
- **Test lines.** Only added: five tests in `abx/tests/test_wheel_point.py` (red on r1 HEAD 8aca9a50,
  `rf1-coder/red.txt`; each part of the fix removed fails at least one, `rf1-coder/mutants.txt`) and t_abx.py checks
  203-206 on `skipmain.html`, `grid90.html` (both from `r1-verifier/www-extra`), `map.html?tall` (a new `?tall`
  switch; map.html's default is unchanged) and the new `gridfull.html`. No ruling is due.
- **Undo.** Revert the two fix-wave commits (1f216743, 4cc60df5); the five new unit tests fail again, and t_abx.py
  checks 203-206 where r1 failed them (`rf1-coder/regression-main-vs-branch.txt`).

## #287 review fix wave 1: a wheel step waits its gap before it goes out (2026-12-08, burn-down loop 4, rvf1 coder)
- **What.** Reviewer r1's R287-R1-1 (blocking, Severity d: a new automation tell;
  `evidence/issues/287-wheel-under-pointer/r1-review/busytell.txt`). `Tab.wheel` sent each step the moment the box
  read after the step before it answered. Chrome answers that read (`DOM.getContentQuads`) only between the page's
  tasks, so on a page busy 400 ms of every 450 the steps reached the page 0-8 ms after a long task ended, 15-19 of
  20-21 (main 3), and almost never during one. `Tab.wheel` now sleeps each step's 30-90 ms gap before the step instead
  of after it, so the gap follows the read. Same page after the fix: 0 just after a task, 18-22 of 20-22 inside one
  (main 3 and 11-15; `rvf1-coder/busytell-after.txt`).
- **Same fault, also fixed: the first step of each burst.** It went out the moment the hit tests and box read before
  the burst answered, on main too: main's 3 per far click are these (the new unit test fails on main with 4,
  `rvf1-coder/main-long-tasks.txt`). The gap before each step covers them, and the `scroll` command's and the sideways
  strip's steps as well: they stay 30-90 ms apart, the gap now leading each step instead of trailing it (each burst is
  followed by a 0.3 s settle either way).
- **Decided without the user: the gap before the step, not only after the read.** Sleeping after the read (step,
  read, gap) leaves the first step of each burst paced to the page: the new test fails on those 4
  (`rvf1-coder/mutant-gap-after-read.txt`).
- **Decided without the user: the box is re-read every 16 ms, not 40.** The read now comes right after the step, before
  Chrome has moved the box (11-14 ms later, `rf1-coder/latency.txt`), so it always waited one poll: with 40 ms the far
  click on far.html took 6.22-6.53 s against main's 5.31-5.66 s (`rvf1-coder/timing-poll40.jsonl`, n=3-4). The settle
  stays 0.32 s (20 reads). With 16 ms, far.html's far click takes a median 5.78 s against main's 5.57 s and r1 HEAD's
  5.54 s, n=8 interleaved, all landing (`rvf1-coder/timing.txt`).
- **Not changed: the per-step read's cost on a busy page** (r2's nit V287-R2-1): one step per long task, about 18-21 s
  against main's 15-17 s on busytell.html, every far click landing (`rvf1-coder/busytell-after.txt`).
- **Not changed: other input right after a read the page held.** A click's press goes out the moment the re-check
  read after the pointer's move answers, on main as here: on busypress.html every mousedown landed between long tasks,
  5 of 12 1 ms after one ended (`rvf1-coder/busypress.txt`). Pre-existing, outside the wheel; proposed as a follow-up
  issue.
- **Test lines.** Only added: `test_no_wheel_step_reaches_the_page_just_after_one_of_its_long_tasks_ends` and its
  `BusyPage` fake (red at a01bd311 with 14 steps, on main with 4: `rvf1-coder/red.txt`, `main-long-tasks.txt`). No
  ruling is due.
- **Undo.** Revert 9625e1e4; the new test fails again.

## #287 merged with open nits deferred to #323 and #324 (2026-12-08, burn-down loop 4, gatekeeper)
- **What.** PR #322 merges with five nits open. The tile-map gap (rf1) and review nits R287-R2-2 (the `click_node`
  docstring over-claims `ate` on the cover path) and R287-R2-3 (the `moved`/`ate` closure's reader load) are in #323.
  V287-RVF1-1 (input lands just after a long task ends, on main too) and R287-R2-1 (one wheel step per long task on a
  busy page; detectability unproven, recorded above as a cost) are in #324. R287-R2-4 (REPORT.md and the PR body
  predated the rvf1 verifier) is fixed by this step's REPORT.md and PR body.
- **Why.** The merge rule holds. The last verifier (rvf1, round 4) and last reviewer (r2) gates pass with no blocking
  finding and no failed check. The r2 reviewer read the final code (9625e1e4); only evidence and docs commits follow.
  Test lines were only added since the tests commit 92289a1d (114 added, 0 removed or changed, no merges), so nothing
  needs a ruling. `git merge origin/main` was already up to date at debea4a4, and the unit suite passes (749 passed).
  Nits do not need a fix wave, and the loop cap was not reached.
- **Evidence.** `evidence/issues/287-wheel-under-pointer/gates.txt`, `tests-untouched.txt`, `rebased-tests.txt`,
  `REPORT.md`, `rvf1-verifier/integration.txt`, `r2-review/verdict.json`.
- **Undo.** Reopen #287 and revert the squash commit, or work #323 and #324.

## #288: `scroll` wheels where `hover` left the pointer, else mid-page as before (2026-12-09, burn-down loop 4, r1 coder)
- **What.** `hover` saves the point it left the pointer at as agent state `"hovered"`. `scroll` wheels from that
  point, with no move, while the pointer still rests there (`"mouse"` equals it) on a document that has seen it there
  (not `new_doc`, #183). Otherwise it moves to a random point in the viewport's central half and wheels there, as on
  main. `hover <row>` then `scroll` now scrolls a list in its own pane. On panes.html, branch: list 1500 then 3000,
  rows 40 then 80, map 0 wheels; main: list 0, rows 20, map 15 then 31 wheels, 3 of 3 runs each
  (`evidence/issues/288-scroll-keep-pointer/r1-coder/repro-branch.txt`, `repro-main.txt`). No new CDP method, no new
  input event type.
- **Decided without the user: not the issue's proposed fix.** The issue proposed wheeling wherever the pointer rests,
  moving only with no saved point or one off the viewport. A prototype of that (`r1-coder/keep-pointer-prototype.diff`)
  did worse than main on #287's pages, 3 of 3 runs each (`r1-coder/after-act-keep-pointer.txt` against
  `after-act-main.txt`). After `click` on `Section 3` of sidenav.html's fixed scrolling sidebar, `scroll down 2000`
  scrolled the sidebar (nav=1687, page 201-281) where main scrolled the article (nav=0, page=1424). After `type 12`
  into longform.html's number field, `scroll down 600` stepped it to 5 or 6 and left the page at 0, with abx printing
  `ok`. Main kept 12 and scrolled 600. A click, `type` or `select` leaves the pointer on what it clicked, and a scroll
  there is rarely what the agent meant. A `hover` is how an agent points at a pane. With this rule the branch gives
  main's output on both pages (`r1-coder/after-act-branch.txt`).
- **Decided without the user: a page loaded since the hover counts as no hover.** What lies under the pointer on the
  new document was never pointed at, so scroll keeps main's mid-page point and main's move, which the new page sees
  before the wheel.
- **Decided without the user: no viewport check on the hovered point.** A hover always leaves the pointer inside the
  viewport. It falls outside only if the window shrinks between `hover` and `scroll`, which nothing here does.
- **Tests commit rewritten twice before any push.** The first tests commit, d530ed1f, encoded the issue's proposal:
  no move after `click 300,200`, and on a page loaded under the pointer an arrival there before the wheel. Once the
  prototype showed that proposal does worse than main, the tests were redone in test_move.py. Then the branch's
  integration run showed panes.html's 20 rows of 60 px fit in the integration window's 1419 px pane, so the list could
  not scroll at all: 15 wheels reached it, 0 scroll events (`r1-coder/integration-a7bebfb0-short-panes.txt`). Its rows
  are now 10vh, so the list overflows in any window. Both changes are in the tests commit on the branch, cd129630
  (`r1-coder/tests-rewrite.diff`: test_move.py and panes.html only; t_abx.py unchanged). The red runs are at cd129630
  (`r1-coder/red.txt`, `integration-red.txt`). The earlier runs are kept under their commit names. No test line or
  fixture changed after cd129630.
- **Undo.** Revert the fix commit. `test_scroll_after_hover_wheels_where_hover_left_the_pointer` and t_abx.py's
  panes.html check fail again.

## #288 rf1: `scroll` keeps the hovered point only over a pane clear of the focused element (2026-12-09, burn-down loop 4, fix wave after verify r1)
- **Why.** V288-1 (r1 verifier, blocking): after `type 12` into longform.html's number field and `hover` on it,
  `scroll down 600` wheeled over the focused field. Chrome stepped it to 5 or 6, the page stayed at 0 and abx printed
  `ok`; main kept 12 and scrolled 600 (`evidence/issues/288-scroll-keep-pointer/r1-verifier/vrepro-branch.txt`,
  `vrepro-main.txt`; again in `rf1-coder/repro-before.txt`).
- **First attempt, dropped on evidence.** Moving off only when the node hit at the hovered point is inside the
  focused element (#287's WHEEL_JS `focused`) fixed that case, not its pattern. After `hover` on the heading above the
  field, the page's scroll carried the field under the pointer and stepped it (case G: 12 to 5, page 100, 1 of 3
  runs). On panefield.html, a result above a focused number field in the same pane did the same (case P1: 12 to 7,
  the list stopped near 220, 2 of 3 runs). Whether it happens depends on where in the hovered box the pointer rests
  (`rf1-coder/repro-firstfix.txt`). Main kept 12 in every run (`rf1-coder/repro-main.txt`).
- **What.** `scroll` keeps the hovered point only when `OFF_PANE_JS` on the node hit there answers `''`: a wheel there
  scrolls a container of the page (`SCROLL_BOX_JS`, split out of `SCROLLER_JS` so both use one test) that does not
  hold the focused element below itself. On `'page'` or `'focused'`, or for a point in an iframe (`'frame'`, not judged,
  as #287's `_wheel_point`), it takes main's mid-page move. No new CDP method or input event type.
- **Decided without the user: a hover over the page's own content keeps nothing.** The feature is for panes. A wheel
  from the hovered point that scrolls the page carries all of it under that point, where main's central point would
  not pass, and scrolls nothing main's wheel does not.
- **Decided without the user: any focused element inside the pane counts, not only number fields.** A focused custom
  control may take the wheel too, and the cost is main's behaviour: after `type` into a filter box inside the results
  pane, hover then scroll wheels mid-page. A focused element that is the pane, or holds it (a focused wrapper), does
  not count. After `type` into a field outside the pane, hover then scroll still scrolls the pane (case P3).
- **Decided without the user: a hovered point in an iframe is not judged.** Mid-page, as on main, in a same-origin
  and a cross-site frame (`rf1-coder/repro-after.txt` cases H and X).
- **Residual, unmeasured.** A pane at its end chains the wheel to the page, which can carry page content, such as a
  focused field outside the pane, under the pointer.
- **Tests.** Additions only, in 0159e996: a test_move.py case for `page`, `focused` and `frame`, t_abx.py checks
  `ALL_CHECKS[208]` and `[209]`, and the page `stealth-check/www/panefield.html`. A first rf1 tests commit, f8deebeb,
  never pushed, covered only the hovered field and was redone once the first attempt failed cases G and P1. The r1
  tests are unchanged: `test_scroll_after_hover_wheels_where_hover_left_the_pointer` still passes, its fake page
  answering no reason (a pane, nothing focused).
- **Evidence.** `rf1-coder/red-unit.txt`, `repro-before.txt`, `repro-firstfix.txt`, `repro-after.txt`,
  `repro-main.txt`, `unit.txt`, `integration.txt`.
- **Undo.** Revert eb635041. Then the tests in 0159e996 fail again.

## #288 rf2: only a focused number field in the pane stops hover-then-scroll (2026-12-09, burn-down loop 4, fix wave after verify r2)
- **Why.** V288-2 (r2 verifier, should-fix): Chrome focuses a button it clicks, and rf1's `OFF_PANE_JS` counted any
  focused element inside the hovered pane. On panes.html, `click <Result 5>`, `hover <Result 3>`, `scroll down 1500`
  wheeled mid-page: list 0, rows 20, the map zoomed to -5 or -6 by 15-16 wheels, every exit 0, 3 of 3 runs, as on main
  (`evidence/issues/288-scroll-keep-pointer/r2-verifier/vrepro-branch.txt` case K; again in
  `rf2-coder/repro-before.txt`, and in the integration Chrome in `rf2-coder/red-it-subset.txt`). Clicking a result and
  then scrolling the list for more is the common flow on such a page.
- **What.** `OFF_PANE_JS` answers `'focused'` only when the focused element (open shadow roots crossed) is an
  `input[type=number]` inside the pane. Measured in headless Chrome 158, one wheel over each focused kind: a number
  field steps (12 to 11) and the pane does not scroll. A date, time, datetime-local, month, week, range, select,
  button, link, text input, textarea or `div[tabindex]` does not change, and the pane scrolls 100 px, the same as when
  it is not focused (`rf2-coder/wheel-kinds.txt`). The rf1 sentence "a focused element that is the container, or
  holds it, does not count" goes too, since a number field holds nothing. No new CDP method or input event type.
- **Decided without the user: this replaces rf1's "any focused element inside the pane counts".** rf1 kept the broad
  rule in case a focused custom control takes the wheel. Nothing measured does. The broad rule's cost was observed:
  after a click in the pane, the feature was off and the map was zoomed. Residual, unmeasured: a page script that
  handles the wheel only while its own control has focus now gets the wheel when that control passes under the
  pointer.
- **Decided without the user: #287's `WHEEL_JS` keeps its any-focused rule.** It has the same broad test, but there it
  only makes a far act pick another wheel point, which costs one pointer move, not the act. The click path is merged
  and outside #288.
- **Tests.** Additions only, in cb350365: t_abx.py `check_scroll_after_click` (`ALL_CHECKS[210]`), which runs click,
  hover, scroll on panes.html 3 times and asserts that the snapshot shows Result 5 `(focused)`, so the check cannot
  pass if Chrome stops focusing the clicked button. It fails at cb350365 (`rf2-coder/red-it-subset.txt`) and passes with
  the fix (`green-it-subset.txt`, `integration.txt`). `rf2-coder/it_subset.py` runs named t_abx checks after the full
  run's first `open`.
- **Evidence.** `rf2-coder/wheel-kinds.txt`, `repro-before.txt`, `repro-after.txt`, `repro-main.txt`,
  `red-it-subset.txt`, `green-it-subset.txt`, `unit.txt`, `integration.txt`.
- **Undo.** Revert 860ad92a. Then `ALL_CHECKS[210]` fails again.

## #288 merged with open nits deferred to #326; the plain-scroll proposals filed as one issue, #327 (2026-12-09, burn-down loop 4, gatekeeper)
- **What.** PR #325 merges with three nits open, all in #326: R288-2 (the `Hoverable` fake answers OFF_PANE_JS with
  `None`, so the happy-path unit test rests on a falsy coincidence), R2-288-2 (CONTRACT.md:10 describes
  `initial_pointer` too narrowly, main too) and RVF288-1 (a cross-site iframe inside a main-frame scrolling pane keeps
  the hovered point; read from code, harmless direction). R2-288-1 (the PR body linked REPORT.md at d60740b6) is fixed
  by this step's PR body. The coder, reviewer and verifier proposed three issues about a plain `scroll`'s mid-page
  wheel point: two duplicates on the issue's "Inner panel" symptom and one on a focused number field mid-page. They
  share one cause (`cmd_scroll` never checks what is under `human.initial_pointer`) and one fix (#287's `_wheel_point`
  test), so they are filed as one issue, #327, to keep one PR on that code.
- **Why.** The merge rule holds. The last verifier (rvf1) and last reviewer (r2) gates pass with no blocking finding
  and no failed check. The r2 reviewer read the final code (8e682fe8); only evidence follows it. Test lines were only
  added since the tests commit cd129630 (0 removed or changed, no merges), so nothing needs a ruling. `git merge
  origin/main` was already up to date at 9ca14741, and the unit suite passes (756 passed). Nits do not need a fix wave,
  and the loop cap was not reached.
- **Evidence.** `evidence/issues/288-scroll-keep-pointer/r1-gatekeeper/gates.txt`, `tests-untouched.txt`,
  `rebased-tests.txt`, `spot-check.txt`; `r3-verifier/integration.txt`, `r2-review/verdict.json`.
- **Undo.** Reopen #288 and revert the squash commit, or work #326. Close #327 if the mid-page wheel point should stay
  as it is.

## A crashed tab: `open` loads the URL there, and other commands say the tab crashed (2026-12-09, #289, burn-down loop 4, r1 coder)
- **What.** When the agent tab's renderer has died ("Aw, Snap!"), `abx open <url>` loads the URL in that tab and
  prints `ok` and `url=`. Every other command there exits 1 with `error: the tab crashed ("Aw, Snap!") — run abx open
  <url> to load the page again`. A page that a JS dialog or a busy script holds keeps the exit-3 `page not responding`
  hand-off, `open` included. `Run.act` reads the old page and readies the tab in one `try`. On a `TimeoutError`, an
  `open` goes on only if `Tab.crashed()` says the renderer is gone, and `cmd_open` readies the tab right after its
  `Page.navigate`. `Run.main` asks `Tab.crashed()` too before it picks between the two errors.
- **Why.** On main every command in a crashed tab waited 15 s and exited 3, blaming a JS dialog, because `act` reads
  the old page (`doc_of`) and runs `ready_tab` before `open` sends `Page.navigate`, and all of these need the renderer.
  `Page.navigate` is answered by the browser and reloads the tab
  (`evidence/issues/289-crashed-tab-open/r1-coder/repro/spike_methods.txt`).
- **Decided without the user: tell a crash from a dialog before navigating.** The issue proposed treating any timeout
  on `open` as "old page unreadable". A tab that a JS alert holds answers `Page.navigate` and
  `Page.getNavigationHistory` the same way, and Chrome closes the alert for the navigation (`Page.javascriptDialogClosed`,
  `spike_methods.txt`, headed and headless). The proposal would have dismissed an alert the user never saw, against the
  issue's own "a real JS dialog still gives the exit-3 hand-off". `Tab.crashed()` sends `Page.captureScreenshot`
  (1 s timeout). Chrome 158 refuses it in about 15 ms with "Internal error" only for a dead renderer. It times out for a
  dialog-held or busy-looping page, in a normal or a minimized window, and a live page answers with a PNG
  (`repro/spike_shot.txt`).
- **Not a tell.** No new CDP method. `Page.captureScreenshot` is on the allowlist, browser-side and not visible to the
  page. It is sent only after the page has failed to answer for 15 s.
- **Decided without the user: the unit fake refuses the screenshot too.** The issue's fake answers only `Page.navigate`
  and `Page.getNavigationHistory`. Chrome answers a dialog-held tab the same way, so with that fake Done-when 1 (open
  recovers) and 3 (a dialog still hands off) cannot both hold. `test_hung_page.PageSession` also refuses
  `Page.captureScreenshot` on the crashed tab, as Chrome does.
- **Decided without the user: a crash gets its own error, exit 1.** The issue proposed adding "or tab crashed" to the
  exit-3 text. With the crash told apart, the agent can recover alone with `abx open`, which is what a person does, so
  the user is not asked. The exit-3 text stays as it is, and so does `test_hung_page_hands_off_with_exit_3`, for a dialog
  or a hung page.
- **Ready the tab right after the navigation on the crash path, as the issue proposed.** r1 first left it out, on
  `repro/spike_ready.txt` (the new page read `document.hasFocus()` true without it). The integration run's probe then
  read `outerWidth`/`outerHeight` 0x0 on that page, a headless trait (TELLS A12): `r1-coder/integration-1.txt` (A4 FAIL
  on `/index.html?tag=crashopen`), `crashopen-probe.txt`. `repro/spike_outer.txt` shows why: without focus emulation the
  new document starts hidden and reads 0x0. With `ready_tab` right after `Page.navigate` it reads 1200x1546 and
  `visible` at 0.3 s, as a normal load does. Readied 1.8 s later, it read 0x0 until then.
- **Costs.** `open` in a crashed tab takes about 15 s more than a normal one, because the old page's read times out
  first. The dialog hand-off of `open` takes about 2 s longer (two 1-s screenshot probes). Other commands' hand-off
  takes 1 s longer.
- **Out of scope.** `back` in a crashed tab could also go on (`Page.navigateToHistoryEntry` is the browser's). It now
  says the tab crashed and points at `open`.
- **Tests.** In aa39b890, additions only: `test_hung_page.py` (crashed tab: `open` ok, `snapshot` says it crashed;
  dialog-held tab: `open` exits 3 and never sends `Page.navigate`) and t_abx.py `ALL_CHECKS[211..213]` (the harness
  crashes the agent tab with `Page.crash`; `latealert.html` shows an alert 4 s after loading). After it,
  `test_hung_page.py` gained one test (added lines only: focus emulation right after `Page.navigate` in a crashed tab),
  and check 213 changed, which awaits the r1 verifier's ruling. Its first form waited 5.5 s and then ran `open`, but with
  no DevTools session on the tab Chrome 158 answers a background window's alert at once (`repro/spike_late.txt`), so the
  page answered and `open` rightly loaded (`integration-1.txt`). The check now raises the alert during `abx wait`, which
  leaves it up and exits 3 (`repro/spike_late_wait.txt`); every earlier condition stays and `w.code == 3` is added.
- **Undo.** Revert the #289 squash commit.

## Ruling: #289 test lines changed after the tests commit (2026-12-09, burn-down loop 4, r1 verifier)
- **Lines.** `stealth-check/t_abx.py` in `d0450977`, after the tests commit `aa39b890`: check 213 (`ALL_CHECKS[213]`
  and `check_alert_blocks_open`), 8 lines removed or changed, 12 added. `time.sleep(5.5)` between the two commands
  becomes `abx wait --text "never on this page" --timeout 8`, the check gains `w.code == 3`, and the label, docstring and
  detail text say so. `abx/tests` gained one test, added lines only. No merge commits
  (`evidence/issues/289-crashed-tab-open/r1-verifier/tests-untouched.txt`).
- **Ruling.** Accepted. The first form asked for a state Chrome 158 did not produce. With no DevTools session on the
  tab, the alert was answered at once (`r1-coder/repro/spike_late.txt`: the title turns 'Alert answered' 4 s after the
  open), so the page was live and `open` was right to load it (`r1-coder/integration-1.txt`, check 213: exit 0 in
  1.2 s). Passing that form would have needed abx to refuse an `open` on a live page. The new form raises the alert
  while `wait` holds a session, so the alert stays up and the tab is truly dialog-held. Every earlier condition stays:
  the first open is ok with no `dialog:` line, `open` exits 3 with the hand-off text, the tab keeps the 'Late alert'
  title and URL, and the server never gets the request. The behaviour under test is unchanged and nothing was dropped.
  It passes at 29549565 (`r1-verifier/integration.txt` line 180). Main's code gives the same hand-off on that sequence,
  and so does the branch with the agent tab in the background of its window (`r1-verifier/main-vs-branch.txt`, P3).
- **Undo.** None needed; reverting the #289 squash commit removes both versions.

## #290: an act that downloads a file says so (2026-12-09, burn-down loop 4, r1 coder)
- **What.** An act whose navigation becomes a download prints `download: <suggested name> (<state>)` before the url
  line, and `open` of a URL Chrome saves as a file exits 0 with that line instead of `error: navigation failed:
  net::ERR_ABORTED`. The tab keeps its page. Chrome 158 sends a Page-enabled session `Page.downloadWillBegin` (guid,
  suggested name) before the call's answer, then `Page.downloadProgress` until `completed`, and answers
  `Page.navigate` with `errorText: net::ERR_ABORTED, isDownload: true`; an HTTP 204 gets the same `errorText` with
  `isDownload: false` (`evidence/issues/290-download-report/r1-coder/repro/spike_download.txt`).
- **`open` reads `isDownload`, not "ERR_ABORTED plus any download event"** (the issue's proposal). The flag is
  Chrome's answer for this navigation, in the same reply, so nothing waits and no unrelated download can turn a
  failed `open` into `ok`. It is marked experimental in Chrome 158's protocol; if Chrome drops it, `open` fails as on
  main (no worse).
- **The events read are the Page ones, which Chrome 158 marks deprecated** ("Deprecated. Use
  Browser.downloadWillBegin instead", the same for `downloadProgress`:
  `evidence/issues/290-download-report/rvf1-coder/repro/protocol_download.txt`). Chrome sends the Browser events only
  after `Browser.setDownloadBehavior` with `eventsEnabled` ("Whether to emit download events (defaults to false)"). That
  command requires a `behavior` and sets it for a whole browser context, so for the user's own tabs in the agent Chrome
  too. B15 keeps it off the allowlist. Without it the spike's browser-level connection got no Browser download event
  while Chrome saved the file (`r1-coder/repro/spike_download.txt` line 92). If Chrome stops sending the Page events,
  a click that downloads prints a plain `ok` as on main. `open` of an attachment exits 0 with a plain `ok` and no
  `download:` line, though SKILL.md promises one. If only `downloadProgress` stops, each download waits 15 s and
  prints `(inProgress)`. `t_abx.py` checks 214/215 fail on such a Chrome because they need the line. The unit tests
  replay recorded messages and would not.
- **The begun downloads are recorded by a `Page.downloadWillBegin` handler set in `Run.main`, next to the dialog
  handler,** not by scanning `CDP.events` in `act`. The scan was the first version: 33 existing unit tests drive `act`
  through fake CDP objects with no `events` list and failed with AttributeError, and the coder may not edit tests.
  Progress stays in `CDP.events`; `CDP.event` gained a `where` filter on params so `act` waits for that guid's end.
- **Wait for the end up to the CDP timeout (15 s).** A file not finished by then prints `(inProgress)`; SKILL.md
  says to tell the user. Without the wait a file still arriving when the act ends read `inProgress`
  (`r1-coder/mutation-wait.txt`: the unit test fails if the wait is cut to 0.01 s). Not measured: what Chrome sends
  for a download it holds for the user to keep (a file Safe Browsing flags).
- **Allowlist.** The two events join `test_allowlist.py` (added lines). No command joins: abx never sets a download
  behaviour or path, so Chrome saves where and how it does for a person (TELLS B15).
- **Harness.** `t_abx.py` writes the throwaway profile's `Default/Preferences` with `download.default_directory` in the
  run dir before Chrome launches, so no run saves into the real ~/Downloads (the issue's scanner saved three files
  there). `server.py` sends any `.csv` with `Content-Disposition: attachment`; `www/dl.html` links to `statement.csv`.
  After the tests commit `server.py` also sends `Cache-Control: no-store` with it. Integration run 1 failed check 215
  on its "one GET" condition only: `SimpleHTTPRequestHandler` sends `Last-Modified` and no `Cache-Control`, so Chrome
  served the `open` from its cache, saved the file and sent nothing (`r1-coder/integration-1.txt`, one GET in
  `it-1/headers.jsonl`; `repro/spike_cache.txt`: 1 then 0 GETs, with `no-store` 1 then 1). A statement is sent
  `no-store` in life, and the check lines stay as committed: each command must now reach the server exactly once.
- **Out of scope.** A download a page starts in a new tab (`target=_blank`): the new tab's session is not the agent's,
  so no event reaches abx; the file is saved and the act prints a plain `ok`, as on main (`r1-coder/main-vs-branch.txt`
  S3). SKILL.md tells the agent not to click again. The final on-disk name when Chrome adds ` (1)`: the events carry
  only the suggested name.
- **Tests.** In 54030360, added lines only: `abx/tests/test_download.py` (cli.main over abx's CDP class and a fake
  websocket replaying the spike's messages), `test_allowlist.py` (two events), `t_abx.py` `ALL_CHECKS[214..215]` and
  the Preferences lines.
- **Undo.** Revert the #290 squash commit.

## #290 r1 verifier: test-change ruling (2026-12-09, burn-down loop 4)
- **What changed after the tests commit 54030360.** No line in `abx/tests` or `stealth-check/t_abx.py`: the
  first-parent diff to HEAD is empty, the branch has no merge commits, and the tests commit removes 0 lines
  (`evidence/issues/290-download-report/r1-verifier/tests-untouched.txt`). One fixture line outside those paths
  changed in 29e81b30: `stealth-check/server.py` now sends `Cache-Control: no-store` with each `.csv`, next to the
  `Content-Disposition: attachment` the tests commit added.
- **Ruling.** Accepted. It does not loosen checks 214/215: they still need one GET and one new 26-byte file per
  command. Without `no-store`, Chrome served the second fetch from its HTTP cache with 0 GETs
  (`r1-coder/repro/spike_cache.txt`), so a duplicate request could hide behind the cache. With it, every fetch reaches
  the server. The verifier's run at 1e40293a logs exactly two `/statement.csv` GETs, one per command
  (`r1-verifier/it/headers.jsonl`), and checks 214/215 pass (`r1-verifier/integration.txt` lines 181-182).
- **Undo.** Revert the server.py hunk of 29e81b30. Check 215's "one GET" condition then fails again on Chrome's cache.

## #290 gatekeeper: merged with nits deferred (2026-12-09, burn-down loop 4)
- **What.** PR #329 merges with no blocking or should-fix finding open and the loop cap not reached. The open nits
  are filed as #332 (R2-290-1, R290-2, V290-2, RVF1-V1); the two out-of-scope problems the rounds found, both also on
  main, are #330 (download through a new tab) and #331 (attachment answered after more than 15 s).
- **Why.** Nits do not block under the merge rule, and another fix wave for them would cost more than it catches.
  Evidence: `evidence/issues/290-download-report/gates.txt`, `REPORT.md` ("Deferred").
- **Undo.** Work #332; nothing to revert.

## #233: abx uses the main frame id Chrome reports after it shows a prerendered page (2026-12-09, burn-down loop 4, r1 coder)
- **What.** `Tab.frame_id` holds the id Chrome gives a Tab's frame. For the page it starts as the target id. When
  Chrome answers `Page.createIsolatedWorld` for the page with `No frame for given id found`, `Tab._world` reads the
  main frame's id with `Page.getFrameTree`, keeps it in `frame_id` and asks for the world again. `hit_at`, `off_pane`,
  `hit_cover` and `_wheel_point` compare a hit test's frame id with `frame_id`, no longer with the target id.
- **Why.** A page can prerender its next page with `<script type="speculationrules">`. When a click shows that page,
  Chrome keeps the tab's target id, and its main frame keeps the prerendered page's id. It keeps that id across later
  `open`s. abx assumed the main frame's id is the target id (DESIGN-abx.md, now corrected), so every isolated-world
  call failed. On main, the click printed `settle: timeout` and `url=?` after 26 s. Every later command read an empty
  url, title and text, a click on a fresh ref said `stale ref`, and the action log rows carried url ''
  (`evidence/issues/233-prerender-frame-id/r1-coder/repro/e2e-main.txt`, `main-vs-branch.txt`). Inferred from the code, not run: an act there paces on
  domain '', and a captcha on such a page is not handed off. The issue's hypothesis (a target swap read
  as a closed tab, #146) does not hold: the target id stays the same.
- **New CDP method: `Page.getFrameTree`** (allowlisted, TELLS B16). It is read-only: Chrome answers it from its own
  frame data, runs no page script and enables no domain. abx sends it only on the page, only after Chrome refused the
  main frame's id, at most once per refusal. The issue's other candidate, the root node of `Accessibility.getFullAXTree`
  (already allowlisted), was rejected: an AX read stalls a big page's main thread (TELLS B14).
- **Decided without the user: read the id again on Chrome's refusal, not once per command.** The issue proposed reading
  the main frame id once per command. But the click that shows the prerendered page changes the id during that
  command, so a once-per-command read would leave that click with `settle: timeout` and `url=?`
  (`test_prerender.py::test_the_click_that_shows_a_prerendered_page_reports_that_page`). A `back` to a page loaded in
  the tab brings the target id back, and the re-read handles that too (`repro/e2e-branch.txt`, rows 10-11 of
  `main-vs-branch.txt`). Reading the id before every world call was also rejected: it adds a round trip to every call,
  and a page that was never prerendered gains nothing from it.
- **Decided without the user: match Chrome's error text.** Only `No frame for given id found` leads to the re-read.
  Any other error, a closed session for example, reaches the caller unchanged, as on main, so `stale ref` and
  `page not responding` keep their meaning. An iframe's refusal is never re-read: there it means the frame is gone
  (`test_frames.py::test_ref_into_missing_frame_is_stale`; mutation M3 in `r1-coder/mutation.txt`).
- **Decided without the user: tier high, no separate design-review agent.** A new CDP method makes this tier high,
  which calls for a reviewed design note before code. The note is in `INTENT.md`, and the r1 reviewer reviews it with
  the diff. The coder session had no subagent tool to start a separate reviewer.
- **Out of scope.** Chrome does not prerender for a tab with a DevTools session (`PrerenderingDisabledByDevTools`), so
  a page that loads during an abx command is never prerendered, while a person's Chrome would prerender it. This may be
  a tell (TELLS B16 residual), proposed as its own issue.
- **Check 216 changed after the tests commit; the r1 verifier rules on it.** Integration run 1 ran with the screen
  locked (`r1-coder/integration-1.txt`) and failed 216. The headful window was hidden, Chrome started no prerender (no
  prerender target, no GET of the detail page), and the click on that link did not navigate. main's code does the same
  there (`r1-coder/repro/spike_headful_main_first.txt`). A plain link click in that window navigates
  (`spike_headful_branch_second.txt`). Check 216 now passes `locked_out` when the detail page's GET carried no
  `Sec-Purpose: prefetch;prerender`. `t_abx.check()` then reports it NOT-EXERCISED, but only with the screen locked, as
  it already does for focus checks (`repro/check_locked_out.txt`). Every pass condition stays. With the screen unlocked,
  a missing prerender still fails the check. The real-Chrome proof with the screen locked is the headless run in
  `main-vs-branch.txt`.
- **Out of scope (proposed issue): a click in a hidden window on a link that a speculation rule names does not
  navigate.** abx prints `ok` and the old url, on main's code and on this branch (`spike_headful_main_first.txt`,
  `spike_headful_branch_first.txt`). A person's window is visible when they click, but an agent's window can be
  hidden (screen locked, or covered, TELLS A10).
- **Tests.** In b87c3c7d, added lines only: `abx/tests/test_prerender.py` (a fake Chrome whose main frame id is not
  the target id: `text`, `snapshot`, a `click` on a ref, and the click that shows the page; a control for a page never
  prerendered), `test_allowlist.py` (`Page.getFrameTree`), t_abx.py `ALL_CHECKS[216]` and `check_prerender`, and the
  pages `stealth-check/www/prerender.html`, `prerender-list.html`, `prerender-detail.html` (they do not load the
  probe).
- **Undo.** Revert the #233 squash commit.

## Ruling: #233 test lines changed after the tests commit (2026-12-09, burn-down loop 4, r1 verifier)
- **Lines.** `stealth-check/t_abx.py` in `c77505d6`, after the tests commit `b87c3c7d`: 5 lines removed or changed, 9
  added. `check()` gains `locked_out=False`, and its lock condition becomes `locked_out or name.startswith("focus:") or
  "frontmost" in name` (2 lines that predate #233). `check_prerender` reads the detail page's first GET's
  `Sec-Purpose` once, puts it in the detail text as before, and passes `locked_out="prerender" not in purpose`; its
  docstring says why. `abx/tests` is unchanged since the tests commit (it added lines only), and there are no merge
  commits (`evidence/issues/233-prerender-frame-id/r1-verifier/tests-untouched.txt`).
- **Ruling.** Accepted. Every pass condition of check 216 is unchanged, and no other check's call changed. The new
  path turns a check into NOT-EXERCISED only when two things hold: the screen was locked at run start
  (`PRE_FRONT` is loginwindow), and the detail page's first GET was not a prerender. With the screen unlocked, a
  missing prerender still fails 216. With it locked and a prerender made, 216 is still judged. NOT-EXERCISED counts as
  not passed under the workflow's lock rule, so this can only hide a failure on a locked run, as for focus checks.
  It is needed because a hidden window starts no prerender, on main's code too
  (`r1-coder/repro/spike_headful_main_first.txt`, `r1-coder/integration-1.txt`), so the old form failed every locked
  run for a reason that is not abx's. The real-Chrome proof on a locked screen is the headless main-vs-branch run
  (`r1-verifier/main-vs-branch.txt`); one unlocked t_abx.py run is still owed for 216. The verifier's locked run at
  253159b0 shows the same: no prerender GET (`Sec-Purpose=''`), the link click stayed on the list page, and 216 reads
  NOT-EXERCISED (`r1-verifier/integration.txt` line 183).
- **Residual (nit).** t_abx.py's header still says NOT-EXERCISED covers focus/front-app checks only.
- **Undo.** Revert the t_abx.py hunk of c77505d6. Check 216 then fails on every locked run.

## #233 gatekeeper: merged with two nits deferred (2026-12-09, burn-down loop 4)
- **What.** PR #337 squash-merged under the merge rule with nits V233-1 (t_abx.py header omits `locked_out`) and
  R233-1 (control test does not pin "no `Page.getFrameTree`") open, before any loop cap. Both are in follow-up #341.
  Check 216 and the focus checks were not exercised (screen locked); one unlocked t_abx.py run is owed.
- **Why.** No blocking finding and no failed check in the last verifier and reviewer verdicts; nits do not take a fix
  wave. Evidence: `evidence/issues/233-prerender-frame-id/REPORT.md`, `gates.txt`, `rebased-tests.txt`.
- **Undo.** Fix the nits under #341, or revert the #233 squash commit.

## #313: the covered-date recipe names only routes #283 ran in a browser (2026-12-18, burn-down loop 5, lane B, r1, rf1, rvf1)
- **What.** SKILL.md "Date fields" says how to reach the parts of a date field under its own stretched calendar
  button: click the nearest text field (a `textbox` line) before it and press `Tab` until `snapshot --all` shows one
  of the date's parts `(focused)`. With no text field before it, press `Tab` the same way before any click on the
  page; the text says this route was tested only on a page just opened. The sentence on typing every part now ends
  "then check the value with `snapshot --all`"; #311 owns month and datetime-local. The r1 coder's text said "the
  nearest field before it that `click` does not refuse" and, with none, `Shift+Tab` from the field after it; the rf1
  fix wave dropped both (r1 verifier findings V1, V2). The rf1 text said to press `Tab` "right after `abx open`",
  which the loop's rule 1 allows only for the start URL. The rvf1 fix wave states only the condition (no click on
  the page yet), so the text no longer tells an agent to open the page again (r1 review finding R1).
- **Why.** The issue asks for a run on `edge.html` (date first on the page) and `trip.html` (date right after another
  date). Lane B starts no Chrome, so no new run happened here. Each route the text names ran in #283, under
  `evidence/issues/283-date-field-type/`: a text field before the date, then `Tab`, lands in Month and `Tab` walks
  Month, Day, Year (`rvf1-verifier/recheck.txt` 6 of 6, `rvf1-coder/recipe.txt` 3 of 3); on `edge.html`, whose first
  field is the covered date and which has no text field at all, a bare `Tab` right after `abx open` lands in Month
  (`rvf1-coder/picker2.txt` lines 177-215). `Shift+Tab` from the text field after the date did run, and failed: its
  first press reached no part, so a 02/16/2029 recipe set 2041-01-03, 3 of 3 (`rvf1-coder/recipe.txt` line 830).
  Each measured run that started from a field started from a text field. A click toggles a checkbox or radio, may
  submit from a button, and on a select opens a native menu on macOS that CDP keys cannot drive (`cmd_select`, V2).
  Not run, inferred: from the text field before `trip.html`'s Depart, `Tab` reaches Return after Depart's parts, and
  the `(focused)` check shows any stop on no part along the way. Not run: a bare `Tab` on a page reached by a link
  instead of `abx open`. Evidence: `evidence/issues/313-date-recipe-nits/rf1-coder/repro.txt`,
  `evidence/issues/313-date-recipe-nits/rvf1-coder/skill-diff.txt`.
- **Undo.** Revert the SKILL.md hunk of the #313 squash commit, or widen the recipe once a lane A or A2 run measures
  the `trip.html` Return route and a bare `Tab` on a page reached by a link.

## #313: r1 verifier rules the tests commit's three changed test lines (2026-12-18, burn-down loop 5, lane B)
- **What.** Tests commit `8f8d785d` changes three lines that were on main, all comments: the `DOM.describeNode`
  allowlist comment in `abx/tests/test_allowlist.py` moves above its line and names #283's use next to #9's (#283
  R2/V2), and two lines of the #283 block comment in `abx/tests/test_type.py` state the contract instead of what main
  did (#283 R4). Accepted.
- **Why.** With comments stripped, every top-level node of both files on main is unchanged on the branch; the branch
  only adds `RebuiltPartsCDP` and one test. No assertion, fixture or allowlist entry changed. Nothing in `abx/tests` or
  `stealth-check/t_abx.py` changed after the tests commit. Evidence:
  `evidence/issues/313-date-recipe-nits/r1-verifier/tests-untouched.txt` (script `test-lines.py` beside it).
- **Undo.** Revert the comment hunks of `8f8d785d`.

## #313: gatekeeper merges with three nits and the browser proof deferred to #370 and #371 (2026-12-18, burn-down loop 5, lane B)
- **What.** PR #368 merges with no blocking or should-fix finding open. Open items move to two follow-ups: #370, the
  browser run of the covered-date recipe (`trip.html` Return, after a refused `type`, after a click or a link; verifier
  nit N1 and the not-exercised RV1 proof), and #371, test-comment nit RR1 and test-setup nit RR2. Proposed follow-ups
  that named the `Shift+Tab` route or "any field `click` does not refuse" were not filed: rf1 removed both from the text.
- **Why.** The merge rule holds: the last verifier (`rvf1-verifier`) and reviewer (`r2-review`) gates pass with no
  failed check, the r2 reviewer read the final non-evidence diff, and the unit suite passes after `git merge
  origin/main` (`evidence/issues/313-date-recipe-nits/rebased-tests.txt`, 771 passed). Lane B cannot run Chrome, so
  the RV1 browser proof cannot be produced here; INTENT.md's Done-when names it not-exercised. Evidence:
  `evidence/issues/313-date-recipe-nits/gates.txt`.
- **Undo.** Revert the #313 squash commit; #370 and #371 stay valid either way.

## #345: `type --settle` waits for the page after the last key; plain `type` stays as on main (2026-12-18, burn-down loop 5, r1 coder)
- **What.** `abx type <ref> "<text>" --settle` settles after the last key as `press` does (`settle(nav_s=1.5)`), so a
  snapshot taken at once lists what the page shows after a debounce and a fetch. Plain `type` returns at its last
  key, as on main.
- **Why a flag.** The issue's rule: the settle is the default unless its median added time per `type` on the fixture
  is over 1 s, and over 1 s it goes behind a flag. The fixture is `stealth-check/www/typesettle.html`: a combobox that
  lists three suggestions 900 ms after the last key, and a plain field with no listener. Each run below is 10 `type`s
  per field with main's abx and 10 with the branch's, on one throwaway Chrome
  (`evidence/issues/345-type-settle/r1-coder/measure/measure.py`).
  - A prototype that always settled (`r1-coder/measure/prototype-default.diff`) added +1.72 s to the median `type` on
    the combobox and +1.65 s on the plain field (`r1-coder/measure/prototype-default.txt`).
  - The shipped `type --settle` added +1.31 s and +1.32 s (`r1-coder/measure/settle-flag.txt`).
  - A whole `type` also holds the pointer's path and the human key timing, both random, so main's median `type` moved
    from 2.09 s to 2.43 s on the combobox between the two runs. The time from the last key the page logged to the end
    of the command leaves both out. The settle added +1.57 s and +1.55 s to it in the prototype run, +1.52 s and
    +1.52 s in the shipped run (`tails.txt` in each run folder, from `r1-coder/measure/tails.py`).
  Every figure is over 1 s, so the flag form ships. The floor is in settle itself: with `nav_s=1.5` it returns no
  sooner than 1.5 s while the URL stays the same, and typing does not change the URL.
- **Main for comparison.** In both runs main's `snapshot` right after `type` listed none of the three suggestions
  (0 of 10). The branch's listed all three after the prototype's `type` and after `type --settle` (10 of 10). Every
  run on both sides logged the keydowns of `San F` and one mousedown: the settle sends no input.
- **Stealth.** No new CDP method. Settle reads the page in abx's isolated world (`SETTLE_JS`), as after `press`.
- **Tests.** In 39bb134d, added lines only: two tests in `abx/tests/test_type.py` (a fake Chrome on a fake clock),
  `stealth-check/t_abx.py` `ALL_CHECKS[217..218]` with `check_type_settle`, and the page
  `stealth-check/www/typesettle.html` (it loads the probe).
- **Undo.** Revert the #345 squash commit. To make the settle the default instead, drop the flag; the older
  `test_type.py` tests then need a settle stub, since their fake Chrome does not answer the settle poll (17 fail,
  `r1-coder/mutation.txt` mutation 3).

## #345: gatekeeper merges with two verifier nits deferred to #372 (2026-12-18, burn-down loop 5, lane A)
- **What.** PR #369 merges with no blocking finding and no failed check open. The r2 review's one should-fix
  (R2-345-1: REPORT.md and the PR body described round 1 only) is closed by the gatekeeper's REPORT.md and PR body.
  Review nit R345-2 (REPORT.md wording) is closed by the same rewrite, and R345-3 by pointing INTENT.md at
  `r1-coder/measure/prototype-default.txt`. Verifier nits V345-1 (settle cannot see a list in an iframe or shadow
  root) and V345-2 (check 218 counts only keys and clicks) move to #372. Coder nits C345-1 (tracked flakes, #209 and
  #149) and C345-3 (a list later than 1.5 s is missed; SKILL.md says to snapshot again) need no issue.
- **Why.** The merge rule holds: the last verifier (`rvf1-verifier`) passes, the last reviewer (`r2-review`) passes
  with fixes and its only should-fix was evidence prose, the r2 reviewer read the final code diff, no test line was
  removed or changed (`tests-untouched.txt`, including the merge's `--remerge-diff`), and the unit suite passes after
  `git merge origin/main` (`rebased-tests.txt`, 775 passed). The DECISIONS.md conflict was two appends; both kept.
  Evidence: `evidence/issues/345-type-settle/gates.txt`, `REPORT.md`.
- **Undo.** Revert the #345 squash commit; #372 stays valid either way.

## #346: `click` on a native range input presses its thumb; every guard still judges the input (2026-12-18, burn-down loop 5, r1 coder)
- **What.** `click_node` takes its press point from the box `Tab.thumb` returns. For a range `<input>` (`RANGE_JS`)
  that is its thumb, the DIV with id `thumb` in its user-agent shadow tree (`DOM.describeNode`, depth -1, pierce);
  for any other element it is the element. Main pressed a random point in the inner 60 % of the input's box, which
  lies on the track, and Chrome moved the thumb there. On `stealth-check/www/rangethumb.html` main changed the value
  in 23 of 25 clicks and printed `ok` for each (`evidence/issues/346-range-thumb-click/r1-coder/main-range-summary.txt`).
  The branch kept the value in 25 of 25, the range took focus each time, and each click was one trusted mousedown
  inside the thumb's box (`r1-coder/branch-range-check.txt`).
- **The input stays the target.** The hidden, inert and disabled guards, the hit test before and after the move,
  and a cover's name all still judge the input. Only the point comes from the thumb. A hit on the thumb is inside the
  input (`COVER_JS` crosses shadow roots), so a press on a custom thumb larger than its input is accepted: in the
  r1 branch run, 3 of 5 presses on the 44 px thumb landed outside the 12 px input's own box and kept the value (fix
  wave 1 below keeps the point inside that box). Judging the thumb instead would lose the cover's name, because the
  thumb has no AX node: a range under a cookie dialog would print `covered by div` where main prints
  `covered by dialog "…" (close: eN)`.
  `abx/tests/test_range_click.py::test_covered_range_is_refused_naming_its_cover_before_any_press` pins this.
- **Hover too.** `click_node` looks the thumb up whether or not it presses, so `hover` on a range also ends on its
  thumb. One path serves both, and a pointer over the thumb changes no value.
- **Edges, main vs branch** (`r1-coder/edge/main.txt`, `branch.txt`, 3 fresh loads each). A zero-width thumb and an
  RTL range: main changed the value 3 of 3, the branch 0 of 3. Two stacked ranges whose inputs take no pointer events
  and whose thumbs do (a price-range slider): main refused 5 of 6 clicks as `covered by div`, the branch clicked 6 of
  6 and kept both values. A thumb hidden with `display:none`: both refuse `not clickable (hidden)`.
- **Stealth.** No new CDP method: `DOM.describeNode` is on the allowlist (#283), and `RANGE_JS` runs in the isolated
  world. The events, their count and their timing are as on main, except that the path's duration follows the width
  of the box the point comes from. Only the point inside the element moves. TELLS C3 (offset from the centre) stays
  logged, not gated. A press on a thumb at either end of a range lies up to half the input's width from the input's
  centre.
- **Tests.** In 37b7043c, added lines only under `abx/tests` and in `stealth-check/t_abx.py`:
  `abx/tests/test_range_click.py` (5 tests, 4 red on main), `t_abx.py` `ALL_CHECKS[219..221]` with
  `check_range_thumb` and the harness-side `thumb_boxes`, and the page `stealth-check/www/rangethumb.html`.
  `stealth-check/www/probe.js` changes one line to log each mousedown's `isTrusted`.
- **Fix wave 1: the point stays inside the input's box** (r1-verifier finding V346-1). A 44 px thumb on a 12 px range
  inside a 14 px `overflow:hidden` box showed only its middle strip. The r1 code drew the point from the whole thumb
  box, and Chrome hit-tested the cropped part to `<body>`: `click` failed `not clickable (covered by body)` in 4 of
  10 fresh loads and `hover` in 6 of 10, where main's hover succeeds 5 of 5
  (`evidence/issues/346-range-thumb-click/rf1-coder/repro/before-fix.txt`, `r1-verifier/edge/main.txt`). `click_node`
  now draws the point from the part of the thumb's box inside the input's box (`_overlap`), and from the whole thumb
  box when the two share no area (a zero-size thumb). Main's point always lay inside the input's box, so the point
  is again somewhere main already relied on being shown. The wheel loop's "did the box move" bookkeeping reads the
  input's box again, as on main. Tests, added lines only (c0d1d2fc): `test_range_click.py`, 20 seeded clicks and 20
  seeded hovers on that cropped layout.
- **Review fix wave 1: the input's own attributes never name a part** (r1-review finding R346-1). `_parts` tested
  the input itself before its shadow tree, so `<input type=range id=thumb>` stood in for its own thumb: in real
  Chrome `click` printed `ok` and moved the value in 9 of 10 fresh loads, as on main. `first_part` shares the walk,
  so `type 01/15/2028` into `<input type=date role=spinbutton>` printed `ok` and left no date in 6 of 10 (main: 7 of
  10). `_parts` now yields only the nodes below the one it is given, which fixes both callers in one place; after it,
  10 of 10 kept the value and 10 of 10 set 2028-01-15
  (`evidence/issues/346-range-thumb-click/rvf1-coder/repro/before-fix.txt`, `main.txt`, `after-fix.txt`). Tests,
  added lines only (d568f582): `test_range_click.py`, 20 seeded clicks on a range whose own id is `thumb`, and
  `test_type.py::test_date_field_whose_own_role_is_spinbutton_is_pressed_in_its_first_part`.
- **Undo.** Revert the #346 squash commit.

## Probe KeyboardEvent.location check (2026-12-04, #72)
- The probe logs `KeyboardEvent.location` and `t_abx.py` gates C13 probe-wide (left modifiers 1, everything else 0);
  `abx press Control+Alt+Meta+Shift+End` covers all four modifiers. No abx code or CDP change.
- Planned for merge by the loop-2 gatekeeper (without the user; the push was refused, see the correction below) with two nits open, before the loop cap: R72-1 (press exit
  code not in the C13 detail) and V72-1 (probe key-log cap). Deferred to #92 rather than a fix wave because both are
  diagnosability only. Focus checks not exercised (screen locked); the diff touches no focus code.
  Evidence `evidence/issues/72-probe-key-location/` (REPORT.md, r1-verifier/, r1-review/). Undo: revert the squash commit.

## #72 test-line ruling after the loop-3 rebase (2026-12-04, verifier, without the user)
- Rebasing PR #91 onto main 95cf648 conflicted in `stealth-check/t_abx.py` (main grew `ALL_CHECKS` from 51 to 75
  entries). The C13 check string is appended after main's entries, and its one changed line is the index:
  `check(ALL_CHECKS[51], ...)` -> `check(ALL_CHECKS[75], ...)`. Ruled: accepted. The check text, condition and the
  `press Control+Alt+Meta+Shift+End` step are unchanged; `[51]` would now name main's `caps:` check. No main check
  was changed. TELLS.md and DECISIONS.md conflicts kept main's text plus #72's C13 row and entry.
- Correction to the entry above: PR #91 was not merged in loop 2 (the gatekeeper's push was refused), and #92 was
  closed by triage, so V72-1/R72-1 are no longer tracked there.
- Evidence: `evidence/issues/72-probe-key-location/loop3-r1-verifier/tests-diff.txt` (range-diff of the tests commit),
  `integration.txt` (C13 PASS, 120 key events), `red-run.txt` and `mutation-run.txt` (C13 FAIL). Undo: revert the PR.

## #72 gatekeeper, burn-down loop 3 (2026-12-04, without the user)
- Merge rule held on the rebased branch (origin/main 95cf648): last verifier and reviewer gates pass, no blocking,
  should-fix or failed check; the reviewer read the final code diff; unit suite 333 passed
  (`evidence/issues/72-probe-key-location/loop3-gatekeeper/rebased-tests.txt`); REPORT.md regenerated.
- Open nits handled, no follow-up issue (not at the loop cap): L3V-1/RV2-1 (stale REPORT.md) fixed by the new
  report; RV2-2 fixed by rewording the loop-2 entry above; L3V-2 (C13 covers probe pages only) needs no change today.
  R72-1/V72-1 stay as triage left them (#92 closed, not planned).
- Focus checks not exercised (screen locked in every run); the diff touches no launch or focus code.
  Undo: revert the squash commit.

## #72 gatekeeper, burn-down loop 4 (2026-12-05, without the user): not merged, back to draft
- The loop-3 rebase (local 4c65ed9) could not be pushed without a force-push, so the branch had diverged from the PR
  head 671dd40. Reconciled with no history rewrite: merged 671dd40 into the rebased branch with every conflict
  resolved to the rebased side (tree identical to 4c65ed9, merge 74aaa3c), then merged origin/main b2feab3 (05e7715).
  Both pushed as a plain fast-forward. Undo: revert the two merges, or `git reset` a local copy to 671dd40.
- Conflicts with main kept both intents: DECISIONS.md main's entries then #72's; TELLS.md #72's C13 row and #73's C14
  row; t_abx.py C13 name appended after main's 104 checks.
- **Unruled test change, so blocking (Severity e):** main grew `ALL_CHECKS` from 75 to 104 entries and `[75]` is now
  a #106 `back:` check, so the resolution changed `check(ALL_CHECKS[75], ...)` to `check(ALL_CHECKS[104], ...)` for
  C13 (`evidence/issues/72-probe-key-location/loop4-gatekeeper/tests-diff.txt`). The gatekeeper made the change, so it
  cannot rule on it. The same class was accepted in loop 3 ([51] to [75]). Next: one fresh verifier round that rules on
  the change here and runs `t_abx.py` at 05e7715+ (C13 PASS under its own name, main-vs-branch run). Then merge.
- Unit suite 474 passed after the merge (`loop4-gatekeeper/rebased-tests.txt`). PR #91 turned back to draft.

## #72 test-line rulings for the loop-4 and loop-5 merges of main (2026-12-18, loop-5 verifier, without the user)
- **Ruled: accepted, both.** Merge 05e7715 (main b2feab3) changed C13's `check(ALL_CHECKS[75], ...)` to
  `check(ALL_CHECKS[104], ...)`. Merge dcd5722 (main 41c5f95, made by this verifier) changed it to
  `check(ALL_CHECKS[217], ...)`. Each time, main had appended checks to `ALL_CHECKS` ahead of the C13 name, which
  stays the last entry. The check's text, its condition and the `press Control+Alt+Meta+Shift+End` step are unchanged.
  Left at the old index, C13 would report under main's #106 `back:` check (`[75]`) or #163 `cut emoji` check (`[104]`).
- Evidence (`evidence/issues/72-probe-key-location/loop5-r1-verifier/`): `tests-diff.txt` (each merge's
  `--remerge-diff`: the only changed test line is that index; the branch's own commits after the tests commit 9181a7c
  touch no test file); `compare.txt` (every branch `ALL_CHECKS` name is reported exactly once, apart from one name that
  main also never reports, tracked in #270; no check PASSes on main and fails on the branch); `integration.txt` and
  `repeat1-3.txt` (C13 PASS under its own name, 258 key events, `bad=[]`); `mutation-run.txt` (C13 FAILs with abx's
  location fix removed).
- Undo: revert the PR. The index has now moved three times (51, 75, 104, 217). Looking the check up by name would
  end that churn; proposed as a separate issue, not done here.

## #72 rvf1 coder: merged main 3ca93db0, C13 moves to `ALL_CHECKS[219]`, not yet ruled (2026-12-18, burn-down loop 5)
- **What.** The merge of origin/main 3ca93db0 (#345) conflicted in `ALL_CHECKS` and here. Both kept: #345's two
  `type --settle` names, then the C13 name, which stays last; #345's entries, then #72's. The C13 call auto-merged at
  `check(ALL_CHECKS[217], ...)`, the index of #345's first check, so this merge changes it to `[219]`.
- **Why `[219]`, not a lookup by name.** It is the one-line fix every earlier merge made, and the other 200-odd checks
  are still looked up by index. A lookup by name for C13 alone would be a second convention in one file.
- **Not ruled.** It is a changed test line in a conflict resolution (Severity e). The next verifier rules on it here.
  Evidence: `evidence/issues/72-probe-key-location/rvf1-coder/` (`tests-diff.txt`, `index-check.txt`,
  `integration.txt`, `compare.txt`). Undo: revert the merge commit.

## #72 test-line ruling for the merge of main 3ca93db0 (2026-12-18, loop-5 rvf1 verifier, without the user)
- **Ruled: accepted.** Merge 838bb354 (main 3ca93db0, #345) changed C13's `check(ALL_CHECKS[217], ...)` to
  `check(ALL_CHECKS[219], ...)`. #345 appended two `type --settle` names that its checks read at `[217]` and `[218]`;
  the C13 name stays the last entry, now `[219]`. Left at `[217]`, C13 would report under #345's first name. The
  check's text, its condition and the `press Control+Alt+Meta+Shift+End` step are unchanged, and the conflict kept
  both of #345's names. The earlier `[75]` -> `[104]` -> `[217]` changes stay ruled (entry above).
- Evidence (`evidence/issues/72-probe-key-location/rvf1-verifier/`): `tests-diff.txt` (the merge's `--remerge-diff`
  changes only that index; the branch's own commits after tests commit 9181a7c touch no test file);
  `index-check.txt` (220 names, `[217]`/`[218]` read once each by #345's checks, `[219]` once by C13, no index used
  twice); `integration.txt` and `compare.txt` (C13 PASS under its own name and both #345 names reported once each).
  Undo: revert the PR.

## #72 gatekeeper, burn-down loop 5 (2026-12-18, without the user): merged main dd3b3f3b, not merged, PR stays draft
- Merge rule step (3) merged origin/main dd3b3f3b (#346) as 5e361888. Conflicts kept both intents: `ALL_CHECKS` keeps
  #346's three `range:` names, then the C13 name last; DECISIONS.md keeps main's entries, then #72's. git auto-merged
  C13's call at `ALL_CHECKS[219]`, which is now #346's first range check, so the resolution moved it to `[222]`
  (R2R-1). Unit suite 841 passed. The AST audit finds `[219]`-`[222]` each read once, and the never-read list is
  main's own.
- **Unruled test change, so blocking (Severity e, G5-1):** `check(ALL_CHECKS[219], ...)` -> `check(ALL_CHECKS[222], ...)`
  is a changed test line in a conflict resolution. The gatekeeper made it, so it cannot rule on it. The same class
  was accepted five times before. Next: one verifier round rules on it here and runs t_abx.py at this head (C13 PASS
  under its own name, `[219]`-`[222]` each reported once, main-vs-branch). Then the gatekeeper merges at once,
  before main moves again. The lasting fix is #374 (look checks up by name).
- Evidence (`evidence/issues/72-probe-key-location/loop5-gatekeeper/`): `tests-diff.txt`, `index-check.txt`,
  `rebased-tests.txt`, `gates.txt`, `verdict.json`. Undo: revert merge 5e361888.

## #72 c2 coder: C13's check() passes its own name, then main 0594742b merged, not yet ruled (2026-12-26, loop 6)
- **What.** Commit 112268ae changes one test line: C13's `check(ALL_CHECKS[222], ...)` now passes the name as text,
  `check("probe: left Shift/Meta/Control/Alt report location 1, every other key 0 (C13)", ...)`. The condition, the
  detail and the `press Control+Alt+Meta+Shift+End` step are unchanged. A new unit test,
  `abx/tests/test_it_c13_name.py`, fails when C13 is read by index or is not reported by exactly one `check()` call.
- **Why now.** Main 0594742b appends 84 names to `ALL_CHECKS`, which puts C13 at `[306]`. git would have kept
  `[222]`, now main's first `drag:` check (#347). Main's #279 check already passes its name as text, so this adds no
  second convention. The loop-6 brief said the by-name fix (#374) had merged. It has not: its PR (#480) is open.
  C13's call already has the form that PR gives every call, so its tests pass on C13 when it merges.
- **Merge.** The merge of main 0594742b (d6b1eb6b) changes no `check()` line. Its conflicts kept both intents:
  `ALL_CHECKS` keeps main's names, then C13's name last; this file keeps the #72 entries, then main's.
- **Not ruled.** The changed line in 112268ae, and the earlier `[219]` -> `[222]` move in merge 5e361888 (G5-1), are
  test changes (Severity e). The next verifier rules on both here.
- Evidence (`evidence/issues/72-probe-key-location/c2-coder/`): `tests-diff.txt` (both diffs), `red.txt` (the new
  test fails on `[222]` and on `[306]`, passes on the name), `unit.txt`, `integration.txt`, `compare.txt`.
  Undo: revert 112268ae and the merge.

## #72 test-line rulings for merge 5e361888, commit 112268ae and merge d6b1eb6b (2026-12-26, loop-6 r4 verifier, without the user)
- **Ruled: accepted, all three.**
  - Merge 5e361888 (main dd3b3f3b, #346) changed C13's `check(ALL_CHECKS[219], ...)` to `check(ALL_CHECKS[222], ...)`
    (G5-1). #346 appended three `range:` names that its checks read at `[219]`-`[221]`, and the C13 name stayed last,
    at `[222]`. Left at `[219]`, C13 would have reported under #346's first range name. This is the same class as the
    five index moves ruled above. Commit 112268ae replaces the line, so no index remains at HEAD.
  - Commit 112268ae changed that line to `check("probe: left Shift/Meta/Control/Alt report location 1, every other
    key 0 (C13)", ...)`. The string is the same text as C13's `ALL_CHECKS` entry, and the condition, the detail, the
    `C13` design tag and the `press Control+Alt+Meta+Shift+End` step are unchanged. The commit's other test file,
    `abx/tests/test_it_c13_name.py`, is added lines only. Main's #279 check already passes its name as text.
  - Merge d6b1eb6b (main 0594742b) changes no `check()` line. Its conflict resolution keeps main's 84 new
    `ALL_CHECKS` names (222 to 306) and puts C13's name line below them, with the same text.
- Evidence (`evidence/issues/72-probe-key-location/r4-verifier/`): `tests-diff.txt` (the branch's own commits after
  tests commit 9181a7c1, then each merge's `--remerge-diff`; 112268ae is the only branch commit that touches a test
  file); `red.txt` (the new test fails when C13 is read as `[306]` or `[222]`, when its call is duplicated and when its
  name leaves `ALL_CHECKS`); `integration.txt` and `name-counts.txt` (C13 PASS under its own name, reported once, at
  48268999); `compare.txt` (main 0594742b, same command and ports). Undo: revert the PR.

## #350: `abx tabs` lists the agent's own tab chain, read-only (2026-12-18, burn-down loop 5, r1 coder)
- **What.** `abx tabs` is a new observe command. It makes one `Target.getTargets` call and follows `openerId` from
  the current tab while it names an open page. It prints one `- <url> · <title>` line per tab, the chain's top first,
  each tab indented under its opener, the current tab ending in `(current)`. It also lists each tab that a chain tab
  opened and abx did not switch to (a sibling), but not a sibling's own tabs. A tab with no opener (the user's,
  another agent's window) is never listed.
- **Decision made without the owner (from the issue).** A read-only `abx tabs` ships only if it needs no new CDP
  method. `Target.getTargets` is on the allowlist (`abx/tests/test_allowlist.py`, `ALLOW`), and `back` already calls
  it to find the opener, so the listing ships. Switching to an earlier tab stays out: raising it without closing the
  later tabs needs `Target.activateTarget` or `Page.bringToFront`, both on the never list. DESIGN-abx.md's non-goal
  line now names "switching tabs" where it named `tabs`.
- **Coder's choices.** (a) Each tab is indented under its opener, as `snapshot` indents by nesting, so a sibling
  sits under the tab that opened it and the tab `back` closes into is the one a level up. (b) A sibling's own
  children are left out, per the issue's rule ("tabs opened from a tab in the chain"). (c) Siblings keep Chrome's
  `Target.getTargets` order; CDP reports no tab-strip position. (d) URL and title come from the target list, so the
  command reads nothing in any page. (e) The chain stops at the topmost tab still open. Closing a tab in between
  does not cut it: Chrome then reports the closed tab's opener as the `openerId` of the tabs it opened, so
  `abx tabs` lists the tabs above and `back` reaches them (Chrome 159; r1 verifier finding V350-1,
  `evidence/issues/350-tabs-list/rf1-coder/repro-s4.txt`).
- **Stealth.** Nothing new. The browser answers `Target.getTargets`; no page session gets a call beyond the attach
  every command makes. TELLS.md is unchanged.
- **Tests.** In 6bf2a45f, added lines only under `abx/tests` and in `stealth-check/t_abx.py`: five tests in
  `abx/tests/test_tabs.py` (all red on main: `invalid choice: 'tabs'`), `t_abx.py` `ALL_CHECKS[222..225]` with
  `check_tabs`, and the pages `stealth-check/www/tabs2.html` and `tabs3.html` (it loads the probe). `tabs.html`
  gains a link to `tabs2.html`.
- **Deferred (gatekeeper, without the owner).** Five nits stay open in follow-up #377 instead of another fix wave,
  since none changes what `abx tabs` reports for a real chain: V350-2 (sibling order unstated in SKILL.md), V350-3
  (a title ending in `(current)`), RV2-1 (one long DESIGN line), RV350-1 (`KeyError` if the current tab closes
  mid-command), RV350-2 (README's "this task's tabs"). Evidence: `evidence/issues/350-tabs-list/REPORT.md`,
  Deferred. Undo: fix them under #377.
- **Undo.** Revert the #350 squash commit.

## A page Chrome holds for a pending navigation is loading, not hung (2026-12-09, #235, burn-down loop 4, r1 coder)
- **What.** A call that times out is judged once, in `Tab.send` where it timed out, by one `Page.captureScreenshot`
  (1 s) of the page; `Tab.crashed` is gone. Chrome sends a screenshot → `Loading`; refuses at once → `Crashed`; sends
  none → a plain `TimeoutError` (held). All three are `TimeoutError`s. `Tab.read` rides `Loading` out as it rides out
  a navigation's failed read. Run.main maps the type it gets: `Loading` → exit 1 `error: the page is still loading (the
  site has not answered yet) — run abx snapshot in a moment`, `Crashed` → #289's exit 1, any other `TimeoutError` →
  the exit-3 hand-off. It sends no screenshot of its own.
- **r1 fix wave (R235-1).** r1 had `Tab.why_silent` return a string, and `act` (for `open`) and Run.main asked it
  again after `Tab.send` had, so one unanswered call cost up to three 1 s screenshots. The verdict now rides on the
  exception's type, and `act` catches `(Crashed, Loading)` for `open`. Exit codes and lines are unchanged on both fake
  Chromes (`evidence/issues/235-slow-page-not-hung/rvf1-coder/probe-count.txt`).
- **`wait` on a page still on its way.** While the page's own read gets nothing, `cmd_wait` reads no frames, and a
  timeout there takes no error screenshot. Without this, `wait --text x --timeout 5` on a site that never answered
  took 75.5 s: three held reads per poll, then the screenshot's held `location()` and `getLayoutMetrics`
  (`r1-coder/repro/repro-branch.jsonl`, "never: wait 5 s").
- **Why.** Once a cross-document navigation has started, Chrome holds every call that reaches the page (reads,
  `Page.enable`, `Emulation.setFocusEmulationEnabled`, the AX tree, layout, hit tests) until the new page commits. It
  answers browser-side calls (history, input, a screenshot) at once, in about 0.08 s, for a typed, a link and a back
  navigation (`evidence/issues/235-slow-page-not-hung/r1-coder/repro/spike_held.txt` B-D, `spike_calls.txt` G,
  `spike_order.txt`, `spike_sequence.txt`). So a site slower than the 15 s call timeout made `CDP.send` raise
  `TimeoutError`. Run.main took every `TimeoutError` for a JS dialog or a hung page. A JS dialog stops the screenshot
  too, alone or during a pending navigation (`spike_held.txt` E, F). So does a page that re-asks `confirm()` every time
  it is answered: 12 of 12 probes timed out (`spike_calls.txt` I).
- **Decided without the user: only a call on the page's session can be `Loading`.** On an out-of-process iframe's
  own session Chrome refuses every screenshot ("Command can only be executed on top-level targets",
  `spike_calls.txt` H), and the page's screenshot says nothing about that frame's renderer. So a call there keeps
  main's behaviour: the page's screenshot tells only a crashed tab (`Crashed`) from the exit-3 hand-off.
- **Decided without the user: a call still held at its timeout is exit 1, not `url=?` and exit 0.** This covers
  `open`'s 30 s `Page.navigate`, `snapshot`'s AX read and an act's `ready_tab` while a page is on its way. The issue
  comment allowed either. Exit 1 ends `open` at 30 s, while going on would cost three more held reads (45 s). The
  navigation goes on in Chrome, and SKILL.md says not to repeat the act.
- **Decided without the user: `open` leaves a tab that is still loading.** Its `ready_tab` calls are held too, so
  r1 first made it exit 1 "still loading" (30.4 s) where main exits 3 (15.3 s), and the agent could not leave a site
  that never answers (`r1-coder/main-vs-branch.txt`, "never: open another page"). Like a crashed tab (#289), `open`
  now goes on when the act's first calls raise `Crashed` or `Loading`, and readies the tab right after `Page.navigate`. `Page.navigate` is
  browser-side and answered at once during a pending navigation (`spike_calls.txt` G). A tab a JS dialog holds still
  sends nothing and hands off. The flag `Run.crashed` became `Run.unready`.
- **Out of scope.** Shorter call timeouts: a held read still costs one 15 s call before abx knows. A shorter timeout
  would hand off a busy page that answers in 2-15 s today. `back` (or any act but `open`) while a page is still
  loading exits 1 "still loading" after its held `ready_tab`.
- **Not a tell.** No new CDP method and no allowlist change. `Page.captureScreenshot` is browser-side and unseen by
  the page (#289). It is still sent only after a call has gone unanswered for its timeout, and once per such call. A
  held `open` sends 1 where main sends 2; a crashed tab's `snapshot` and `open` send 1 as on main; a `snapshot` while
  a page is still loading sends 2, one per held call (`rvf1-coder/probe-count.txt`).
- **Tests.** Added lines only, in three tests commits, each red before its fix (`r1-coder/red.txt`, `red-wait.txt`,
  `red-open.txt`). b6c6578e: `abx/tests/test_slow_page.py` (cli.main against a fake Chrome that holds page calls
  until a commit and answers browser-side calls at once) and `t_abx.py` `ALL_CHECKS[216..218]` with a local slow
  server on `WEB_PORT + 7`. 23c6eab0: the `wait` timing test. 8a0ecce0: the `open` escape test and `ALL_CHECKS[219]`
  with a never-answering server on `WEB_PORT + 8`. Fix wave 1, 6f03fdfb: two tests in `abx/tests/test_hung_page.py`
  (a dialog-held `open` and a crashed tab's `snapshot` send one screenshot), red at af22959a with 3 and 2
  (`rvf1-coder/red.txt`). Loop 5, fix wave 2, ebd4eadb: two unit tests, added lines only. One in
  `abx/tests/test_frames.py` (R2-235-1) has `text` exit 3 when an out-of-process frame stops answering while the page
  still draws. The other, in `abx/tests/test_slow_page.py` (R2-235-2), has `open` ready a loading tab right after
  `Page.navigate`. Each test is red under its r2-review mutation (`c2-coder/mutation-oopif.txt`, `mutation-unready.txt`).
- **Merge of main in loop 5 (483e43fe).** Main's #233, #345, #346 and #350 had taken `ALL_CHECKS[216..225]`, so the
  four #235 checks moved to `[226..229]`. Their texts and conditions did not change. This changes four test lines in a
  conflict resolution, so the c2 verifier rules on it.
- **Ruling on the merge's test changes (r4 verifier, loop 5): accepted.** The resolution changes five lines of
  `stealth-check/t_abx.py` that #235 had added, and no line from main. Four are the `ALL_CHECKS` index in #235's
  `check()` calls (216..219 → 226..229). The fifth is the run-order comment above `check_slow_page()` (`12i` → `12k`).
  Main's checks took 216..225 and `12i`/`12j`, so the move keeps every index unique. Each new index points at the same
  check text as before, and no condition changed. The checks are as strong as they were
  (`evidence/issues/235-slow-page-not-hung/r4-verifier/merge-resolution.txt`, `tests-diff.txt`). Fix wave 2's test
  commit ebd4eadb adds lines only, so it needs no ruling. Undo: revert the #235 squash commit.
- **Deferred at merge (gatekeeper, loop 5).** Three `nit` findings stay open and go to #378: V235-1 (stale refs after
  a snapshot rides out a held read), C2-235-2 (`t_abx.py`'s port guard misses `WEB_PORT+7`/`+8`) and RV2-235-2 (the
  1 s judgment screenshot, not reproduced). None is blocking, the last verifier and reviewer passed, and nits get no
  fix wave. Earlier follow-ups: #334, #335, #336; check 113's race is #209
  (`evidence/issues/235-slow-page-not-hung/g5-gatekeeper/spot-check.txt`). Undo: close #378 and fix the nits here.
- **Undo.** Revert the #235 squash commit.

## #270: t_abx.py fails each `ALL_CHECKS` name the run never reported, matched exactly (2026-12-18, burn-down loop 5, r1 coder)
- **What.** At the end of `run_checks`, `fail_unreported()` adds a `FAIL` row for each `ALL_CHECKS` name that no row
  in `RESULTS` carries. A `check_*` call dropped from `run_checks`, or any other path that skips a check, now ends the
  run with exit 1 and names each check it skipped. Before, the run printed fewer `PASS` lines and exited 0.
- **Exact names, not the issue's prefix match.** `ALL_CHECKS` holds names that start other names: `back` starts five
  `back: …` names, `screenshot` starts the C14 size check, and `delayed render: wait --text` starts its timeout check.
  With prefix matching, a reported `back: …` row would count for an unreported `back`. The one name that was not
  reported verbatim, `ALL_CHECKS[70]`, now reports under its own name with `--max 12000` or `--max 4000` at the head
  of its detail. Its condition and its two rows per run are as on main.
- **A lock does not excuse a check that never ran.** `check()` turns a focus or `frontmost` row into `NOT-EXERCISED`
  on a locked screen. `fail_unreported()` writes its rows through `record()`, the half of `check()` that appends and
  prints, so they stay `FAIL`. A dropped `check_focus` call fails the run on a locked screen too.
- **Out of scope.** One gating name lives outside `ALL_CHECKS`: `focus: frontmost app restored after new-tab click`.
  `check_focus` reports it next to `ALL_CHECKS[42]`, so a dropped `check_focus` still fails the run through `[42]`.
- **Test lines.** After the tests commit 69d1b061, `stealth-check/t_abx.py` changes three existing lines: `return ok`
  moves below the new `record(...)` call in `check()`, and the `ALL_CHECKS[70]` call drops the ` --max {cap}` name
  suffix and puts `--max {cap}` at the head of its detail. They need the r1 verifier's ruling.
- **Undo.** Revert the #270 squash commit.

## #270: r1 verifier rules the three t_abx.py lines changed after the tests commit (2026-12-18, burn-down loop 5, lane A2)
- **What.** After tests commit `69d1b061`, `stealth-check/t_abx.py` removes or changes three lines that were on main;
  `abx/tests` changes by none, and the branch has no merge commits
  (`evidence/issues/270-unreported-checks/r1-verifier/tests-untouched.txt`). (1) `return ok` in `check()` moves below
  the new `record(...)` call. (2, 3) The `ALL_CHECKS[70]` call reports under `ALL_CHECKS[70]` instead of
  `ALL_CHECKS[70] + f" --max {cap}"`, and its detail starts with `--max {cap}`. Accepted.
- **Why.** (1) `check()` still computes the same status, appends the same row, prints the same line and returns the same
  `ok`; `record()` is the old body's last two lines. The #81 status tests pass unchanged (`r1-verifier/unit.txt`).
  (2, 3) The pass condition is unchanged token for token, and the loop still writes one row per cap. Exact-name
  matching needs the name verbatim. The verifier's branch run reports all 222 `ALL_CHECKS` names verbatim, with two
  `ALL_CHECKS[70]` rows whose details start `--max 12000` and `--max 4000`, both PASS. Main's run reports 221; `[70]`
  appears only with the suffix (`r1-verifier/analysis-branch.txt`, `r1-verifier/analysis-main.txt`). The two cap
  rows now share one name, so only their details tell them apart.
- **Undo.** Revert the #270 squash commit.

## #270: gatekeeper merges with four nits deferred to #380 (2026-12-18, burn-down loop 5, lane A2)
- **What.** PR #376 merges with four nits open: V2 (no unit test drives the `fail_unreported()` call in `run_checks`),
  R1 (a 127-column line in t_abx.py), R2 (the `test_it_status.py` docstring names only #81) and R3 (the test skips
  indices with no meaning). Follow-up #380 holds each with its evidence path and a suggested fix.
- **Why.** The last verifier (r2) and reviewer (r1) verdicts have no blocking finding and no failed check; nits do not
  hold a merge. The unit suite passes on the branch after `git merge origin/main`
  (`evidence/issues/270-unreported-checks/rebased-tests.txt`).
- **Undo.** Close #380, or revert the #270 squash commit.

## #271: t_abx.py takes the test Chrome's pid from the browser binary only (2026-12-18, burn-down loop 5, r1 coder)
- **What.** `chrome_main_pid()` in `stealth-check/t_abx.py` runs `pgrep -f` with
  `MacOS/Google Chrome --.*user-data-dir=<profile>`, which needs a flag right after the browser binary. The old
  pattern, `MacOS/Google Chrome .*--user-data-dir=<profile>`, also matched every helper, because helpers carry the
  browser's `--user-data-dir` and their binaries are named `Google Chrome Helper (...)`. The function returns the
  first pid `pgrep` lists, so a helper with a lower pid stood in for the test Chrome: "launch: exact Chrome flags"
  read a renderer's argv (`evidence/issues/188-upload-in-t-abx/r1-verifier/mutation-cover-fileok.txt`), and the focus
  monitor and the harness's front restore compare the front app with that pid.
- **Evidence.** On a throwaway Chrome (port 9350, three local pages), the old pattern matched the browser and 11
  helpers. The new one matches one pid, which is also the CDP listener and the SingletonLock pid
  (`evidence/issues/271-chrome-main-pid/r1-coder/real-chrome-pids.txt`). `pgrep` lists pids in ascending order, and
  pids wrap: a process started at 21:00:21 holds pid 370 and is listed before one started at 21:00:12 with pid 99909
  (`r1-coder/pgrep-order.txt`). A helper started after a wrap gets a lower pid than the browser.
- **Kept.** The new pattern accepts the flags in any order, as the old one did. The cleanup `pkill -f
  user-data-dir=<profile>` still matches the helpers, which it is meant to kill.
- **Test lines.** After the tests commit 82eb6233, `stealth-check/t_abx.py` changes one existing line, the `pgrep`
  pattern above. It needs the r1 verifier's ruling.
- **Undo.** Revert the #271 squash commit.

## #271 r1 verifier: test-change ruling (2026-12-18, burn-down loop 5)
- **What changed after the tests commit 82eb6233.** One line of `stealth-check/t_abx.py`: the `pgrep` pattern in
  `chrome_main_pid()`, from `MacOS/Google Chrome .*--user-data-dir=<profile>` to
  `MacOS/Google Chrome --.*user-data-dir=<profile>`. The branch has no merge commits, and the tests commit adds 25
  lines to `abx/tests/test_it_focus.py` and removes none
  (`evidence/issues/271-chrome-main-pid/r1-verifier/tests-untouched.txt`).
- **Ruling.** Accepted. The line is the fix itself, and no check's pass condition changes: "launch: exact Chrome
  flags" still needs exactly the five launch flags, and the focus checks still compare the front app with the pid
  this function returns. On a real throwaway Chrome the new pattern matches only the browser process, which is also
  the CDP listener and the SingletonLock pid. With a stand-in renderer on a lower pid, main's function returns the
  stand-in and its flags check fails, and the branch's returns the browser and passes
  (`r1-verifier/repro-main-vs-branch.txt`).
- **Undo.** Revert the #271 squash commit.

## A normal status ends only the landed domain's backoff streak (2026-12-05, #175, burn-down loop 4, r1 coder; superseded by the V1 and V2 fix waves below)
- **What.** `Pacer.response(domain, status, landed_domain)` popped the 429/503 streak of both domains on any other
  status. It now pops only `landed_domain or domain`, the domain whose server answered. Which domains a 429/503 holds
  and escalates is unchanged (both, #13 R2-1).
- **Why.** For `back` or a click, the paced domain is the page the act started on. After b.com answers 429 the tab
  sits on b.com's error page, so `back` to a.com is paced on b.com and lands on a.com with 200; b.com answered
  nothing, yet its streak was cleared and its next 429 waited 2 min again instead of 4 (TELLS D12: repeated early
  retries escalate the penalty). Repro on main: 140 s then 138 s (open/back/open) and 130 s (click/back/click); on the
  branch 276 s and 252 s (`evidence/issues/175-landed-domain-reset/r1-coder/repro-main.txt`, `repro-branch.txt`).
- **Residual (closed by the fix wave below).** As first written, an `open a.com` that redirected to b.com with 200 no
  longer ended a.com's streak. This entry called that a doubled next wait; the r1 verifier showed it compounds to the
  30-min cap and never resets (V1).
- **Test lines for the r1 verifier to rule (the coder does not rule).** Tests commit 093d37a changes one line of
  `abx/tests/CONTRACT.md`, the `Pacer.response` row: it adds the `landed_domain` argument the code has had since #13
  R2-1 and states the #175 reset rule. `test_pace.py` only adds lines (`r1-coder/tests-commit.txt`).
- **Undo.** Revert the fix commit; `test_a_normal_status_on_another_domain_keeps_the_streak` then fails again.

## Ruling: the `Pacer.response` row of abx/tests/CONTRACT.md (2026-12-05, #175, burn-down loop 4, r1 verifier)
- **What.** Tests commit 093d37a changes one existing test line: the `Pacer.response` row of `abx/tests/CONTRACT.md`.
  It is the only removed or changed line under `abx/tests` and `stealth-check/t_abx.py` on the branch. `test_pace.py`
  only adds lines, nothing under those paths changed after 093d37a, and the branch has no merge commits
  (`evidence/issues/175-landed-domain-reset/r1-verifier/tests-untouched.txt`).
- **Ruling: accepted.** The old row gave the pre-#13-R2-1 signature `(domain, status)` and "returns wait"; the code
  has taken `landed_domain` and returned the longest of two waits since #13 R2-1, so the new row corrects a stale
  contract line and loosens nothing the code did. Its 429/503 clause matches the code and `test_pace.py`. Its "other
  status" clause states the #175 rule (`landed_domain or domain` only); the r1 verifier's finding V1 (an `open` that
  redirects to another site: its domain answered with the redirect, yet its streak no longer ends, so main does better,
  `r1-verifier/redirect-main.txt` vs `redirect-branch.txt`) means a fix wave will likely change that clause again;
  that round's verifier rules the change.
- **Undo.** Restore the old row; it would then contradict code that has been on main since #13 R2-1.

## An `open` also ends the opened domain's backoff streak (2026-12-05, #175 V1, burn-down loop 4, rf1 coder)
- **What.** On a status other than 429/503, `Pacer.response(domain, status, landed_domain, kind)` also pops `domain`'s
  streak when `kind == "open"`; `Run.act` passes its kind through `check_status`. A click, `back` and the other acts
  keep the r1 rule (the landed domain only).
- **Why.** r1 verifier finding V1: `open twitter.com` redirecting to x.com is paced on twitter.com, which answered with
  the redirect. With only x.com reset, twitter.com's streak never ended while every open redirected: seven 429/200
  cycles waited 140, 260, 529, 1110, 1972, 2127, 1901 s (`evidence/issues/175-landed-domain-reset/r1-verifier/
  redirect-growth.txt`; real abx 275 s against main's 139 s, `redirect-branch.txt` vs `redirect-main.txt`). After the
  fix the same cycles, called as `open` now calls them, wait 140, 130, 132, 139, 134, 142, 138 s, as on main
  (`rf1-coder/repro-after-open.txt`), and the #175 proof still waits 276 s and 252 s (`rf1-coder/proof-175.txt`).
- **Residual (false, closed by the fix wave below).** This entry said a click that left the paced domain keeps its
  streak only until that domain next lands with a normal status. The r2 verifier showed a results list whose links
  open in new tabs never lands again, so the list site's streak compounds to the 30-min cap (V2).
- **Test lines for the rf1 verifier to rule (the coder does not rule).** The fix commit changes the `Pacer.response`
  row of `abx/tests/CONTRACT.md` again: it adds the `kind` argument and the `open` clause. Tests commit 0b7ce24 only
  adds lines (`test_pace.py`, `test_status.py`; `rf1-coder/test-diff.txt`).
- **Undo.** Revert the fix commit; `test_a_normal_status_after_an_open_ends_the_opened_domains_streak` and
  `test_a_200_ends_the_streak_of_each_domain_that_answered[open-redirects]` then fail.

## Ruling: the `Pacer.response` row of abx/tests/CONTRACT.md, again (2026-12-05, #175 V1 fix wave, burn-down loop 4, r2 verifier)
- **What.** Fix commit 3d9856d changes the same `abx/tests/CONTRACT.md` row a second time: it adds the
  `kind: str = "act"` argument and the clause "and `domain` too when `kind == "open"`". Since tests commit 093d37a this
  row is the only removed or changed line under `abx/tests` and `stealth-check/t_abx.py`; `test_pace.py` (+11) and
  `test_status.py` (+36) only add lines, and the branch has no merge commits
  (`evidence/issues/175-landed-domain-reset/r2-verifier/tests-untouched.txt`).
- **Ruling: accepted.** The row states what `Pacer.response` at ba193f1 does (`abx/abx/pace.py` 126-147) and what the
  added tests pin; it tightens the reset rule for `open` back to main's behaviour on V1's reproduction and loosens
  nothing (real abx: third redirected open waits 142 s on the branch, 141 s on main, `r2-verifier/redirect-branch.txt`,
  `redirect-main.txt`). The r2 verifier's finding V2 (a click from a results list that opens each result in a new tab
  keeps the list site's streak, which then compounds to the 30-min cap) means a later fix wave will likely change the
  "other status" clause again; that round's verifier rules the change.
- **Undo.** Restore the 093d37a row; it would then contradict the `kind` argument the code takes.

## A normal status ends the act's own domain's streak unless the act left that domain's error page (2026-12-05, #175 V2, burn-down loop 4, rf2 coder)
- **What.** `Pacer.response` takes `start_status`, the HTTP status of the page the act started on, which `Run.act`
  already read with `DOC_JS` and now keeps. On a status other than 429/503 it pops `landed_domain or domain`, and
  `domain` too when `kind == "open"` or `start_status` is not 0, 429 or 503. So only a `back` or click from `domain`'s
  own error page, or from a page with no status, keeps `domain`'s streak; that is the only difference from main.
- **Why.** r2 verifier finding V2: a results list whose links open in new tabs, worked as SKILL.md says (click,
  then `abx back` closes the tab without an act). Each click is paced on the list site, and a result's 429 holds and
  escalates it too (#13 R2-1). With only the landed domain reset, the list site never landed again, so its streak
  never ended: seven cycles waited 140, 260, 529, 1110, 1972, 2127, 1901 s (`evidence/issues/175-landed-domain-reset/
  r2-verifier/growth.txt`; real abx 252 s against main's 126 s, `r2-verifier/newtab-branch.txt`, `newtab-main.txt`).
  V1 and V2 broke one premise: that the paced domain answered nothing unless the act was an `open`. That holds only
  when the act left the paced domain's own error page, and the start page's status shows it, not the act's kind. A
  429 hold of the paced domain assumes it may have answered; the reset now assumes the same, except on the page where
  it surely did not. After the fix the V2 cycles wait 140, 130, 132, 139, 134, 142, 138 s, as on main; V1's cycles
  match main and the #175 proof still waits 276 s and 252 s (`rf2-coder/flows.txt`).
- **Why the `open` clause stays (the verifier suggested dropping it).** With the start page's status alone, an `open`
  that leaves the landing site's 429 page (V1's real sequence: open twitter.com, x.com answers 429, open twitter.com
  from that error page) keeps twitter.com's streak, and V1's growth comes back (`rf2-coder/mutants.txt`, M2). Telling
  that page apart needs its domain, one more read on every `open`; the act's kind already says `open` asked `domain`.
- **No status counts like 429/503.** A page with no HTTP status (Chrome's page for a load that got no response, or a
  timing entry that could not be read) is one `domain` answered nothing on, so a `back` or click from it keeps
  `domain`'s streak, erring toward waiting longer. 0 is also the default, so the issue's Done-when call
  `response('b.com', 200, 'a.com')` still keeps b.com's streak.
- **Test lines for the next verifier to rule (the coder does not rule).** Tests commit 09e6919 changes
  `abx/tests/test_status.py` `test_a_200_ends_the_streak_of_each_domain_that_answered`: its `click-lands-elsewhere`
  case now expects `{}` (twitter.test's streak ends, as on main: the click started on a 200 page; the old `{"twitter.test":
  1}` pinned V2's defect), the parametrize gains a `start` column and two cases (`open-from-its-429-page-redirects`
  expects `{}`, `act-from-its-429-page` expects `{"twitter.test": 1}`), `ActCDP` gets the start page's status, and the
  docstring states the new rule. It also changes the `Pacer.response` row of `abx/tests/CONTRACT.md` (`start_status`
  argument and reset clause). `test_pace.py` only adds lines (`rf2-coder/test-diff.txt`).
- **Undo.** Revert the fix commit; `test_a_normal_status_after_a_click_from_a_normal_page_ends_its_streak` and
  `test_a_200_ends_the_streak_of_each_domain_that_answered[click-lands-elsewhere]` then fail.

## Ruling: the #175 V2 fix wave's test lines (2026-12-05, #175 V2 fix wave, burn-down loop 4, r3 verifier)
- **What.** Tests commit 09e6919 changes `abx/tests/test_status.py`
  `test_a_200_ends_the_streak_of_each_domain_that_answered`: the parametrize gains a `start` column, the
  `click-lands-elsewhere` case now expects `{}` where it expected `{"twitter.test": 1}`, two cases are added
  (`open-from-its-429-page-redirects` → `{}`, `act-from-its-429-page` → `{"twitter.test": 1}`), `ActCDP` gets the start
  page's status, and the docstring states the new rule. The same commit changes the `Pacer.response` row of
  `abx/tests/CONTRACT.md` (`start_status` argument and reset clause). `test_pace.py` only adds lines; `t_abx.py` is
  untouched; the branch has no merge commits. Net against tests commit 093d37a the CONTRACT.md row is still the only
  removed line (`evidence/issues/175-landed-domain-reset/r3-verifier/tests-untouched.txt`).
- **Ruling: accepted.** The flipped `click-lands-elsewhere` expectation pinned finding V2, a case where main did
  better than the branch (r2 verifier: real abx 126 s on main vs 252 s on the branch). The new expectation matches
  main for a click from a 200 page, and the #175 behaviour it gave up is pinned more precisely by the added
  `act-from-its-429-page` case and by the untouched Done-when tests in `test_pace.py`, which all pass at 6df3e51
  (`r3-verifier/donewhen-tests.txt`). Each of the 7 mutants of the rule is killed (`r3-verifier/mutants.txt`). The
  CONTRACT.md row states what `Pacer.response` at 6df3e51 does. Real abx at 6df3e51, local pages: the issue's proof
  waits 272 s (click) and 269 s (open) against main's 139 s and 143 s; V2's new-tab list waits 137 s with the list
  site's streak ended, as on main (139 s); V1's redirect waits 128 s, main 131 s (`r3-verifier/e2e-*.txt`,
  `newtab-*.txt`, `redirect-*.txt`). Nothing is loosened.
- **Undo.** Revert 09e6919 and d0a573a together; reverting the fix alone leaves the new tests red (`rf2-coder/red.txt`).

## A page at a URL with no host ends no backoff streak (2026-12-19, #175 RW1, burn-down loop 5, c2 coder)
- **What.** `Run.check_status` falls back to the paced domain only when the landed URL cannot be read. A page at a
  readable URL with no host (about:blank, a file:// page) now counts as one no site sent, beside #285's cached and
  restored documents: `Pacer.response` is not called, so it holds nothing and ends no streak. Before, `domain_of(url)
  or self.domain` gave that page to the paced domain, and the reset popped its streak.
- **Why.** Review round 2 finding RW1: a click on b's 429 page that lands on a hostless page ended b's streak, so its
  next 429 waited 2 min again. The reviewer assumed such pages read status 0. Chrome says otherwise
  (`evidence/issues/175-landed-domain-reset/c2-coder/probe-status0.txt`): about:blank reads status 0 and transferSize
  0, which #285 (merged from main) already treats as not sent, and a file:// page reads status 200 with a
  transferSize, which the fallback still gave to the paced domain. Real abx on main and on the branch before the fix
  already keeps the streak for `abx back` to about:blank (#275 paces `back` on the page it loads), a click on the 429
  page's own Back button and a click on its link to about:blank (`c2-coder/hostless-e2e-main.txt`,
  `hostless-e2e-before.txt`). The fix makes the rule depend on the URL, not on a transferSize that happens to be 0.
  A status-0 rule was tried first and dropped: it misses file:// pages.
- **After the merge with #275.** `back` is now paced on the page it loads, so for a `back` the start page's status
  describes the site it leaves. `Pacer.response` then keeps the paced domain's streak when a `back` from a 429/503
  page lands, through a redirect of the entry it loads, on a third site, although that domain answered with the
  redirect. That errs toward waiting longer (TELLS D12) and needs a redirecting history entry on a domain with a
  streak; left as is.
- **Test lines.** Tests commit 14e4c7d adds lines only (`test_a_page_with_no_host_ends_no_streak`). The merge
  8df2d85, made by the loop-4 gatekeeper and pushed in this wave, resolved a conflict in `abx/tests/CONTRACT.md` by
  keeping the branch's `Pacer.response` row over main's #186 rewording of the old row (`c2-coder/tests-untouched.txt`);
  that resolution is for this round's verifier to rule.
- **Undo.** Revert the fix commit; `test_a_page_with_no_host_ends_no_streak[file]` then fails (`c2-coder/red.txt`).

## Ruling: merge 8df2d85's `Pacer.response` row in abx/tests/CONTRACT.md (2026-12-19, #175 RW1 fix wave, burn-down loop 5, r4 verifier)
- **What.** Merge 8df2d85 (origin/main into the branch) met a conflict in the `Pacer.response` row of
  `abx/tests/CONTRACT.md`. Main's #186 (8d4086f) had changed the old row `(domain, status)` to document
  `landed_domain`: 429/503 counts each of the two that is not `pace_skipped`, any other status resets both, 0 and
  nothing recorded when both are `pace_skipped`. The resolution keeps the branch's row and drops main's. This wave's
  other test lines are added only: tests commit 14e4c7d adds `test_a_page_with_no_host_ends_no_streak`, fix commit
  487adb4 touches no test file, merge 6bbc869's resolution of `test_status.py` keeps both sides' tests, and merge
  7683f3f's remerge diff over `abx/tests` and `stealth-check/t_abx.py` is empty
  (`evidence/issues/175-landed-domain-reset/r4-verifier/tests-untouched.txt`).
- **Ruling: accepted.** The branch's row already states everything main's row added: the `landed_domain` argument,
  a hold on each of the two domains, and no record for a `pace_skipped` domain (0 when both are). The one clause that
  differs, the reset, is the #175 change itself, and keeping main's "resets n for both" would state the bug this PR
  fixes. Both intents are kept. The row describes `Pacer.response` at c1deefd: the #175 tests pass on the branch and
  the Done-when tests fail on main 5d0b1f8 with 138 s and 130 s (`r4-verifier/donewhen-tests.txt`). Nothing is
  loosened. The row's parenthesis still lists `back` among the acts after which the two domains differ, which #275
  made rare (c2-coder finding C2-2, nit, left for the next ruled change of that row).
- **Undo.** Replace the row with main's text from 8d4086f, which describes main's reset, not this branch's.

## #175's open nits go to follow-up #382; PR #193 merges below the loop cap (2026-12-19, burn-down loop 5, gatekeeper)
- **What.** PR #193 merges with nits C2-1, C2-2, RV5-2 and RV5-3 open, filed together as #382. RV5-1 (stale
  REPORT.md status and PR body line) is fixed in this gatekeeper's REPORT.md and PR body. V4-1 and C2-3 are #209.
- **Why.** The merge rule holds: the last verifier (r4) and reviewer (r3-review) verdicts pass with no blocking
  finding and no failed check, every changed test line is ruled above, the unit suite is green after merging
  origin/main (`evidence/issues/175-landed-domain-reset/gatekeeper-l5/rebased-tests.txt`), and a fix wave runs only
  for should-fix findings. C2-2 and RV5-2 change test-file prose, which needs a verifier's ruling; RV5-3 adds one
  test row. Each fits the next change that touches those files.
- **Undo.** Take #382 into a fix wave, or revert the squash commit.

## #271 gatekeeper: nits deferred to #383 (2026-12-19, burn-down loop 5)
- **What.** The verifier and reviewer gates passed with three nits open. R1-STALE-REPORT is fixed by the regenerated
  `REPORT.md`. DOCSTRING-CLAIM (the new test's docstring overstates its stand-ins) and R2-TEST-CLEANUP (its
  `SingletonLock` setup sits outside the `try`) both change test lines, which need a verifier's ruling, so they go to
  #383 rather than a fix round of their own.
- **Evidence.** `evidence/issues/271-chrome-main-pid/r1-verifier/verdict.json`, `r1-review/verdict.json`, `gates.txt`.
- **Undo.** Take #383 into a fix wave.

## #146 c2 coder: merge with main, the opener's old HTTP status (2026-12-19, burn-down loop 5)
- **Merge.** `origin/main` (`c83809f`, 43 commits) was merged into the branch (`b1ef044`); eight files conflicted.
  Each resolution keeps both sides:
  - `act` keeps main's crash and slow-load handling, downloads and start status (#289, #235, #290, #175) and the
    branch's `TabClosed` handling.
  - `cmd_back` paces on the previous entry's domain, as main does (#275). It re-reads the history inside the act after
    the pacer's wait, as the branch does (R106-1). Both sets of tests pass.
  - `Tab.send` maps -32001 on the page's session to `TabClosed`, and maps an unanswered call to `Loading` or `Crashed`.
  - SKILL.md, DESIGN-abx.md, TELLS.md and this file keep both texts.
- **Test lines changed in the conflict resolution (ruling pending: the next verifier rules them).** Five lines:
  - `abx/tests/test_tabs.py`: the branch's fake `class Browser(FakeCDP)` is renamed `NewWindowCDP`, and so is its one
    use in `step`. Main added another `class Browser` to the same module for `abx tabs` (#350), so the later definition
    would replace the earlier one for both sets of tests.
  - `stealth-check/t_abx.py`: `check_self_close` uses `ALL_CHECKS[231]` and `[232]`, not `[131]` and `[132]`. Main's
    new checks took positions 131 onward, so the branch's two names moved to the end of the list unchanged. The call
    moved after main's 12c-12k calls, and its comment label changed from 12c to 12l.
  - Evidence: `evidence/issues/146-closed-tab-opener/c2-coder/tests-diff.txt` (`git show --remerge-diff b1ef044`).
- **R2-1 fixed.** `act` runs `check_status` only when it ends in its own tab or a tab it opened. An opener that a
  closed tab hands back to existed before the act, and abx did not read its document then. The challenge check still
  runs there. At the merge, main's cache check (#285) turned the same comparison into
  `HTTP 404 (from Chrome's cache; nothing was sent)` and, on the fake Chrome, a `TypeError` in the existing
  closing-press test. Evidence: `c2-coder/merge-red-trace.txt`, `red-r2-1.txt`, `unit.txt`,
  `repro-status-after-fix.txt`. Undo: revert the fix commit `8924abb`.
- **R2-2 fixed** in SKILL.md: `error: this tab closed; …` after an act means the action may have happened.
- **R2-3 left open (nit).** Passing the caller's target info into `switch_to` changes its signature, and an existing
  test line calls it (`test_tabs.py:76`, `run.switch_to("B")`). That change needs a ruling for one saved round trip.
- **Not changed.** After a close, `Pacer.after` still records a slot on the opener's site as where the act landed. That
  counts one extra act there, which makes abx wait more, never less.

## #146 test-change ruling: test lines changed in the merge with main (2026-12-19, burn-down loop 5, r4 verifier)

Ruled by the r4 verifier (not the coder). The branch's own commits since the tests commit `3d15ce5` add test lines only,
apart from the `3fc62ab` line ruled above. The merge `b1ef044` changed five test lines in its conflict resolution
(`git show --remerge-diff b1ef044`, in `evidence/issues/146-closed-tab-opener/r4-verifier/tests-diff.txt`).
**Accepted**, all five:
- `abx/tests/test_tabs.py`: the branch's fake `class Browser(FakeCDP)` is now `class NewWindowCDP(FakeCDP)`, and `step`
  builds `NewWindowCDP(pages)`. Main added its own `class Browser` (#350) further down the same module, which would
  replace the branch's class for the branch's tests. The class body and every assertion are unchanged. The unit suite
  runs both sets of tests: 903 passed at `4abde45` (`r4-verifier/unit.txt`).
- `stealth-check/t_abx.py`: `check_self_close` reports `ALL_CHECKS[231]` and `[232]` instead of `[131]` and `[132]`, and
  its call moved after main's 12c-12k checks with the comment label 12l. Main's new checks took positions 131 onward, so
  the branch's two check names moved to the end of the list with their text unchanged; at `4abde45`, `ALL_CHECKS[231]`
  and `[232]` are those two names, and main's checks keep the indices they have on main. The conditions checked are
  unchanged. Both checks pass in this round's integration run (`r4-verifier/integration-1.txt`, lines 197-198).

## #146 gatekeeper, burn-down loop 5: merged with three nits open (2026-12-19)
- What: PR #232 is squash-merged. The merge rule holds at `50698859`: the r4 verifier and r3 reviewer report no
  `blocking` finding and no failed check; the r3 reviewer read the diff at `cc66beac` (later commits add evidence only);
  903 unit tests pass after `git merge origin/main` (already up to date); REPORT.md proves the Done-when. Every changed
  test line is ruled (the two "#146 test-change ruling" entries above).
- Open nits, not at the loop cap, so no fix wave is required: R3-1 (the status of a page the popup loaded in the opener
  is not reported, as on main; `DESIGN-abx.md:110` overstates it) is filed as #387. R3-2 / R2-3 (`switch_to`'s extra
  `Target.getTargets`) and C2-1 (an unanswered call on a closed tab, assumption) are left without an issue; the
  reasons are in "#146 c2 coder" above.
- Evidence: `evidence/issues/146-closed-tab-opener/REPORT.md`, `gates.txt`, `rebased-tests.txt`.
- Undo: revert the squash commit on `main`.

## The integration harness reaches its test Chrome directly, never through a proxy (2026-12-19, #307, burn-down loop 5, r1 coder)
- **What.** `stealth-check/t_abx.py` builds one opener with no proxy handler,
  `DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))`. Its 24 `urllib.request.urlopen` calls
  (Chrome's `/json/list`, `/json/close/<id>` and `/json/new`, and the probe server's readiness wait) now call
  `DIRECT.open`, and its 3 websockets `connect` calls pass `proxy=None`, as abx's own two calls have since #281. A
  script made the swap (`evidence/issues/307-harness-loopback-no-proxy/r1-coder/swap.py`; run on main's file, it
  gives the branch's file).
- **Why.** With `http_proxy` and `https_proxy` set and no `no_proxy`, the harness's calls went to the proxy. A closed
  proxy refused the connection and a refusing one answered 403, so the harness's CDP helpers failed
  (`r1-coder/red.txt`).
- **Why an opener of its own.** `ENV`, which every abx command the harness runs gets, copies `os.environ`, so a
  `no_proxy` set there would also hide abx's own proxy handling from the run. `urllib.request.install_opener` would
  change `urlopen` for the whole process, and the unit tests import the harness into pytest's process.
- **Not a tell.** Only the harness's own calls change. abx, Chrome's flags and the CDP allowlist stay as they are.
- **Test-file change.** The fix edits `stealth-check/t_abx.py` after the tests commit: 2 lines added (the opener and
  a docstring line) and 30 changed (24 `urlopen` calls, 3 `connect` calls, 3 continuation lines re-indented under
  the shorter call). It needs a verifier's ruling.
- **Undo.** Revert the #307 squash commit.

## Ruling: the #307 fix's 30 changed lines in stealth-check/t_abx.py (2026-12-19, #307, burn-down loop 5, r1 verifier)
- **What.** After tests commit 2b79b0a9, fix commit d53625bb changes 30 lines of `stealth-check/t_abx.py` and adds 2
  (the `DIRECT` opener and one docstring line). `abx/tests` is untouched after the tests commit, and the branch has no
  merge commits (`evidence/issues/307-harness-loopback-no-proxy/r1-verifier/tests-diff.txt`). Each of the 30 removed
  lines equals an added line once `urllib.request.urlopen(` reads `DIRECT.open(`, `, proxy=None)` is dropped and
  whitespace is ignored (`r1-verifier/tests-diff-pairing.txt`). The coder's `swap.py` run on b99fa780's file gives the
  branch's file byte for byte (`r1-verifier/swap-check.txt`).
- **Ruling: accepted.** The lines change how the harness reaches its own test Chrome and probe server, and no check's
  condition, expectation or name. Behind a proxy that answers 403 to every request, the branch's harness reports
  227 PASS and 0 FAIL and sends the proxy nothing; main's harness, with the same command, sends the proxy 50 readiness
  GETs and a `/json/list`, and stops with a traceback after 45 checks (`r1-verifier/it-branch-proxied.txt`,
  `it-main-proxied.txt`, `main-vs-branch.txt`). Nothing is loosened.
- **Undo.** Revert the #307 squash commit.

## #307 fix wave 1 after review: #232's two `/json/list` calls go direct (2026-12-19, #307, burn-down loop 5, rvf1 coder)
- **What.** `origin/main` (`ee5afb3d`) was merged into the branch (`1f337dd9`). It brings #232's `check_self_close`,
  whose two `urllib.request.urlopen(.../json/list)` calls merged without a conflict and failed this branch's
  `test_no_harness_call_takes_the_default_proxy` (reviewer finding RV1). Both calls now use `DIRECT.open`. The merge's
  only conflict was this file, where both sides appended entries; the resolution keeps both.
- **Test-file change.** The fix commit changes 3 lines of `stealth-check/t_abx.py` after the tests commit: the two
  calls and the continuation line re-indented under the shorter first call. The merge's own resolution changes no test
  line. It needs a verifier's ruling.
- **Evidence.** `evidence/issues/307-harness-loopback-no-proxy/rvf1-coder/`.
- **Undo.** Revert the #307 squash commit.

## Ruling: the #307 review fix wave's 3 changed lines in stealth-check/t_abx.py (2026-12-19, #307, burn-down loop 5, rvf1 verifier)
- **What.** After tests commit 2b79b0a9, fix commit 24fd4204 changes 3 lines of `stealth-check/t_abx.py` in #232's
  `check_self_close`. The merge with main (`1f337dd9`) changes no test line in its conflict resolution
  (`git show --remerge-diff`, `evidence/issues/307-harness-loopback-no-proxy/rvf1-verifier/tests-diff.txt`). Each of the 3
  removed lines equals its added line once `urllib.request.urlopen(` reads `DIRECT.open(` and whitespace is ignored
  (`rvf1-verifier/tests-diff-pairing.txt`).
- **Ruling: accepted.** The lines change how `check_self_close` lists Chrome's pages, and no check's condition,
  expectation or name. Without a proxy, the head's harness reports 230 PASS and 0 FAIL, and both #146 closing-tab checks
  pass (`rvf1-verifier/it-branch-noproxy.txt`). Behind a refusing proxy, the proxy receives nothing and both checks pass
  (`rvf1-coder/it-branch-proxied.txt`). Nothing is loosened.
- **Undo.** Revert the #307 squash commit.

## #307 gatekeeper: the stale-report finding is fixed by the gatekeeper's report (2026-12-19, #307, burn-down loop 5, gatekeeper)
- **What.** The r2 reviewer's one should-fix finding (R2-1) says `REPORT.md` was stale. The gatekeeper rewrote
  `evidence/issues/307-harness-loopback-no-proxy/REPORT.md` at the head and merged without a further coder round.
- **Why.** The finding names only the report, which the gatekeeper writes before every merge. The same reviewer found
  the code correct and every test change ruled (`r2-review/verdict.json`).
- **Undo.** Revert the #307 squash commit, or reopen the finding as a new issue.

## #209: a command's event window in the integration harness opens at the command's start (2026-12-19, #209, burn-down loop 5, r1 coder)
- **What.** `in_window` in `stealth-check/t_abx.py` counted the probe page's events from 300 ms before a command's
  `t0` to 300 ms after its `t1`. It now counts them from `t0`. The trailing 300 ms stays. The change covers every
  caller: `keys_in`, `clicks_in`, the range check's change events and the non-ASCII check's input events.
- **Why.** The page stamps each event with `Date.now()` and the harness takes `t0` with `time.time()` just before it
  starts `uv run abx`. Both read the system clock, so an event stamped before `t0` came from an earlier command. Each
  time the previous `abx type`'s last keyup came less than 300 ms before the next command's `t0`, that keyup failed
  the focusable-icon check (#164 V1) or the custom-select check (#164 RV1). The same lead pad can put the previous
  command's last mousedown into a `not clicks_in(r)` check, so the fix goes in `in_window` and covers every caller.
- **Evidence.** `evidence/issues/209-key-window-prev-keyup/r1-coder/`: `red.txt` and `unit.txt` (the new
  `abx/tests/test_it_key_window.py`, failing on main and passing on the branch), and `replay.txt`. The replay fed 393
  recorded runs to main's and the branch's harness. Main's harness reproduces all 83 recorded focusable-icon FAILs
  and 51 of the 52 recorded custom-select FAILs, and the branch's harness passes those 134. The other custom-select
  FAIL comes from a red run that sent no keys, and it fails on the branch too. Across every command of every run, the
  branch drops 1925 events that main counted, each inside the previous command's window. The earliest event a command
  caused came 116 ms after its `t0`.
- **Test-file change.** The fix changes 1 line of `stealth-check/t_abx.py` after the tests commit. It needs a
  verifier's ruling.
- **Undo.** Revert the #209 squash commit.

## Ruling: the #209 fix's changed line in stealth-check/t_abx.py (2026-12-19, #209, burn-down loop 5, r1 verifier)
- **What.** After tests commit 31cadfe5, fix commit 9dff0a91 changes 1 line of `stealth-check/t_abx.py`: `in_window`
  drops ` - pad_ms` from the start of the window. `abx/tests` is untouched after the tests commit, the tests commit
  only adds lines, and the branch has no merge commits
  (`evidence/issues/209-key-window-prev-keyup/r1-verifier/tests-diff.txt`).
- **Ruling: accepted.** The line is the fix the issue asks for. No check's condition, expectation or name changes. The
  window now starts at the command's `t0`, and the harness takes `t0` before it starts `uv run abx`, so the line drops
  only events stamped before the command started. In a live run of checks 112-114, repeated 12 times on a throwaway
  Chrome and judged by both harnesses on the same probe log, main's harness failed the focusable-icon check 4 times
  and the custom-select check 4 times. Each of those 8 FAILs had the previous `type`'s last key under 300 ms before
  `t0` (223 to 296 ms) and at the head of the key list. The branch's harness passed all 36 checks. The earliest key a
  command sent came 686 ms after its `t0` (`r1-verifier/repro-live.txt`). Nothing is loosened.
- **Undo.** Revert the #209 squash commit.

## #209 gatekeeper: merged below the loop cap with two review nits deferred to #391 (2026-12-19, burn-down loop 5, lane A2)
- **What.** PR #390 merges after one coder, verifier and reviewer round. Two code-review nits stay open in follow-up
  #391: the parameter name `pad_ms` in `in_window` now pads only the window's end (RV1-N1), and the probe records in
  `abx/tests/test_it_key_window.py` carry fields `keys_in` and `clicks_in` never read (RV1-N2). The third nit
  (RV1-N3, stale "needs a ruling" text) is fixed in `REPORT.md` and the PR body.
- **Why.** The merge rule holds: every verdict gates `pass`, no check failed, a reviewer read the final code diff, and
  the unit suite passes after merging `origin/main`. A nit gets no fix wave.
- **Evidence.** `evidence/issues/209-key-window-prev-keyup/gates.txt`, `spot-check.txt`, `rebased-tests.txt`,
  `r1-review/verdict.json`.
- **Undo.** Close #391 and make the two edits on a branch of their own.

## #140: before each open, the caps check drops the open gap, so only the cap can make an open wait (2026-12-19, #140, burn-down loop 5, r1 coder)
- **What.** Before each of its three opens, `check_caps` in `stealth-check/t_abx.py` removes `::1` from the `next`
  entries in `pacing.json`. The act history the cap counts and the 2/30s cap stay. Neither caps check changes its
  conditions.
- **Why.** Before an act, `Pacer.before` waits for the later of two times: the end of the previous act's open gap
  (log-normal, median 5 s) and the moment the cap frees a slot. The check assumed the gaps end inside 30 s. In the
  loop-3 mutation run for the key-location fix (#72), cap2 drew a 26 s gap. The third open then waited for its own
  gap, logged no cap, and the check failed. The same race failed the check under a 2/20s window while it was being
  built (#12, `evidence/issues/12-pacing-window-caps/r1-coder/integration-flaky-20s-window.txt`). With the gap at zero, only the
  cap can make the third open wait (`evidence/issues/140-caps-check-gap/r1-coder/red.txt`).
- **Why not the issue's suggestions.** `ABX_PACE=0` makes `Pacer.before` return before it reads caps
  (`pace_skipped`; `abx/tests/test_pace.py::test_caps_skipped_where_pacing_is`), so the cap would never fire. A
  2/60s cap keeps the race at lower odds, and the third open would wait 30 s longer in every run.
- **Not a tell.** Only the harness changes. abx, its pacing and the CDP allowlist stay as they are.
- **Test-file change.** The fix edits `stealth-check/t_abx.py` after the tests commit. One line (the three opens)
  becomes a 5-line loop, and 3 comment lines change (the check's header comment and the `10c` section line). It
  needs a verifier's ruling.
- **Undo.** Revert the #140 squash commit.

## Ruling: the #140 fix's changed lines in stealth-check/t_abx.py (2026-12-19, #140, burn-down loop 5, r1 verifier)
- **What.** After tests commit 0c754754, fix commit 9d44d9fa removes 4 lines of `stealth-check/t_abx.py` and adds 9.
  The line that ran `check_caps`'s three opens becomes a loop that removes `::1` from `pacing.json`'s `next` before
  each open. Two lines of the check's header comment and the `10c` section line change. `abx/tests` is untouched after
  the tests commit, the tests commit only adds lines, and the branch has no merge commits
  (`evidence/issues/140-caps-check-gap/r1-verifier/tests-diff.txt`).
- **Ruling: accepted.** Both caps checks keep their conditions, expectations and names, and so do the cap, the act
  history and the three opens. The change removes the open gap pacing draws, which the check does not test and which
  could outlast the cap. The check still fails for an abx that ignores the cap: the no-pacing control fails both caps
  checks, and a harness that also clears `hist["::1"]` fails the new tests (`r1-verifier/green-branch.txt`,
  `mutation-unit.txt`). Live, with the 26 s gap that the #72 mutation run drew written after cap1, main's harness
  fails the first caps check (cap2 waits 25.9 s and cap3 6.4 s, neither under the cap) and the branch's harness
  passes both (cap3 waits 27.7 s under cap `2/30s`, server span 30.0 s) (`r1-verifier/repro-main.txt`,
  `repro-branch.txt`). Nothing is loosened.
- **Undo.** Revert the #140 squash commit.

## #364: the PDF spike stops at the attach to the viewer's PDF content frame and asks the owner to rule (2026-12-19, #364, burn-down loop 5, r1 coder)
- **What.** The spike measured a PDF in Chrome 159's viewer on local pages (`stealth-check/www/pdflink.html` and
  `doc.pdf`, written by `stealth-check/make_pdf.py`). Its raw reads attached only to targets abx attaches to today: the
  agent's tab, and the viewer's `chrome-extension://` frame, which `abx snapshot` attaches to. Neither holds the PDF's
  text. The text sits in a third frame, the PDF content frame owned by the viewer's `<embed>`. The spike reported that
  frame and did not attach to it, as the issue rules. The follow-up asks the owner to rule on the attach and carries
  the `needs-user` label (#393).
- **Why.** The issue's decision: anything that needs a new target attach stops, and its follow-up is labelled
  `needs-user`.
- **TELLS.md unchanged.** `abx snapshot` of a PDF already attaches to the viewer's `chrome-extension://` frame, a kind
  of frame TELLS.md B13 does not name. The spike changes no abx behaviour, so the follow-up asks the owner whether B13
  should record it.
- **No integration check for the fixture.** `stealth-check/t_abx.py` gets no PDF check until the owner rules; the
  follow-up's Done-when names the checks.
- **Evidence.** `evidence/issues/364-pdf-viewer-spike/REPORT.md`, `r1-coder/run/`.
- **Undo.** Revert the #364 squash commit, and close #393.

## #364 gatekeeper: merged below the loop cap with four review nits deferred to #397 (2026-12-19, burn-down loop 5, lane A2)
- **What.** PR #394 merges after one coder round, one verifier round, a review fix wave with its verifier re-check,
  and two review rounds. Four nits stay open in follow-up #397: a load average in the report that no raw file holds
  (V1), "the text sits in a third frame" stated as measured in `REPORT.md` and the #364 entry above (R2-1), unescaped
  page text in `stealth-check/make_pdf.py` (R3), and six copies of the viewer AX and DOM dumps (R2). The fifth nit
  (R2-2, report tables missing two rounds) is fixed by regenerating the tables.
- **Why.** The merge rule holds: no verdict has a blocking finding or a failed check, a reviewer read the final
  diff, and the unit suite passes after merging `origin/main`. A nit gets no fix wave.
- **Evidence.** `evidence/issues/364-pdf-viewer-spike/gates.txt`, `spot-check.txt`, `rebased-tests.txt`,
  `r2-review/verdict.json`, `rvf1-verifier/verdict.json`.
- **Undo.** Close #397 and make the edits on a branch of their own.

## Ruling: the #17 merge with main changes four test lines (2026-12-19, burn-down loop 5, r4 verifier)
- **What.** After tests commit 8ad7668c, the branch changes test lines in two places
  (`evidence/issues/17-pacing-check/r4-verifier/tests-diff.txt`). (1) Commit 51c3d8c2 rewrites the `sample_gap` row of
  `abx/tests/CONTRACT.md` to add "at least `FLOOR_S` (1.0)". It also adds `abx/tests/test_it_check_ids.py`, which only
  adds lines. (2) The merge of `origin/main` 7d09915b (f8b91d6c) resolves `stealth-check/t_abx.py` with three changed
  lines in the pacing section. The two check calls move from `ALL_CHECKS[43]`/`[44]` to `[233]`/`[234]`, the section
  comment changes from `11b` to `11a`, and the stderr assertion changes from `"paced: waited"` to `"paced: waiting"`.
  In `abx/tests/test_pace.py` the same merge moves the branch's floor tests below main's tests with no line changed
  (19 lines removed, the same 19 added).
- **Ruling: accepted.** No check loses a condition. The CONTRACT row now states the floor that `pace.sample_gap`
  applies. The new indices point at the two pacing names this branch appends at the end of `ALL_CHECKS`, and main's
  own checks hold indices 43 and 44; `test_it_check_ids.py` fails when two call sites share one index
  (`r4-verifier/check-ids-mutation.txt`). The stderr string follows main: main's #13 moved the announcement into
  `Pacer.before`, which prints `paced: waiting {s}s` before it sleeps and only when it waits, and no `paced: waited`
  string is left in `abx/abx` at 7d09915b. Kept as it was, the assertion could never pass. The pacing checks pass at
  the branch head (`r4-verifier/integration.txt`).
- **Undo.** Revert the #17 squash commit.

## #17 gatekeeper: merged below the loop cap with six review nits deferred to #398 (2026-12-19, burn-down loop 5)
- **What.** PR #44 merges with nits V2 (check 11 says "acts"), R1 (`ts` taken before the lock), R2-2 (TELLS.md D1 row
  lacks the floor), R3 (stale "last" comment in `t_abx.py`, main has it too), R3-2 (`test_it_check_ids.py` docstring
  tells history) and R3-3 (the "Pacing floor" entry is out of date order) left open in #398. Nits R3-1 (PR body
  wording on waits) and V5-1 (footer mid-REPORT.md) are fixed in the PR body and `REPORT.md`.
- **Why.** The merge rule holds: no verdict has a blocking finding or a failed check, the r2 reviewer read the final
  diff, and the unit suite passes 919 after merging `origin/main` 68cbe694. A nit gets no fix wave.
- **Evidence.** `evidence/issues/17-pacing-check/gates.txt`, `loop5-gatekeeper/spot-check.txt`,
  `loop5-gatekeeper/rebased-tests.txt`, `loop5-gatekeeper/tests-diff-merge.txt`, `r2-review/verdict.json`.
- **Undo.** Close #398 and make the edits on a branch of their own.

## #363: the settings fixture's div switch draws its knob with a child element (2026-12-19, #363, burn-down loop 5, r1 coder)
- **What.** `stealth-check/www/settings.html` has three switches: a checkbox input with `role=switch`, a button with
  `role=switch` and `aria-checked`, and a styled `<div role=switch>`. The div draws its knob with a child `<span>`.
  A first draft drew the knob with `::after`. On that draft, `abx click` on the div switch exited 1 with
  `error: CDPError: TypeError: Cannot read properties of undefined (reading 'toLowerCase')` in 2 of 6 fresh loads,
  whenever the random click point fell on the knob. An open bug reports this error (#124): a hit on a CSS
  pseudo-element throws in `COVER_JS`.
- **Why.** The issue asks for no abx code, and its fixture names only "a styled `<div role=switch>`". A fix for the
  pseudo-element hit changes the click guard, which the workflow rates tier high, and it sits next to an open
  honeypot gap (#125). The settings checks stay gating and pass with the child-element knob.
- **Evidence.** `evidence/issues/363-settings-saved-message/r1-coder/after-knob/` (`settings-after.html`, the
  `::after` draft; `after-knob.txt`, the 6 loads).
- **Undo.** Once the pseudo-element bug (#124) is fixed, draw the knob with `.toggle::after` again
  (`after-knob/settings-after.html` has the CSS) and rerun t_abx.py.

## Ruling: the #363 merge with main changes two test lines (2026-12-19, #363, burn-down loop 5, r2 verifier)
- **What.** The branch's own commits after tests commit 25ff6544 change no test line. The merge of `origin/main`
  7b34b0c6 (62d3fe72) resolves the `ALL_CHECKS` conflict in `stealth-check/t_abx.py` by keeping both sides' entries,
  main's two pacing checks first, and changes two lines in `check_settings`: `check(ALL_CHECKS[233], …)` becomes
  `[235]` and `check(ALL_CHECKS[234], …)` becomes `[236]`. The conditions in both checks are unchanged
  (`evidence/issues/363-settings-saved-message/r2-verifier/tests-untouched.txt`). Against `origin/main`, the branch
  removes no line of `t_abx.py`.
- **Ruling: accepted.** Main's #44 reports its pacing checks as 233 and 234. Without the renumbering, two call sites
  report each of 233 and 234, and `test_it_check_ids.py` fails with `assert {233: 2, 234: 2} == {}`
  (`rf1-coder/red-check-ids.txt`). After it, 233 and 234 point at the pacing names, 235 and 236 at the settings
  names, each used once (`r2-verifier/check-ids.txt`). The unit suite passes 919 and both pairs pass in the full
  `t_abx.py` run at 503c3243 (`r2-verifier/unit.txt`, `r2-verifier/integration.txt` lines 136-137 and 175-176).
- **Undo.** Revert the #363 squash commit.

## A click point is drawn from the part of the element its containers show (2026-12-07, #181, burn-down loop 4, r1 coder)
- **What** (superseded in part by coder round c2 below: `SCROLLER_JS` and `Tab.clips` stay as on main, and the rows come from `Tab.cuts`). `CLIPS_JS` replaces `SCROLLER_JS`: for the element it lists every ancestor whose `overflow` is not
  `visible` on either axis, as its padding box less scrollbars plus whether it scrolls vertically. `Tab.clips` adds each
  frame's viewport (scrolls) and the frame's own clipping ancestors. `_shown` cuts the box on the axes no wheel can
  change, and `click_node` draws its point from what is left. Those axes are each clip's width and the height of each
  clip that does not scroll vertically. A vertical scroller's height and the page viewport keep main's path: the point
  is drawn over the full height and wheeled into view. Nothing left → `not clickable (scrolled out of its container)`,
  with no pointer input. The cover path (#174) wheels over the innermost clip that scrolls, which is what `clips[0]` was
  on main. No new CDP method.
- **Why.** Main drew the point from the unclipped box. A link cut by an ellipsis was refused 2 of 8 times in its `<li>`
  and 6 of 8 in its `<td>`, and the half-shown strip button 6 of 8, all with `covered by body` or `covered by
  LayoutTableCell "2 MB"`. A button wholly past the strip's end was refused after 54 useless wheel events. On the
  branch every target lands 8 of 8, and the wholly hidden one is refused with no wheel
  (`evidence/issues/181-clipped-click-point/r1-coder/repro-main.txt` vs `repro-branch.txt`).
- **Decisions made without the user.**
  - A vertical scroller's height does not cut the point. Main's wheel-into-view path stays exactly as it was, so a
    partly shown row in a scrolling list keeps its random point and wheel, with no new sliver clicks at a scroller's
    edge. Only what no wheel can change cuts the point.
  - Containing blocks are followed conservatively. An absolute box skips static ancestors, and a fixed box escapes
    all of them. A transformed ancestor that holds an absolute or fixed box is not treated as clipping it, so such a
    box keeps main's unclipped point. Without this rule a dropdown positioned outside an `overflow:hidden` wrapper
    would now be refused where main clicks it (t_abx.py check 140, "Escaped"/"Fixed").
  - An ancestor with no client area is skipped. That covers inline elements, `display:contents`, and SVG elements
    inside an `<svg>`, whose `clientWidth`/`clientHeight` are 0. Tailwind's `truncate` on an inline `<a>` computes
    `overflow:hidden`, which does nothing on an inline box, and would otherwise cut the box to nothing.
  - The refusal says `scrolled out of its container`, as the issue asked. A collapsed panel (height 0,
    `overflow:hidden`) gets the same words. SKILL.md tells the agent to use the box's own arrows or open the panel.
  - The Fitts width passed to the pointer path is the shown width, not the whole box's.
- **Test lines changed after the tests commit (needs the r1 verifier's ruling).** Four fakes named `page.SCROLLER_JS`,
  which no longer exists. They now name `page.CLIPS_JS`, in `test_click_guard.py:29`, `test_frames.py:106` and
  `test_sticky_click.py:49,232`, and in the dict key at `test_type.py:22`. `FakeScroller` (`test_sticky_click.py:148-149`)
  answered the old rect `[0, 300, 300, 300]` and now answers the row `[[0, 300, 300, 300, True]]`: the same pane, as one
  clip that scrolls vertically. No assertion changed. Diff: `r1-coder/tests-untouched.txt`.
- **Undo.** Revert the #181 squash commit. Only `CLIPS_JS`, `_shown`, `Tab.clips` and `Tab.click_node` change (since coder round c2 below: `CLIPS_JS`, `_shown`, `Tab.cuts` and `Tab.click_node`).
- Test-change ruling (r1 verifier, #181, 2026-12-07): **accepted**. Seven existing lines changed after tests commit
  `c6348fb`, all in fakes and none in an assertion (`r1-verifier/tests-untouched.txt`, the `---` block at its end). Six
  rename `page.SCROLLER_JS`, which the fix deletes, to `page.CLIPS_JS` in `test_click_guard.py`, `test_frames.py`,
  `test_sticky_click.py` and `test_type.py`; those fakes answer `None`, which `Tab.clips` reads as "no clipping
  ancestor", the same meaning `None` had for `SCROLLER_JS`. The seventh is `FakeScroller` (`test_sticky_click.py:149`):
  `[0, 300, 300, 300]` becomes `[[0, 300, 300, 300, True]]`, the same pane in `CLIPS_JS`'s row shape, marked as a
  vertical scroller, which is what `SCROLLER_JS` only ever returned. Each test still drives the path it was written
  for; the full suite passes at `caac480` (`r1-verifier/unit.txt`). `t_abx.py` gained lines only.
- **Fix wave rf1 (r1 verifier F1-F3, 2026-12-07).** r1 cut the height by every clip that does not scroll, so three
  layouts main clicks 3 of 3 were refused 3 of 3 `scrolled out of its container`
  (`r1-verifier/vrepro-main.txt` vs `vrepro-branch.txt`, reproduced at `c47b8ba` in
  `rf1-coder/vrepro-branch-before.txt`).
  The rows behind each refusal are in `rf1-coder/instrument-before.txt`.
  - F1 and F2: a box that clips and does not scroll, outside a vertical scroller or a frame's viewport, bounds where
    that scroller shows its content, not where the content can be wheeled to. `_shown` now cuts the height only by the
    clips inside the innermost one a wheel scrolls (rows before the first `wheel` row), and the width by every clip.
    The outer boxes stay in `Tab.clips`, so a point outside one is still wheeled toward it.
  - F3: `overflow-x:clip` leaves `overflow-y` computed `visible` (CSS Overflow 3), and the content shows below the box.
    `CLIPS_JS` now gives such an axis the extent -1e9..1e9, wider than any layout, so the row keeps the shape
    `[x, y, w, h, wheel]` the fakes and callers read and cuts nothing on that axis. A wheel row always clips both axes,
    since `overflow-y:auto|scroll` turns a `visible` x into `auto`.
  - Proof: `rf1-coder/vrepro-branch.txt` lands all five targets 3 of 3, as main does (`rf1-coder/vrepro-main.txt`).
    New unit cases (`test_clipped_click.py`, shell around a pane: as wide, and narrower) are red at `c47b8ba`
    (`rf1-coder/red.txt`). A mutant that drops the outer clips on both axes fails the narrower one
    (`rf1-coder/mutant.txt`). t_abx.py checks 142-144 cover the dropdown, the shell and the card's frame in real Chrome.
  - `stealth-check/www/clipped-frame.html` carries no probe.js. A probe inside an iframe counts the first mousedown of a
    click into the frame as unfocused input (B5), since Chrome moves focus into the frame only after that mousedown.
    Main does the same on the verifier's frame page (`rf1-coder/frame-focus-main-vs-branch.txt`), so it is not a new
    tell. The first rf1 run, with the probe in the frame, failed B5 for that reason alone
    (`rf1-coder/integration-147a09e.txt` line 146). The frame writes its trusted click and wheel count into its own
    text, and check 144 reads that with `abx text`, as `frame.html` does for #9.
  - Test lines: added only, in the tests commit of this wave. No existing test line changed.
- **Review fix wave rvf1 (r1 review RV1-1, 2026-12-07).** `CLIPS_JS` placed a clip at its rendered position
  (`getBoundingClientRect`) but gave it its layout size (`clientWidth`/`clientHeight`, before scale and zoom). A box
  scaled 2x or zoomed 2x, or a plain card on a page with `body{zoom:1.5}`, cut a wholly shown button to nothing. Main
  clicks each 3 of 3; the branch refused each 3 of 3 (`r1-review/rvrepro-main.txt` vs `rvrepro-branch.txt`,
  `rvrepro-zoom-*.txt`). Chrome's own numbers are in `rvf1-coder/measure.txt`: `offsetWidth`, `clientWidth` and
  `clientLeft` stay in layout px, the bounding rect is rendered, and their ratio is the scale (2, 2 and 1.5).
  - Fix: the client box is scaled by the box's rendered size over its layout size (`r.width / offsetWidth`, the zoom
    signal `FRAME_BOX_JS` already reads). The ratio means nothing under a rotation or skew: a scroller turned -90deg
    gives 6 and 0.17 (`measure.txt`). So a box that is rotated or skewed, or sits inside one, gives its bounding rect.
  - Decision made without the user: the reviewer proposed pushing no row for such a box. The bounding rect is used
    instead. It holds everything the box shows, so it never cuts a visible part. It also keeps the box's `wheel` flag,
    so a turned vertical scroller is still the one wheeled, as on main, whose `SCROLLER_JS` returned that same rect.
    An `<svg>` has no `offsetWidth`, and it gets its bounding rect the same way, so no NaN reaches Python.
  - Proof: on clipped.html's four new boxes (scaled, zoomed, inside a zoom:1.5 wrapper, a turned scroller) main lands
    12 of 12, the branch before this wave 0 of 12, and after it 12 of 12 (`rvf1-coder/repro-main.txt`,
    `repro-before.txt`, `repro-after.txt`). A mutant without the rotated-or-skewed fallback refuses the turned
    scroller's button 3 of 3 (`repro-mutant.txt`, `mutant.diff`). The reviewer's scripts, unchanged, land 3 of 3 on
    each target (`rvrepro-after.txt`, `rvrepro-zoom-after.txt`). On `pages/rvf1-extra.html` (an `<svg>` link in a
    zoomed wrapper, a card rotated 3deg, a scaled scroller wheeled to a button below its fold) main lands 9 of 9, the
    branch before 6 of 9 and after 9 of 9 (`extra-*.txt`). t_abx.py check 145 clicks the four buttons in real Chrome.
  - Test lines: added only (t_abx.py check 145 and clipped.html's four boxes), in tests commit 235e1b7.
  - Undo: revert ababa3f.
- **Coder round c2 (burn-down loop 5, 2026-12-19): merge of origin/main d5b01e1 and the mirrored-clip fix (R2-1 =
  RVF1V-1).** Evidence: `evidence/issues/181-clipped-click-point/c2-coder/`.
  - Merge (2f0d73d). Main now uses `SCROLLER_JS` in `WHEEL_JS` (#287) and adds a sideways wheel (`STRIP_JS`,
    `Tab.strip`, #182), so `SCROLLER_JS` stays and so does main's `Tab.clips`, which feeds the wheel path. The
    branch's rows moved to a new `Tab.cuts`, and `_shown` cuts the box before main's loop draws the point. Main's
    `_wheel_point` approves a wheel point only when `WHEEL_JS` returns the same rect it was given, and a `CLIPS_JS`
    row (padding box plus a flag) never equals `SCROLLER_JS`'s bounding rect, so handing rows to the wheel path would
    have dropped that check.
  - Decision made without the user: when every clip together shows none of the box's width and a strip scrolls
    sideways around the element, `_shown` keeps the width whole, and main's loop wheels the strip across (#182).
    Without this, main's two narrow-frame strip tests fail and a strip item past the edge is refused where main
    clicks it (`c2-coder/red-merge-strip.txt`). A width the clips show part of is still cut, so a button partly shown
    at a strip's end is pressed on that part with no wheel (`c2-coder/mirror-green.txt`, Edge 3 of 3, 0 wheels).
  - Test lines in the merge: the fakes in `test_click_guard.py`, `test_frames.py`, `test_sticky_click.py` and
    `test_type.py` are main's text again (the seven `CLIPS_JS` renames ruled in r1 are undone), since main's
    `Tab.clips` asks `SCROLLER_JS`. The nine #181 checks follow main's 237 checks: `t_abx.py` indices 137-145 became
    237-245. Both need the c2 verifier's ruling.
  - Test lines changed after the merge (f6e43c2, needs the c2 verifier's ruling): check 239 asked that Beyond, past
    the end of clipped.html's strip, be refused with no wheel. Main's #182 wheels that strip, which scrolls, to
    Beyond, and `c2-coder/mirror-main.txt` shows main clicking Beyond 3 of 3. Check 239 now asks the same refusal
    of Past end, in a new strip that clips and does not scroll (`#flat`, `overflow:hidden`). Its assertion is
    unchanged. Four existing lines changed: the two lines of the `ALL_CHECKS[239]` text, one line of the
    `check_clipped` docstring (now two) and the ref name. Every other test line in that commit is added.
  - Fix (8e5aeba): `tilted` in `CLIPS_JS` also catches a mirror (`m.a < 0`, `m.d < 0`, a negative `scale`), so a
    mirrored box, or one inside it, gives its bounding rect, as a rotated or skewed one does. Red at f6e43c2: the
    three mirrored cards on clipped.html are refused 3 of 3 (`c2-coder/mirror-red.txt`). After the fix they land 3
    of 3, as on main (`mirror-green.txt`, `mirror-main.txt`), and the reviewer's and verifier's own pages land every
    try (`rv2-mirror-fix.txt`, `vf-extra-fix.txt`). `t_abx.py` check 246 covers it in real Chrome. The fix is page
    JS, which the unit fakes stand in for, so it has no unit test.
  - Undo: revert 8e5aeba for the mirror fix; the merge is undone with the squash commit.
- Test-change ruling (r4 verifier, #181, 2026-12-19): **accepted**, both sets the c2 coder listed. Evidence:
  `evidence/issues/181-clipped-click-point/r4-verifier/tests-untouched.txt`.
  - The merge `2f0d73d`. Its remerge diff changes two kinds of test line. The four fakes in `test_click_guard.py`,
    `test_frames.py`, `test_sticky_click.py` and `test_type.py` are main's text again (`git diff origin/main HEAD` on
    them is empty). Main's `Tab.clips` asks `SCROLLER_JS`, and the branch's `CLIPS_JS` rows now come from `Tab.cuts`,
    which these fakes answer with `""` (no rows). The cut is driven by `test_clipped_click.py` instead. The #181
    checks in `t_abx.py` moved from indices 137-145 to 237-245, behind main's checks. Their texts are identical, and
    `check_clipped` differs only in those indices. Against `origin/main`, the branch's test diff adds 349 lines and
    removes none.
  - `f6e43c2` changes four lines: check 239's text (two lines), one line of the `check_clipped` docstring, and the ref
    name `Beyond` → `Past end`. The assertion is unchanged: a refusal `scrolled out of its container` with no wheel
    and no mousedown. Main's #182 wheels the scrolling strip to Beyond and clicks it, so the old target would make
    the branch refuse what main clicks. Past end sits in `#flat`, which clips and does not scroll, so nothing can
    show it. Measured at HEAD 9ab87ce: Beyond lands 3 of 3 on the branch and on main; Past end is refused 3 of 3 on
    both, the branch with 0 wheels and main with `covered by body` after 5 wheels (`r4-verifier/clipped-*.txt`);
    `t_abx.py` check 239 passes (`r4-verifier/integration.txt`).
- **Gatekeeper (burn-down loop 5, 2026-12-19): three nits deferred to #402.** The last verifier (r4) and reviewer
  (r3) pass with no blocking or should-fix finding, and the loop cap is not reached. Three nits go to follow-up #402
  with no fix wave: three ancestor walks per click step (R3-N1), a `getattr` in `test_clipped_click.py` that hides a
  rename (R3-N4), and a strip that scrolls sideways lifting the cut of a clip inside it, as on main (R4-N2). R3-N3 is
  fixed above with pointers from the r1 entry to coder round c2. Evidence: `r3-review/verdict.json`,
  `r4-verifier/verdict.json`, `evidence/issues/181-clipped-click-point/REPORT.md` (Deferred). Undo: close #402 or work
  it.
- **Test-change ruling (gatekeeper, burn-down loop 5, 2026-12-19): accepted, the conflict resolution of merge 17418e5
  (origin/main d7a31a7, #360).** Main appended three `press` checks at `ALL_CHECKS` 237-239, where the branch had
  appended its ten #181 checks. The resolution keeps main's three at 237-239, puts the #181 entries after them at
  240-249 with their text unchanged, and moves the ten `ALL_CHECKS[n]` indices in `check_clipped` up by 3. No
  assertion changed. The ruling rests on a script, since the gatekeeper made the resolution itself:
  `g5-gatekeeper/check_map.py` shows that the merged list is main's list plus the branch's added entries, and that
  each function sees the same check texts as before the merge (`check_clipped` as on the branch, `check_shortcuts` as
  on main) (`g5-gatekeeper/merge-check-map.txt`). Against origin/main the branch still adds 349 test lines and removes
  none (`g5-gatekeeper/merge-tests-diff.txt`). Not exercised: a `t_abx.py` run at the merge.

## #360: how `press` reads a character chord, and which chords it refuses (2026-12-19, #360, burn-down loop 5, r1 coder)
- **What.** (1) After Meta, Control or Alt a letter names its key: `Meta+K` sends Cmd with the K key (`key` "k"),
  and Shift comes only from `Shift+` in the chord. A lone `K` or `?` is pressed with Shift, as `type` types it. With
  Shift in the chord a key reports its shifted character: `Shift+k` sends `K`, `Shift+/` sends `?`. (2) The chord
  name that keys `human._MAC_COMMANDS` and `human._RESERVED` ends in the main key's `code` (`Meta+KeyA`), so
  `press Meta+a` sends the `selectAll` that `type --clear` sends. No row is added. (3) `_RESERVED` holds the issue's
  eight chords and nothing else: Cmd+Shift+W, Cmd+Shift+N and Cmd+1 go out. (4) A `+` with nothing after it is the
  key itself (`+`, `Meta++`). (5) Delete sends no editing command.
- **Why.** (1) The issue lists `Meta+T` and `Meta+Shift+T` as two different chords, which holds only when a letter's
  case after Meta says nothing about Shift. If a capital letter added Shift there, `Meta+W` would send Cmd+Shift+W
  and `Meta+A` Cmd+Shift+A. (2) One chord name serves both tables, and Cmd+A selects all in a Mac text field.
  (3) On a throwaway Chrome with the screen locked, raw `Input.dispatchKeyEvent` chords Cmd+T, Cmd+N, Cmd+R,
  Cmd+Shift+T, Cmd+1, Cmd+Shift+W and Cmd+W left the tab list as it was, and the page saw each keydown and keyup;
  after Cmd+R the page still showed the chord, so it had not reloaded. The refusal guards against something that did
  not happen here, so the list stays as the issue wrote it. (4) The issue asks for any one printable character, and
  splitting on every `+` cannot express `+`. (5) The issue asks for no new editing command. With the caret between
  `a` and `b` in `abc`, `press Delete` left `ac`, so Delete deletes forward in a text field without one.
- **Test change, awaiting the r1 verifier's ruling.** After tests commit 33361a38, commit c460f8c4 changes one line
  of `abx/tests/test_human.py`: the pair (`Meta+Shift+t`, `Meta+Shift+T`) in
  `test_press_letter_case_and_shift_follow_the_keyboard` becomes (`Meta+Shift+k`, `Meta+Shift+K`). Meta+Shift+T is
  one of the eight refused chords, so both sides of the first pair raised (`r1-coder/wrong-test-pair.txt`).
  `test_press_refuses_browser_shortcuts_as_a_usage_error` still covers `Meta+Shift+t` and `Meta+Shift+T`.
- **Evidence.** `evidence/issues/360-press-chords/r1-coder/chord-reach.txt` (both measurements; the script is
  `chord_reach.py` beside it), `r1-coder/green-check.txt`, `r1-coder/unit.txt`.
- **Undo.** (1) Drop the `name.lower()` step in `human.press_key_events`, so a capital letter adds Shift in every
  chord, and refuse the Shift forms of the reserved letters. (3) Add chords to `human._RESERVED`. Or revert the #360
  squash commit.

## Ruling: the #360 coder's changed line in abx/tests/test_human.py (2026-12-19, #360, burn-down loop 5, r1 verifier)
- **What.** After tests commit 33361a38, commit c460f8c4 changes one line of `abx/tests/test_human.py`: in
  `test_press_letter_case_and_shift_follow_the_keyboard` the pair (`Meta+Shift+t`, `Meta+Shift+T`) becomes
  (`Meta+Shift+k`, `Meta+Shift+K`). No other test line is removed or changed after 33361a38, and the branch has no
  merge commit (`evidence/issues/360-press-chords/r1-verifier/tests-untouched.txt`).
- **Ruling: accepted.** The issue lists Meta+Shift+T among the eight chords `press` refuses, and the same tests commit
  asserts that refusal for `Meta+Shift+t` and `Meta+Shift+T` in
  `test_press_refuses_browser_shortcuts_as_a_usage_error`. At the branch code both sides of the old pair raise
  `ValueError: … is a browser shortcut`, so the old line could not pass without breaking the refusal. The new pair
  asserts the same rule (after Meta a letter's case adds nothing; Shift in the chord gives the capital) on K, which no
  refused chord uses: both sides send Meta, Shift, `K`/KeyK with modifiers 12 (`r1-verifier/test-change-ruling.txt`).
  The refusal case keeps both spellings. The unit suite passes 987 at b8affacf (`r1-verifier/unit.txt`).
- **Undo.** Revert c460f8c4 (the test then errors on both sides of the pair).

## #360 fix wave 1: a modifier on a character with no key is refused; Option with a character stays, as a residual (2026-12-19, #360, burn-down loop 5, rf1 coder)
- **What.** (1) `human.press_key_events` raises `unknown key` when the chord has a modifier and `key_for_char`
  gives the character no key (code ""): `Meta+漢`, `Shift+漢`, `Control+😀` and `Alt+` a no-break space exit 2.
  A lone `漢` still sends what `type` sends. (2) `Alt` with a character keeps sending the key's own character as
  `key` (`Alt+a` sends `a`) and no text. TELLS C19 records that a Mac types another character with Option
  (Option+a types `å`), and that the `key` a Mac reports for Option and Cmd+Shift character chords is unmeasured (#224).
- **Why.** (1) The r1 verifier found that `Meta+漢` went out as a keydown with metaKey, code "" and keyCode 0,
  which no keyboard produces (finding RV1-2; `evidence/issues/360-press-chords/rf1-coder/repro-before.txt`).
  (2) The r1 verifier found the Option+character `key` value missing from C19 (finding RV1-1), not measured on a
  real keyboard. Refusing `Alt` with a character would contradict the issue ("one printable character, alone or
  with modifiers"; "a chord with Meta, Control or Alt sends no text") and turn three cases of tests commit
  33361a38 red (`Alt+a`, `Alt+B`, `Alt+t`; `rf1-coder/alt-character-tests.txt`), and only a verifier can rule on a
  changed test line. The C19 residual is the smaller of the two fixes the verifier proposed, and C19 records
  Option+Space the same way.
- **Evidence.** `evidence/issues/360-press-chords/rf1-coder/repro-before.txt`, `repro-after.txt`, `red.txt`,
  `unit.txt`.
- **Undo.** (1) Delete the two lines after `key_for_char` in `press_key_events`. (2) To refuse `Alt` with a
  character instead, raise `unknown key` when `"Alt" in mods` on the character branch, and have a verifier rule on
  the three test cases above.

## #360 review fix wave 1: `press` refuses a chord that repeats a modifier (2026-12-19, #360, burn-down loop 5, rvf1 coder)
- **What.** `human.press_key_events` raises `unknown key` when a chord names a modifier twice. `Meta+Meta+T`,
  `Shift+Shift+k` and `Meta+Meta+ArrowUp` exit 2 and send nothing. On `origin/main`, `Meta+Meta+ArrowUp` and
  `Shift+Shift+Tab` sent the modifier's keydown twice with no keyup between them.
- **Why.** The code review found that `Meta+Meta+T` got past `human._RESERVED` and went out as Cmd+T (finding RR1-1;
  `evidence/issues/360-press-chords/r1-review/repeated-modifier.txt`). The chord's name kept the modifiers as
  written (`Meta+Meta+KeyT`), and that name is in neither table. The reviewer proposed this one-condition fix.
- **Evidence.** `evidence/issues/360-press-chords/rvf1-coder/repro-before.txt`, `repro-after.txt`, `red.txt`,
  `unit.txt`, `old-keys-same.txt`.
- **Undo.** Drop `len(set(mods)) < len(mods) or` from the first check in `press_key_events`, and delete
  `test_cli_refuses_a_repeated_modifier`.

## #360 gatekeeper: merged with three nits deferred to #401 (2026-12-19, #360, burn-down loop 5, gatekeeper)
- **What.** PR #400 merges with three nits open: RV1-3 (after Meta an accented capital adds Shift), RR2-1
  (DESIGN-abx.md's "both tables below") and RR1-2 (the TELLS C19 status cell cites only the #169 run). Follow-up
  issue #401 holds each one's claim, evidence path and suggested fix.
- **Why.** The merge rule holds: the last verifier and the last reviewer have no blocking finding and no failed
  check, the unit suite passes after `git merge origin/main`, and `REPORT.md` proves the Done-when. Nits do not hold
  a merge, and a fix wave for three doc nits would cost another verify and review round.
- **Evidence.** `evidence/issues/360-press-chords/gates.txt`, `rebased-tests.txt`, `r2-review/verdict.json`,
  `rvf1-verifier/verdict.json`.
- **Undo.** Fix the three nits under #401.

## #358: the calendar fixture keeps its day buttons across months and marks past days aria-disabled (2026-12-19, #358, burn-down loop 5, r1 coder)
- **What.** `stealth-check/www/calendar.html` builds its 84 day buttons (two months of six weeks) once. A click on
  Next or Previous month, or on a day, rewrites their text, names and states in place. A past day is
  `aria-disabled`, and the page ignores a click on it. No day button carries the `disabled` attribute.
- **Why.** The issue's journey clicks both days by refs from one snapshot, so the first pick must leave the buttons
  in place. abx refuses a click on a `disabled` button (`not clickable (disabled)`, #277), so the page's click log
  could never show a click on a past day; a click on an `aria-disabled` one logs as `disabled:<date>`. Because Next
  rewrites the buttons, a ref from the snapshot before Next clicks the button that now shows another date, and abx
  prints `ok` (`r1-coder/old-ref-head.txt`: the ref of January 18th picked 2027-02-22, 3 of 3 fresh loads). An
  open issue (#355) describes this case for a result list. This PR does not fix it; the new SKILL.md recipe says to
  take a new snapshot after Next or Previous month.
- **Evidence.** `evidence/issues/358-popup-calendar/r1-coder/old-ref-head.txt`, `old_ref.py`, `integration.txt`.
- **Undo.** Rebuild the grids in `fill()` on a month change, keep the in-place update for a day pick, and give the
  past days the `disabled` attribute; the click-log check (251) then checks nothing about disabled days.

## #358 gatekeeper: merged with three nits deferred to #404 (2026-12-19, #358, burn-down loop 5, gatekeeper)
- **What.** PR #403 merges with three reviewer nits open: R2-358-2 (the recipe's quoted `--find` lines lose their
  indentation), R2-358-3 (check 252's text says "the past days" and its code looks at December 17th only) and R358-2
  (`page()` in `check_calendar` returns a positional list). Follow-up issue #404 holds each one's claim, evidence
  path and suggested fix.
- **Why.** The merge rule holds: the last verifier and the last reviewer have no blocking finding and no failed
  check, the unit suite passes after `git merge origin/main`, and `REPORT.md` proves the Done-when. Nits do not hold
  a merge, and R2-358-3 changes a test line, which would need its own verifier ruling.
- **Evidence.** `evidence/issues/358-popup-calendar/gates.txt`, `rebased-tests.txt`, `tests-untouched.txt`,
  `r2-review/verdict.json`, `rvf1-verifier/verdict.json`.
- **Undo.** Fix the three nits under #404.

## #362: the wizard check clicks Submit once, after its no-request check (2026-12-19, #362, burn-down loop 5, r1 coder)
- **What.** `check_wizard` in `stealth-check/t_abx.py` stops both journey runs on the review page, then reads the
  server's request log, which must hold no request for `wizard-done.html`. It then clicks Submit application once
  on the last run's review page, and the log must hold one GET for `wizard-done.html` with the reviewed values.
- **Why.** The issue's journey stops before Submit, and its proof is a request the log does not hold. A log that
  never records `wizard-done.html` would pass that check too. The one Submit click shows that the log records a
  submit from this page, with the values the review step listed.
- **Evidence.** `evidence/issues/362-wizard-journey/r1-coder/trial.txt` and `integration.txt` (check 256).
- **Undo.** Delete the snapshot and the Submit click after the two runs in `check_wizard`, and keep `held == []` as
  check 256's only condition.

## #362: SKILL.md warns against Enter in forms in steps, with no t_abx.py check for it (2026-12-19, #362, burn-down loop 5, rf1 coder)
- **What.** The **Forms in steps** pattern in `skills/browser/SKILL.md` says to click Next to go to the next step,
  never `abx press Enter`, because Enter in a field can send the whole form from an earlier step and skip the review
  page. The verifier's optional `t_abx.py` check for Enter on step 2 of `wizard.html` was not added.
- **Why.** With step 2 of `wizard.html` complete, Enter in `Tell us where` sent the form to `wizard-done.html`.
  Whether Enter sends a form depends on the page's form and Chrome; abx only presses the key, so a check would test
  the fixture and Chrome.
- **Evidence.** `evidence/issues/362-wizard-journey/r1-verifier/paths.txt` (PATH2) and `rf1-coder/repro-v1.txt`.
- **Undo.** Add a `t_abx.py` check that presses Enter in `Tell us where` on a complete step 2 of `wizard.html`
  and expects a GET for `wizard-done.html`.

## #362 gatekeeper: merged with five nits deferred to #407 (2026-12-19, #362, burn-down loop 5, gatekeeper)
- **What.** PR #405 merges with five reviewer nits open: R2-1 (check 257 accepts the email error in one snapshot
  layout only), R2-2 (a second identical Submit in the same Chrome is missing from the request log), R2-3 (`sent()`
  greps the request log's raw JSON), R2-4 (SKILL.md states one page's error layout as a rule) and R2-5 (check 255
  does not show that State depends on United States). Follow-up issue #407 holds each one's claim, evidence path and
  suggested fix.
- **Why.** The merge rule holds: the last verifier and the last reviewer have no blocking finding and no failed
  check, the unit suite passes after `git merge origin/main`, and `REPORT.md` proves the Done-when. Nits do not hold
  a merge, and R2-1, R2-3 and R2-5 change test lines, which would need their own verifier ruling.
- **Evidence.** `evidence/issues/362-wizard-journey/gates.txt`, `rebased-tests.txt`, `tests-untouched.txt`,
  `r2-review/verdict.json`, `rvf1-verifier/verdict.json`.
- **Undo.** Fix the five nits under #407.

## #312: `type` refuses a date or time field whose page hides every part (2026-12-20, #312, burn-down loop 5, r1 coder)
- **What.** When `STYLE_JS` calls every `role=spinbutton` part of a shown date or time `<input>` hidden, `type`
  exits 1 with `cannot type into <ref> (date or time field shows no part)` before any mouse or key input. Two cases
  keep main's path. A field the page hides as a whole still gets the click's `not clickable (hidden)`
  (`test_hidden_date_field_is_refused_as_hidden`). A field whose user-agent tree lists no part keeps the click on its
  box (`test_date_field_with_no_part_is_pressed_in_its_box_then_typed`, #283).
- **Why.** On main, `Tab.first_part` fell back to the input, the click on its box focused no part, and the keys
  changed nothing while abx printed `ok`. That held for `::-webkit-datetime-edit` with `display:none` and with
  `visibility:hidden`, and for Month, Day and Year each with `display:none`, 3 of 3 runs each. The issue also offered
  a check after typing that the value changed. That check would fail when the typed date equals the one the field
  holds, and the month and datetime-local fix (#311, PR #406) adds a read-back of its own. The refusal sends no
  input at all.
- **Changed behaviour.** With `::-webkit-datetime-edit{opacity:0}`, the transparent parts still take a click. Main's
  click on the box set the typed date in 1 of 3 runs and `162029-01-02` in 2 of 3, printing `ok` each time. The
  branch refuses that field too: `STYLE_JS` calls a part at opacity 0.1 or less hidden, as `click` does for any
  element.
- **Not a tell.** No new CDP method and no page script. The refusal reads the `DATE_FIELD_JS`, `DOM.describeNode`
  and `STYLE_JS` answers that `type` already gets on a date field (#283). When every part is hidden, it adds one
  `STYLE_JS` call on the field itself in the abx isolated world.
- **Evidence.** `evidence/issues/312-date-field-no-part/r1-coder/repro/main-vs-branch.txt` (summary of
  `repro-main.txt` and `repro-branch.txt`: Noedit date, Noedit time, Noparts date, Unseen date, Clear date, Gone date
  and Shown date rows) and `r1-coder/red-hidden-field.txt`.
- **Undo.** Revert the #312 squash commit.

## #312: r1 verifier rules the two test_type.py docstring lines changed after the tests commit (2026-12-20, burn-down loop 5, lane A)
- **What.** After tests commit `d9a47551`, `abx/tests/test_type.py` changes two lines: commit `24d7486d` rewrites the
  docstring of `test_hidden_date_field_is_refused_as_hidden`, a case that `82d1f02b` added after the tests commit.
  `stealth-check/t_abx.py` changes by none, and the branch has no merge commits. Against the tests commit the diff
  adds 11 lines and removes none (`evidence/issues/312-date-field-no-part/r1-verifier/tests-untouched.txt`). Accepted.
- **Why.** Only the docstring changes: "inside a box 0 px tall" becomes "0 px tall", and it now names its evidence.
  `STYLE_JS` reads the field's own box, so a field inside a 0 px tall box is not hidden by it, and the new wording
  matches the code. The case's setup and its two asserts are unchanged, and it passes at HEAD
  (`r1-verifier/unit.txt`).
- **Undo.** Revert the #312 squash commit.

## #336: a new tab whose page has not arrived is still loading, not about:blank (2026-12-20, #336, burn-down loop 5, r1 coder)
- **What.** When a page reads as about:blank, `Tab.location` reads the tab's history entry, as it already did for
  Chrome's error page, and gives that entry's URL. A new tab whose first page has not arrived has an entry with no
  URL, so its url is "". The act then prints `url=? (page still loading; run snapshot)`. The `new tab:` line, and the
  `closed tab:` line of `back`, fall back to the URL Chrome listed the tab at when abx adopted it, which is the URL
  the tab is loading. Chrome lists a tab a page script opened at "" from the start, so there both lines print `?`, as
  `url=?` does (fix wave rf1; in round r1 both lines named no URL). `snapshot` and `text` exit 1 when the url is "", with
  `error: the page is still loading, or the link that opened this tab led to no page — run abx snapshot in a moment;
  abx back closes a tab a link opened`.
- **Why.** Chrome answers reads in a new tab's empty first document at once. It holds them only in a tab whose page
  has committed (#235). On main, a click on a target=_blank link to a page its site sent after 20 s printed
  `new tab: about:blank` and `url=about:blank title=`, and the next snapshot printed `about:blank · `. abx's own fresh
  window, and a popup its opener wrote into, have the history entry about:blank, so they read as before.
- **Changed behaviour.** A new tab whose link answers 204 No Content never commits a page, and Chrome keeps the same
  empty document and history entry there, so abx cannot tell it from a tab whose page is on its way. `snapshot` and
  `text` there give the error above, which names both and says `abx back` closes the tab; main said about:blank, and
  round r1 said only that the site had not answered yet. `snapshot` and `text` give that error whenever the page's url
  stays unreadable for 5 s. For `text` that includes a page Chrome holds for a pending navigation (#235), where main
  printed `ok` and no text. `snapshot` exits 1 there from its AX read, with the #235 message.
- **Not a tell.** No new CDP method. `Page.getNavigationHistory` is on the allowlist, and Chrome answers it at once
  even while it holds the page's calls (`evidence/issues/235-slow-page-not-hung/r1-coder/repro/spike_calls.txt`, G).
  abx now also sends it when a page reads as about:blank.
- **Test files.** Two existing test files gained lines and lost none. The fake tab in `test_open_url.py` answers
  `Page.getNavigationHistory`, which the fix sends for `open about:blank`; that fake accepted only evals before.
  `test_slow_page.py` has a new case for `text` on a held page. Added lines need no ruling.
- **Evidence.** `evidence/issues/336-newtab-about-blank/r1-coder/repro/main-vs-branch.txt` (summary of
  `probe-main-pending.txt`, `probe-main-edges.txt` and `probe-branch.txt`), `r1-coder/red.txt`,
  `r1-coder/red-text-held.txt`, and for the script-opened tab and the 204 tab `r1-verifier/repro/vprobe-branch.txt`
  and `rf1-coder/red.txt`.
- **Undo.** Revert the #336 squash commit.

## Ruling: #336 moved one assert out of an existing test_slow_page.py case (2026-12-20, #336, burn-down loop 5, r2 verifier)
- **What.** After tests commit `910c3b66`, `abx/tests` and `stealth-check/t_abx.py` gain 103 lines and lose none, and
  the branch has no merge commits. Commit `ec531b80` (r1) inserted `test_text_of_a_page_still_on_its_way_says_it_is_still_loading`
  above the last line of `test_a_call_still_held_at_its_timeout_says_the_page_is_still_loading`, so that line,
  `assert "not responding" not in out[0]`, now ends the new `text` case and no longer checks `snapshot`. The diff
  shows only added lines, but the older case lost an assert
  (`evidence/issues/336-newtab-about-blank/r2-verifier/tests-untouched.txt`). Accepted.
- **Why.** The older case still asserts exit 1 and that the error starts with `error: the page is still loading`.
  The message it guarded against starts `error: page not responding`, so the remaining assert already rules it out.
  Both cases pass at `37c6978d` (`r2-verifier/unit.txt`). Putting the line back in the older case adds one line and
  needs no ruling; the r2 verifier proposed it as a follow-up.
- **Undo.** Revert the #336 squash commit.

## #336: open nits go to a follow-up issue at the merge (2026-12-20, #336, burn-down loop 5, gatekeeper)
- **What.** PR #414 merges with six nits open and no blocking or should-fix finding: the moved `not responding`
  assert in `test_slow_page.py` (r2 verifier), the two messages for one held page (R2-1), the slow-download note in
  SKILL.md (V3), and the review nits RV1 to RV3. The follow-up issue (#416) lists each with its claim, evidence path
  and suggested fix. The review nit on stale report tables (RV4) is fixed: the gatekeeper regenerated `REPORT.md`.
- **Why.** The loop cap was not reached, and the merge rule sends only should-fix findings to a fix wave. A wave for
  nits alone would rerun the verifier and reviewer rounds for wording and docstrings.
- **Evidence.** `evidence/issues/336-newtab-about-blank/r1-gatekeeper/gates.txt`, `r2-verifier/verdict.json`,
  `r1-review/verdict.json`.
- **Undo.** Fix the items in the follow-up issue (#416).

## #359: the shop check clicks Add to cart once, after its no-request check (2026-12-19, #359, burn-down loop 5, r1 coder)
- **What.** `check_shop` in `stealth-check/t_abx.py` stops both journey runs on `shop/product.html?id=37`, then reads
  the server's request log, which must hold no request for `shop/cart.html`. It then picks Size 10 and clicks Add to
  cart once on the last run's product page, and the log must hold one GET,
  `/shop/cart.html?product=37&size=10`.
- **Why.** The issue's journey stops before Add to cart, and its proof is a request the log does not hold. A log
  that never records `shop/cart.html` would pass that check too. The one click shows that the log records an add
  from this page. The same reasoning made `check_wizard` click Submit once (#362).
- **Evidence.** `evidence/issues/359-shop-journey/r1-coder/trial.txt` (check 259) and `mutation.txt` (a product page
  that sends the GET on load fails check 259).
- **Undo.** Delete the snapshot, the Size select and the Add to cart click after the two runs in `check_shop`, and
  keep `held == []` as check 259's only condition.

## #359: the shop check types the maximum price with `--clear` (2026-12-20, #359, burn-down loop 5, rf1 coder)
- **What.** `check_shop` in `stealth-check/t_abx.py` types 150 into the Maximum price field with `--clear`. No abx
  code changes.
- **Why.** abx's `type` clicks the field at a point from 20 to 80 percent of its width. On the shop's Maximum price
  field, an `<input type=number>` 64 px wide, that point can land on the spin-up arrow, which steps the empty field to
  1 before any key. `type` then appends 150 and prints `ok`, so the field reads 1150 and check 258 fails (finding V1,
  filed as #412). With `--clear`, abx selects all and deletes after the click, so the field reads 150 after the same
  step. The issue rules abx code out of scope, and #412 tracks the abx fix.
- **Evidence.** `evidence/issues/359-shop-journey/rf1-coder/repro-spinner.txt`: with the click forced onto the up
  arrow, `type 150` leaves 1150 in 2 of 2 loads and `type 150 --clear` leaves 150 in 2 of 2. `forced-shop.txt`:
  `check_shop` with the same forced click fails check 258 at the r1 head and passes checks 258 to 261 with the fix.
- **Cost.** The shop journey no longer meets the #412 defect. #412 asks for its own t_abx.py check.
- **Test-file change.** The fix changes 1 line of `stealth-check/t_abx.py` after the tests commit. It needs a
  verifier's ruling.
- **Undo.** Drop `"--clear"` from that line once the #412 fix is on main.

## Ruling: the #359 rf1 coder's changed line in stealth-check/t_abx.py (2026-12-20, #359, burn-down loop 5, r2 verifier)
- **What.** After tests commit cab03eb7, commit caf4b711 changes one line of `check_shop` in `stealth-check/t_abx.py`:
  the `type` of 150 into Maximum price gains `--clear`. No other test line is removed or changed after cab03eb7,
  nothing under `abx/tests` changes, and the branch has no merge commit
  (`evidence/issues/359-shop-journey/r2-verifier/tests-changed.txt`).
- **Ruling: accepted.** The changed line keeps every assertion of checks 258 to 261: the same 19 commands, the same
  counts, the same end URL, the same request-log and actions.jsonl conditions. It drops the journey's exposure to
  #412, an abx defect in `type` that this issue keeps out of scope and that #412 tracks with its own check. `--clear`
  runs after the click and before the keys (`abx/abx/cli.py` `cmd_type`), so a spin-button step at the click is
  removed before 150 is typed. With type's click forced onto the spin-up arrow in both journey runs, the page records
  a change to 1 at the click and then 150, and checks 258 to 261 pass at 183fcb43
  (`r2-verifier/forced-shop-head.txt`). The same forced click on the r1 head, without `--clear`, records 1150 and
  fails check 258 (`r2-verifier/forced-shop-r1head.txt`).
- **Undo.** Drop `"--clear"` from that line once the #412 fix is on main.

## #359: the merge of main moves the shop checks to 261 to 264 (2026-12-20, #359, burn-down loop 5, rvf1 coder)
- **What.** Main at `2f200b32` appends three labels to `ALL_CHECKS` at 258 to 260: the hidden date field check (#312)
  and the two new-tab checks (#336). The branch appended its four shop labels at the same place, so the merge of
  `origin/main` conflicts there. The resolution keeps main's three labels first and the shop's four after them, and
  moves the four `check(ALL_CHECKS[...])` calls in `check_shop` from 258 to 261 to 261 to 264. The three shop entries
  above and the evidence of earlier rounds use the old numbers.
- **Why.** Left at 258 to 261, three shop results would print under the labels of the hidden date field check and the
  two new-tab checks, and three shop labels would get no result (finding RV1 in
  `evidence/issues/359-shop-journey/r1-review/verdict.json`).
- **Evidence.** `evidence/issues/359-shop-journey/rvf1-coder/resolve.py` does the resolution, and
  `rvf1-coder/tests-changed.txt` holds the merge commit's remerge diff.
- **Test-file change.** The merge commit changes 4 lines of `stealth-check/t_abx.py`, the four indices in
  `check_shop`. They need a verifier's ruling.
- **Undo.** Revert the #359 squash commit.

## Ruling: the #359 merge commit's four changed lines in stealth-check/t_abx.py (2026-12-20, #359, burn-down loop 5, rvf1 verifier)
- **What.** The merge of `origin/main` at `2f200b32` (merge commit `ea00e946`) changes four lines of `check_shop` in
  `stealth-check/t_abx.py`: the indices of its `check(ALL_CHECKS[...])` calls move from 258 to 261 to 261 to 264. The
  resolution of `ALL_CHECKS` keeps main's three labels at 258 to 260 and the four shop labels after them, with no
  label text changed. The branch's own commits change no other test line after the `--clear` line ruled above, and
  nothing under `abx/tests` changes. Against main, the branch adds 91 lines to `t_abx.py` and removes none
  (`evidence/issues/359-shop-journey/rvf1-verifier/tests-changed.txt`).
- **Ruling: accepted.** The four lines change only which label each shop result prints under. Each check keeps its
  condition, its detail and its tag. In a full run at `cebdee91`, each label from 258 to 264 gets one result line
  under its own check's tag (258 #312, 259 and 260 #336, 261 to 264 #359), all 265 labels report, and no
  `not reported` FAIL appears (`rvf1-verifier/labels.txt`, `rvf1-verifier/integration.txt` lines 199 to 202).
- **Undo.** Revert the #359 squash commit.

## #359: the gatekeeper fixes the stale report text itself (2026-12-20, #359, burn-down loop 5, r1 gatekeeper)
- **What.** The r2 review's should-fix (RV2-1) and the rvf1 verifier's nit (RVF1-N1) say `REPORT.md` and the PR body
  still call the merge's four index lines unruled and cite an older integration run. The gatekeeper rewrote those
  lines in `REPORT.md` and the PR body, without a coder round.
- **Why.** Both findings name only the report and the PR text, and the gatekeeper writes both. No code or test line
  changes.
- **Evidence.** `evidence/issues/359-shop-journey/REPORT.md`, `r1-gatekeeper/spot-check.txt`,
  `r1-gatekeeper/tests-changed.txt`.
- **Undo.** Edit `REPORT.md` and the PR body.

## #334: `back` goes on in a tab still loading or crashed, to the entry before the one Chrome marks current (2026-12-20, #334, burn-down loop 5, r1 coder)
- **What.** `Run.act` lets `back` go on when it cannot read or ready the tab, as it already let `open`: in a tab
  Chrome holds for a pending navigation (`Loading`, #235) and in a crashed tab (`Crashed`, #289). `back` readies the
  tab right after `Page.navigateToHistoryEntry`, as `open` does after `Page.navigate`. Every other act still exits 1
  there: each needs the page.
- **Decided without the user: where `back` goes while a navigation is pending.** `back` keeps its rule and goes to
  the entry before `Page.getNavigationHistory`'s `currentIndex`. A page a link click or a typed navigation is loading
  gets no entry until it commits, and `currentIndex` stays on the page the tab shows, so `back` lands on the page
  before that one. During a pending back, `currentIndex` is the entry that back goes to, so the next `back` lands one
  before it (`evidence/issues/334-back-while-loading/r1-coder/repro/spike_back.txt`, cases L, T and H). The issue
  says Chrome's GoBack during a pending new navigation goes back from the last committed entry, which is the same
  entry. Staying on the page the tab shows would need another call, such as `Page.stopLoading`, which is off the
  allowlist. The `url=` line names the page `back` lands on, and SKILL.md says where it goes.
- **Why.** In both tabs Chrome answers `Page.getNavigationHistory`, `Page.navigateToHistoryEntry` and the
  `Emulation.setFocusEmulationEnabled` sent right after it within 0.04 s, and the page `back` lands on reads
  `document.hidden` false and a 1200 px `outerWidth` (`spike_back.txt`, cases L, T, H and K). On main, `back` there
  exited 1 without navigating once its first calls timed out: after 30.3 s (two held calls) in a loading tab, after
  15.2 s (one) in a crashed one (`r1-coder/main-vs-branch.txt`).
- **Not a tell.** No new CDP method. `back` sends the history calls it sends in any tab, and `ready_tab`'s two calls
  after the navigation, which `open` already sends in these tabs.
- **Cost kept.** In a loading tab `back` still makes the act's two held calls before it navigates: 31.3 s in the
  repro. `open` takes 31.4 s there (`evidence/issues/235-slow-page-not-hung/r1-coder/main-vs-branch.txt`, run 3).
  The open issue about that wait (#335) covers both.
- **Test files.** `abx/tests/test_slow_page.py`, `abx/tests/test_hung_page.py` and `stealth-check/t_abx.py` gain
  lines and lose none (`r1-coder/tests-diff.txt`). Added lines need no ruling.
- **Evidence.** `evidence/issues/334-back-while-loading/r1-coder/repro/spike_back.txt`, `r1-coder/main-vs-branch.txt`
  (from `repro/repro-{main,branch}.jsonl`), `r1-coder/red.txt`, `r1-coder/mutation-ready.txt`.
- **Fix wave 1: a page restored after `back` from such a tab keeps the site's backoff streak (V334-1).** `act` cannot
  read the document it leaves there, so `check_status` had nothing to order the landing page against and counted a
  back/forward cache restore as the site's 200: the streak ended with no request sent
  (`r1-verifier/main-vs-branch.txt`, ## streak; `rf1-coder/main-vs-branch.txt`). Now, when `open` or `back` went on
  in such a tab (`Run.unready`), the page's own clock alone decides: a page that began before the command was
  restored. A page `open` or `back` fetches begins during the act, so it still counts.
- **Decided without the user: the restore test keys on `unready`.** The verifier proposed keying it on the missing
  document (`doc_before is None`). From the code (not reproduced), any act also reaches that state when its first
  read times out while the tab's slow navigation is pending and that navigation commits before `ready_tab`'s call:
  the act goes on, and the late page counts as the site's answer today. Keyed on `unready`, that path stays as it
  is. To undo, key `check_status`'s restore test on `doc_before is None`.
- **Test files, fix wave 1.** `abx/tests/test_hung_page.py` gains lines and loses none
  (`rf1-coder/tests-diff.txt`).
- **Undo.** Revert the #334 squash commit.

## Ruling: the #334 merge commit's changed line in stealth-check/t_abx.py (2026-12-20, #334, burn-down loop 5, r1 gatekeeper)
- **What.** Main at `401d9d0d` appends the four shop labels (#359) to `ALL_CHECKS` at 261 to 264, where the branch
  appended its back-while-loading label. The merge of `origin/main` conflicts there and in this file. The resolution
  keeps main's four labels first and the branch's label after them, keeps both sets of `DECISIONS.md` entries, and
  moves the one `check(ALL_CHECKS[...])` call of the back-while-loading check from 261 to 265. No label text changes,
  and nothing under `abx/tests` changes.
- **Ruling: accepted.** The line changes only which label the back-while-loading result prints under. The check keeps
  its condition, its detail and its tag. After the merge, `ALL_CHECKS` holds 266 labels with no duplicate, 261 to
  264 are the shop labels that `check_shop` reports, and 265 is the back-while-loading label
  (`evidence/issues/334-back-while-loading/r1-gatekeeper/labels.txt`, `tests-changed.txt`). A wrong index would
  print a `not reported` FAIL for the unreported label (`fail_unreported`, #270). The integration run was not
  repeated after the merge.
- **Undo.** Revert the #334 squash commit.

## #228: `type` refuses when the click puts the caret in a mention chip (2026-12-20, #228, burn-down loop 5, r1 coder)
- **What.** `FOCUS_JS` reads the caret of a focused editor (contenteditable) from the editor's own root. When the caret
  sits in a `contenteditable=false` part, such as a mention chip, it returns `a part of the field that takes no text`,
  and `type` exits 1 `nothing typed (focus is on a part of the field that takes no text)` before any key, as it does
  when the click leaves focus on `<body>`.
- **Why.** On the issue's Chip field, main's `type` printed `ok` with the field unchanged in 3 of 10 runs. In each of
  the 3, the press landed on the chip and Chrome put the caret inside the chip's text. `Meta+ArrowDown` left it there,
  and the keys reached the editor with no `input` event. In the other 7 runs the caret sat in `Hi there ` after the
  press, and the text landed at the end (`evidence/issues/228-chip-type-drop/r1-coder/main-vs-branch.txt`).
- **Decided without the user: check the caret before the keys, and keep no text compare after them.** The issue
  suggests comparing the field's text before and after typing. The reproduction shows one cause, the caret inside the
  chip, and abx can read it before any key, so a refusal sends the page no key. A compare after typing would first
  send the keys into the chip. A page that drops text for another reason, such as a cancelled `beforeinput` or a full
  field, is outside this change. To undo, revert the #228 squash commit.
  > Superseded in rf1: the keys go out, and `type` refuses after them when the editor's text did not change. See
  > "#228 rf1 coder" below.
- **Decided without the user: no second click.** `type` does not click again elsewhere in the field. The error names
  the case, and SKILL.md says to run the same `type` again, because each click lands at a new random point in the
  field. In the branch's 10 runs on the Chip field, 6 typed and 4 refused. On chip.html's Reply field, whose chip
  spans the whole band a click lands in, every run refuses.
- **Shadow roots.** The document reports a caret inside an open shadow root as the host's position (`body@9` in
  `r1-coder/repro/spike-main.jsonl`), so `FOCUS_JS` asks the editor's root node, the document or the shadow root.
- **Not a tell.** No new CDP method and no new input. `FOCUS_JS` already ran in the isolated world after the click; it
  now also reads the selection there. The change only withholds keys.
- **Test files.** The tests commit adds `stealth-check/www/chip.html` and three checks (266 to 268) to
  `stealth-check/t_abx.py`. It changes and removes no test line, and the fix commit touches no test file
  (`r1-coder/tests-diff.txt`). Added lines need no ruling.
- **Evidence.** `r1-coder/repro/` (the reproduction and the shadow-root spike), `r1-coder/red.txt`,
  `r1-coder/green-checks.txt`, `r1-coder/main-vs-branch.txt`, `r1-coder/integration.txt`.

## #228 rf1 coder: send the keys into a chip, and refuse after them when the text did not change (2026-12-20, #228, burn-down loop 5, rf1 coder)
- **What.** `FOCUS_JS` is main's again. After the end chord (or the clear), `type` asks `CHIP_CARET_JS` for the focused
  editor's text when its caret sits in a `contenteditable=false` part, such as a mention chip. The keys then go out as
  on main. When the caret sat in such a part and the editor's text reads the same after the last key, `type` exits 1
  `nothing typed (focus is on a part of the field that takes no text)`. Otherwise it prints `ok` as main does.
- **Why.** The r1 verifier's keyins editor inserts each printable key itself from keydown (V228-1,
  `evidence/issues/228-chip-type-drop/r1-verifier/tally.txt`). With the caret in its chip, main typed ` yo` in 10 of
  10 loads, and r1's check before the keys refused in 10 of 10 with no key sent. The reproduction at r1's head repeats
  it: main 3 of 3 typed, the branch 3 of 3 refused (`rf1-coder/repro/`). Only the editor's text after the keys tells
  that page from chip.html's Reply, where Chrome inserts nothing.
- **Decided without the user: the compare runs only with the caret in such a part.** The issue suggests comparing the
  text after typing into any contenteditable. Elsewhere, `type` behaves as on main, so an editor that renders typed
  text late is never refused. A page that drops the text with the caret in editable text, such as a cancelled
  `beforeinput`, still prints `ok`, as on main.
- **Cost.** A refused `type` now sends its keys into the chip, as main did. The page sees them, and the text does not
  change.
- **SKILL.md (V228-2).** After this error, run the same `type` once more. A second refusal means stop and report it:
  on an editor whose chip covers the band a click lands in, every `type` refuses (r1 verifier: Mid, Lead and Clear 5
  of 5; integration check 266, Reply and Shadow reply 3 of 3).
- **Not a tell.** No new CDP method and no new input. `CHIP_CARET_JS` runs in the isolated world `type` already uses,
  before the first key and after the last.
- **Test files, for the r2 verifier's ruling.** The rf1 tests commit adds check 269 (Keys, a field on chip.html that
  inserts keys from keydown), its fixture lines and two unit tests in `abx/tests/test_type.py`, plus one added line in
  that file's `FakeCDP` (`CHIP_CARET_JS` answers None). A later commit adds two lines to `abx/tests/test_frames.py`'s
  `FakeChrome`, which answers None to `CHIP_CARET_JS` as it does to `SCROLLER_JS`. Without them, the fake's `""` read
  as an empty editor with the caret in a chip, and `type` on a frame ref refused
  (`rf1-coder/unit-a19ad823-frames-fake-failed.txt`). It changes five lines of `stealth-check/t_abx.py`: the
  `ALL_CHECKS[266]` text (`the page sees no key` → `the page sees the keys`), two lines of the `ALL_CHECKS[268]` text
  (`with no key and the field unchanged` → `once the page has seen the keys, with the field unchanged`), and the two
  assertions that expected no key on a refusal (`""` → `" thanks"` in check 266, `""` → `" yo"` in check 268). Each
  still requires exit 1, the same error line and the field unchanged.
- **Evidence.** `rf1-coder/repro/` (V228-1 and V228-2 at r1's head), `rf1-coder/red/` (the new tests at r1's code:
  two unit cases failed with `DID NOT RAISE`; checks 266, 268 and 269 failed), `rf1-coder/green/`,
  `rf1-coder/unit.txt`, `rf1-coder/integration.txt`, `rf1-coder/hunt/` (main vs branch on the r1 verifier's hunt
  page), `rf1-coder/tests-diff.txt`.
- **Undo.** Revert the #228 squash commit.

## Ruling: the #228 rf1 coder's five changed lines in stealth-check/t_abx.py (2026-12-20, #228, burn-down loop 5, r2 verifier)
- **What.** After tests commit `9d3947b0`, the rf1 tests commit `952ec866` changes five lines of
  `stealth-check/t_abx.py`: the `ALL_CHECKS[266]` text (`the page sees no key` → `the page sees the keys`), two lines
  of the `ALL_CHECKS[268]` text (`with no key and the field unchanged` → `once the page has seen the keys, with the
  field unchanged`), and the two assertions that expected no key on a refusal (`""` → `" thanks"` in check 266, `""`
  → `" yo"` in check 268). Every other test change after `9d3947b0` adds lines only: check 269 and its Keys field,
  two unit tests and one `FakeCDP` line in `abx/tests/test_type.py`, two `FakeChrome` lines in
  `abx/tests/test_frames.py` (`14b4cbf1`). The branch has no merge commit
  (`evidence/issues/228-chip-type-drop/r2-verifier/tests-diff.txt`).
- **Ruling: accepted.** The lines follow the fix V228-1 asked for: on main the keys go out when the caret sits in a
  chip, and an editor that inserts them itself takes them (keyins 10 of 10 on main and on the branch,
  `r2-verifier/tally.txt`), so a refusal can only be judged after the keys. Each changed assertion is still an exact
  match: exit 1, the same error line, the keys the page saw equal to the typed text, and the field unchanged. A
  refusal with no key, or with only some keys, now fails the check. "No key on a refusal" was r1's own design, not
  main's behaviour and not the issue's ask (the issue asks for an error instead of `ok` when the text did not land).
  INTENT.md's Done-when still says "sends no key"; DECISIONS.md "#228 rf1 coder" supersedes that line.
- **Undo.** Revert the #228 squash commit.

## #228 gatekeeper: merge with two review nits open, follow-up #420 (2026-12-20, #228, burn-down loop 5, gatekeeper)
- **What.** PR #419 merges with the r2 review's two nits open. R2-228-1 (rename `stuck` in `cmd_type` to
  `chip_text`) is carried in #420. R2-228-2 is closed by a superseded note in `INTENT.md` and a `REPORT.md` whose
  tables cover every round.
- **Why.** The last verifier (rvf1) and last reviewer (r2) gates pass with no blocking or should-fix finding, and the
  merge rule holds (`evidence/issues/228-chip-type-drop/gates.txt`, `rebased-tests.txt`). V228-2's remaining case, an
  editor whose chip covers the band a click lands in, refuses every run; fixing it changes where the click lands, so
  it goes to #420 with a design note.
- **Undo.** Revert the #228 squash commit; close #420.

## #356: the autocomplete journey's commands and the datalist advice (2026-12-20, #356, burn-down loop 5, r1 coder)
- **What.** `stealth-check/www/autocomplete.html` has three airport fields: an ARIA 1.2 combobox whose listbox sits in
  a portal at the end of `<body>`, a react-select style combobox whose options have no role, and an `<input list>`
  with a `<datalist>`. The click journeys on the first two run the issue's commands: plain `type`, `wait --text "San
  Francisco"`, `snapshot`, `click`. The keyboard journey types with `--settle`, the flag that the settle-after-type
  issue (#345) shipped in 3ca93db0, and takes its snapshot at once. SKILL.md's recipe gives both: `type --settle`
  and `snapshot` first, then `wait --text` when the suggestion is not listed yet. For a `<datalist>` field, SKILL.md
  says to type the full value with `--clear`.
- **Why.** The settle-after-type change landed as a flag, so plain `type` still returns at its last key, and this
  issue's Done-when names plain `type` and `wait --text`. One journey per form proves each line of the recipe. On the
  datalist field, the snapshot after `type San F --settle` listed no suggestion in 3 of 3 loads, so an agent has no
  ref to pick.
- **Evidence.** `evidence/issues/356-autocomplete-journey/r1-coder/integration.txt` (checks 265 to 268) and
  `r1-coder/spike.txt`.
- **Undo.** Revert the #356 squash commit.

## Ruling: the #356 merge commit's four changed lines in stealth-check/t_abx.py (2026-12-20, #356, burn-down loop 5, rvf1 verifier)
- **What.** The merge of `origin/main` at `af9ed17a` (merge commit `9d616906`) changes four lines of
  `check_autocomplete` in `stealth-check/t_abx.py`: the indices of its `check(ALL_CHECKS[...])` calls move from 265 to
  268 to 266 to 269. The resolution of `ALL_CHECKS` keeps main's back-while-loading label at 265 and the four
  autocomplete labels after it, with no label text changed. The branch's own commits change no test line after the
  tests commit `279d5de5`, and nothing under `abx/tests` changes. Against main, the branch adds 108 lines to
  `t_abx.py` and removes none (`evidence/issues/356-autocomplete-journey/rvf1-verifier/remerge-diff.txt`,
  `tests-untouched.txt`, `branch-vs-main.txt`).
- **Ruling: accepted.** The four lines change only which label each autocomplete result prints under. Each check
  keeps its condition, its detail and its tag. `ALL_CHECKS` holds 270 labels with no duplicate, and each literal index
  from 258 to 269 is called once, under a tag naming the label's issue (`rvf1-verifier/labels.txt`). In a full run at
  `d17af104`, each label from 258 to 269 gets one result line under its own check's tag (265 #334, 266 to 269 #356),
  all 270 labels report, and no FAIL appears (`rvf1-verifier/labels-run.txt`, `rvf1-verifier/integration.txt` lines
  203 to 206 and 232).
- **Undo.** Revert the #356 squash commit.

## Deferral: the #356 nits go to follow-up issue #421 (2026-12-20, #356, burn-down loop 5, gatekeeper)
- **What.** PR #418 merges with four nits open: the read-back that passes a typed full name once the list closes on
  blur (V356-4), the long suggestion-box bullet in SKILL.md (R2-356-2), the keyboard check that does not assert the
  list closed (R2-356-3), and no check for a dropdown that opens on a click (C356-1). Issue #421 lists each with its
  evidence path and suggested fix.
- **Why.** The last verifier and the last reviewer pass with nits only, and the merge rule sends only `should-fix`
  findings to a fix wave (`evidence/issues/356-autocomplete-journey/gatekeeper/gates.txt`, `REPORT.md` "Deferred").
- **Undo.** Work #421, or reopen #356.

## Ruling: the #356 second merge commit's four changed lines in stealth-check/t_abx.py (2026-12-20, #356, burn-down loop 5, gatekeeper)
- **What.** Main moved to `cb1bcdd0` (#228) after the reviewer's round, and the merge of `origin/main` (merge commit
  `baaffb0a`) conflicts in `ALL_CHECKS` and `DECISIONS.md`. The resolution keeps main's four chip labels at 266 to 269
  and the four autocomplete labels after them, with no label text changed, and moves the four
  `check(ALL_CHECKS[...])` calls of `check_autocomplete` from 266-269 to 270-273. Nothing under `abx/tests` changes
  (`evidence/issues/356-autocomplete-journey/gatekeeper/remerge-diff.txt`).
- **Ruling: accepted.** The four lines change only which label each autocomplete result prints under. Each check
  keeps its condition, its detail and its tag. `ALL_CHECKS` holds 274 labels with no duplicate, and each literal index
  from 258 to 273 is called once (`gatekeeper/labels.txt`). In a full lane A2 run at `baaffb0a`, every label gets a
  result line, 266 to 269 under the #228 tag and 270 to 273 under the #356 tags (`gatekeeper/labels-run.txt`).
- **Undo.** Revert the #356 squash commit.

## A ref act checks its documents again after the pacing wait (2026-12-20, #309, burn-down loop 5, r1 coder)
- **What.** `check_ref` checks the page's document and each out-of-process frame this command has attached so far
  (`frame_tabs`), and sets `Run.ref_checked`. `act` calls `check_ref` again right after `pacer.before` when that flag
  is set. `frame_tab` still checks each frame as it attaches it. `click` and `hover` attach the ref's frames inside the
  act's function, after the wait, so that check covers them.
- **Why.** The ref was checked before the pacing wait, which can sleep for seconds. When the same URL loaded in a new
  renderer process during the wait, the old backend id named another node, and main pressed it and printed `ok`. In
  a real Chrome, main pressed `Cancel 8:10 AM` for the snapshot's `Cancel 9:20 AM` in 3 of 3 runs, and the branch
  refused in 3 of 3. A control run with the same 7.9 s wait and no load clicked `Cancel 9:20 AM` on both
  (`evidence/issues/309-ref-check-after-wait/r1-coder/main-vs-branch.txt`). `type`, `select` and `upload` attach the
  ref's frame before the wait, to read the node, so their frame refs had the same gap (`r1-coder/red.txt`: main's
  `type` pressed step 2's `Cancel booking`).
- **Choices made without you.** (1) Both checks stay. The check before the wait refuses before any wait, and before
  `type`, `select` and `upload` read the node; the check after the wait closes the gap. (2) The check after the wait
  reads the page's identity once more: one more isolated-world eval per ref act. The issue suggested reusing the
  identity `act` reads next (`DOC_JS`); that was considered and not done, so one function holds the whole rule.
  (3) `check_ref` sets the flag itself, so every command that checks a ref gets the second check.
- **Residual.** The time between the check after the wait and the press is not covered: the pointer's move to the node
  (`human.mouse_path`, about 250 ms and more with distance, `abx/tests/CONTRACT.md`).
- **Not a tell.** No new CDP method. The check is the abx isolated-world eval (`Page.createIsolatedWorld`,
  `Runtime.evaluate`) that `check_ref` and `frame_tab` already ran; a ref act now runs it once more for the page and
  for each out-of-process frame attached before the wait.
- **Undo.** Revert the #309 squash commit.

## Merge of #309 with the review's report finding fixed and three nits deferred to #424 (2026-12-20, #309, burn-down loop 5, gatekeeper)
- **What.** The second code review left one should-fix finding (R2-1): REPORT.md and the PR body said only frame
  refs of `select` and `upload` lacked a unit test. The gatekeeper rewrote that item in `REPORT.md` and the PR body
  with the reviewer's wording: `select` has no unit test on a page ref or a frame ref, `upload` has none in the suite,
  a reviewer probe of an `upload` page ref was refused, and an `upload` on a cross-site frame ref is refused before
  the wait. The four empty `r1-verifier/*.log` files are deleted (R2-4). Three nits go to follow-up issue #424: a
  refused ref act keeps its pacing slot (R2-5), the `ref_checked` name (R2-2) and the DESIGN-abx.md wording (R2-3).
- **Why.** R2-1 is about the report text, which the gatekeeper writes, and no code changes for it. The last verifier
  and the last reviewer have no blocking finding and no failed check, and the merge rule sends only `should-fix`
  findings to a fix wave (`evidence/issues/309-ref-check-after-wait/gatekeeper/gates.txt`, `spot-check.txt`).
- **Undo.** Work #424, or reopen #309.

## #357: the slider journey's fixture, its fourth check and the keys it presses (2026-12-20, #357, burn-down loop 5, r1 coder)
- **What.** `stealth-check/www/slider.html` puts its sliders below a block taller than the window, so `click` wheels
  the page down to them. A fourth check, past the issue's Done-when, asserts that Home and PageUp on a focused slider
  scroll nothing there (no scroll without a wheel, page at scrollY > 0). Each of the 3 loads sets all three sliders:
  Max price to 200, Minimum distance to 100, Maximum distance to 400. The fixture's thumbs also take ArrowUp and
  ArrowDown, as the native range does. SKILL.md's `press` entry says a focused slider moves on Home, End, PageUp,
  PageDown and the arrows.
- **Why.** SKILL.md says `Home` and `End` scroll the page on a Mac, even in a field, and the recipe tells agents to
  press them on a slider, so the run shows they move the slider on a page that can scroll. The fix that makes `click`
  press a native range's thumb is merged (#346, dd3b3f3b), so the journey uses it and records the value the click
  left. From Home, PageUp alone reaches 200, 100 and 400, so the gated checks never press ArrowRight; the two spikes
  press ArrowRight, ArrowLeft, End and PageDown on all three sliders.
- **Evidence.** `evidence/issues/357-slider-journey/r1-coder/integration.txt` (checks 274 to 277),
  `r1-coder/spike.txt`, `r1-coder/spike2.txt`.
- **Undo.** Revert the #357 squash commit.

## Merge of #357 with four nits deferred to #426 (2026-12-20, #357, burn-down loop 5, gatekeeper)
- **What.** The gatekeeper merged `origin/main` into the branch and kept both `DECISIONS.md` appends, #309's first
  (R357-2). It gzipped the two integration transcripts (R357-4) and, in `REPORT.md`, cited the verifier's load v3 for
  the keys the gated checks never press, since `r1-coder/spike.txt` ran on a draft of the fixture (V357-1). Four nits
  go to follow-up issue #426: the `press` sentence on sliders (R357-1), the id and short-name coupling in check 276
  (R357-3), the 1 s wheel window in check 277 (V357-2) and the keys the checks never press (C357-1). The reviewer's
  observation of three equal key holds goes to #425.
- **Why.** The last verifier and the last reviewer have no blocking finding, no should-fix and no failed check, so
  no fix wave is due (`evidence/issues/357-slider-journey/gatekeeper/gates.txt`, `spot-check.txt`).
- **Undo.** Work #426, or reopen #357.

## #361: the compare-in-tabs journey's price delay, its probe-free redirect page, a fourth check and a 1 s pause (2026-12-20, #361, burn-down loop 5, r1 coder)
- **What.** The slow deal page (`stealth-check/www/tabsdetail.html?id=2`) draws its price 5 s after load. The issue
  asked for 2 s. The redirecting deal (`?id=3`) loads `probe.js` only on the page the redirect lands on. A fourth check,
  past the issue's Done-when, asserts that tabsjourney.html (2 loads), tabsdetail.html (6 loads) and chain.html (5
  loads) post probe rows. `check_tabs_journey` waits 1 s after each of its 53 commands, so its focus check reads the
  front app 0.7 to 1.0 s after each one. The chain runs once; the deals run on 2 fresh loads, as the Done-when says.
- **Why.** With a 2 s timer, `click` returned 2.82 s after the request for the slow page, so the price was already drawn
  and `wait --text "per night"` returned in 0.13 to 0.14 s. With 5 s, `click` returns 2.52 to 2.57 s after that request
  and `wait` waits 1.65 to 1.67 s, so a `wait` that returns at once fails the journey check
  (`evidence/issues/361-compare-tabs-journey/r1-coder/slow-wait.txt`, `mutation.txt`). The probe posts its first row
  before its worker answers, and the A4 and A11 probe-wide checks read each load's last row. Loading the probe only
  after the redirect keeps the redirect's first page from posting such a row. A static script tag there posted no row in
  2 of 2 loads (`mutation.txt`), so this is a guard against a race no run has shown. The fourth check fails when the
  deal pages load no probe (`mutation2.txt`). The 0.7 to 1.0 s window is the one the new-tab focus check uses (DESIGN
  v2.2); the pauses add about 53 s to a run.
- **Undo.** Revert the #361 squash commit, or set the timer in `tabsdetail.html` back to 2000.

## Ruling: the #361 review fix's changed lines in stealth-check/t_abx.py (2026-12-20, #361, burn-down loop 5, rvf1 verifier)
- **What.** After tests commit 1860a8c9, commit 5c2e550a changes 7 lines of `stealth-check/t_abx.py`: the description
  of check 278 (3 lines out, 4 in) and `deal_ok` in `check_tabs_journey` (4 lines out, 3 in). `deal_ok` now compares
  each deal's result with one expected dict: `new tab:` and `closed tab:` name the URL the tab lands on
  (`tabsdetail.html?id=1`, `?id=2`, `?id=3&r=1`), and the line after `closed tab:` is `url=<list> title=Hotel results`.
  The old one matched both tab lines by the prefix `tabsdetail.html?id={k+1}` and the url line by `url=<list> `. No
  other test line is removed or changed after 1860a8c9, and the branch has no merge commit
  (`evidence/issues/361-compare-tabs-journey/rvf1-verifier/tests-untouched.txt`).
- **Ruling: accepted.** Review finding R1 asked for this change: the prefix let the redirecting deal pass with the
  pre-redirect URL `?id=3`, the URL the tab left. The new `deal_ok` only narrows what passes. Lifted from both commits
  and run on 4119 results (the run's output and single-field mutations of it), it accepts none the old one rejects and
  rejects 25 the old one accepts, among them every case with `?id=3` in either tab line (`rvf1-verifier/narrowing.txt`).
  The description now says the redirecting deal is named by the URL it lands on, which is what the code asserts. The
  unit suite passes 1047 at d1120ab2 (`rvf1-verifier/unit.txt`), and check 278 passes in the full lane-A2 run at
  d1120ab2 (`rvf1-verifier/integration.txt`).
- **Undo.** Revert 5c2e550a.

## #301: frame owners found in the DOM, read one at a time, with the PDF viewer's own `<embed>` left out (2026-12-20, #301, burn-down loop 5, r1 coder)
- **What.** `read_frames` lists a frame when a script in the abx isolated world finds the element that holds it
  (`Tab.frame_owners`, `OWNERS_JS`: each `<iframe>`, `<frame>`, `<object>` and `<embed>` in the document and its open
  shadow roots), whatever AX role Chrome gives that element. It still lists an AX `Iframe` or `IframePresentational`
  node the script cannot reach. `FRAMES_SEEN_JS` counts those of the same elements that hold a frame, so `text` and
  `wait --text` look into a page whose only frame an `<object>` or `<embed>` holds, and read no AX tree on a page
  whose `<object>` or `<embed>` shows an image or an SVG (rf1). The script leaves out `<embed
  type="application/x-google-chrome-pdf">`, in which Chrome's PDF viewer shows the PDF.
- **Why.** An ARIA role replaces an iframe's AX role, and Chrome gives `<object>` and `<embed>` the roles
  `PluginObject` and `EmbeddedObject`, so main listed none of them: on roleframes.html its `snapshot` and `text` show
  only the role=none frame, and `wait --text` times out for the region and the object frames
  (`evidence/issues/301-frame-owner-roles/r1-coder/repro-main.txt`). The branch lists, reads, waits on and clicks all
  five (`r1-coder/repro-branch.txt`). Main lists an iframe inside a closed shadow root through its AX role `Iframe`,
  and no page script reaches it (`r1-coder/probe-owners.txt`), so the AX check stays for that case
  (`r1-coder/edge-branch.txt`).
- **Choices made without you.** (1) abx does not attach to the PDF content frame: the owner has not yet ruled on that
  attach (#393), and that issue names this fix as one that would make it. On a PDF tab the branch records the same one
  frame as main, the viewer. On a page with a PDF `<object>` or `<embed>`, it lists the frame that element holds and
  attaches to the viewer inside it, as main does on every PDF tab (`r1-coder/pdf-main-vs-branch.txt`).
  (2) `frame_owners` evaluates `OWNERS_JS[i]` once per index and stops at the first answer with no object, so the walk
  runs once per owner plus once. A single evaluate that returns the whole array was tried first: the fakes in 8 test
  files answer every `Runtime.evaluate` by value, and 54 tests failed on `KeyError: 'objectId'`. Read per index, a
  by-value answer ends the walk as Chrome's `undefined` does, and those fakes need no change
  (`r1-coder/prototype-suites.txt`). On a scratch page with 16 000 elements and 20 iframes, `snapshot` and `text` took
  about 30 to 50 ms longer than on main, against about 0.9 to 1.0 s (`r1-coder/timing-big-page.txt`). Each index walks
  the whole document again, so the cost grows with owners × elements (the r1 verifier's should-fix V2). One walk takes
  0.9 to 1.1 ms on a page with 20 000 elements, and with 100 iframes there `frame_owners` takes 158 to 183 ms, so
  `snapshot` takes 1.64 to 1.87 s against 1.46 to 1.55 s on main, and `text` 1.64 to 1.72 s against 1.42 to 1.52 s
  (`r1-verifier/walk-cost.txt`, `r1-verifier/timing-many.txt`). Each walk is its own evaluate, so the page sees no
  long task. One walk needs the array by reference, and then either a guard for an answer Chrome never gives (an array
  with no object id) or new fakes in those 8 test files, so the per-index form stays (rf1).
  (3) The two duck-typed `FakeTab`s in `abx/tests/test_snapshot.py` gained a `frame_owners` that returns `{}`, in the
  tests commit (added lines only).
  (4) Page script cannot tell an `<embed>` that holds a frame from one that shows an image: `<embed>` has no
  `contentWindow` (`r1-verifier/contentwindow.txt`). `FRAMES_SEEN_JS` counts a rendered `<embed>` while `window.length`
  exceeds the frames that the document's `<iframe>`, `<frame>` and `<object>` elements hold. A hidden iframe beside an
  image `<embed>` makes `window.length` 1, so the r1 verifier's simpler rule, `window.length > 0`, would read the AX tree
  there, where main reads none (`rf1-coder/seen-after.txt`, `_hidimgembed.html`; `rf1-coder/mutations.txt`, mutation
  A). `window.length` leaves out frames in shadow roots, so `text` and `wait --text` miss a frame that an `<embed>`
  in a shadow root holds when the page has no other frame; `snapshot` lists it, and main lists it nowhere
  (`_shembed.html` in `rf1-coder/seen-after.txt`, `rf1-coder/edge-after.txt`).
  (5) An SVG in an `<object>`, `<embed>` or `<iframe>` is a frame whose document has no body, so `TEXT_JS` reads no
  text in it. Counted as a frame (5fd83845), an SVG `<object>` on a 16 000-element page made `text` stall the page 653
  to 681 ms, where main reads no AX tree (`rf1-coder/stall-svg-before.txt`). `FRAMES_SEEN_JS` leaves out an element
  whose `type` starts with `image/` and one whose SVG document page script can read (`getSVGDocument()`, same origin)
  (`rf1-coder/svg-probe.txt`). A same-origin SVG `<iframe>`, which main counts, so no longer makes `text` or `wait
  --text` read the AX tree. A cross-site SVG in an `<object>` or `<embed>` with no `type` still counts, as page script
  cannot read its document (`_svgx.html` in `rf1-coder/seen-after.txt`), and on a page with no other frame `text`
  then reads the AX tree where main reads none. Main's `FRAMES_SEEN_JS` counts every rendered `<iframe>`, a cross-site
  SVG one too, and a cross-site HTML `<object>` must count for `text` to read it.
- **Not a tell.** No new CDP method: `Runtime.evaluate` in the abx isolated world and `DOM.describeNode` by object id
  are on the allowlist. `snapshot` now runs that script in each in-process frame it lists, as `text` and `wait --text`
  already ran theirs (TELLS.md B13). `FRAMES_SEEN_JS` reads `contentWindow`, `type`, `getSVGDocument()` and
  `window.length` in the abx isolated world (rf1).
- **Undo.** Revert the #301 squash commit.

## Ruling: the #301 fix wave's changed lines in abx/tests/test_frames.py (2026-12-21, #301, burn-down loop 5, r2 verifier)
- **What.** After tests commit cbad2941, commit f89b9ec3 adds 55 lines to `abx/tests/test_frames.py`, and commit
  946ab2f1 changes 8 of them (16 in, 8 out): the section heading and its comment, the `IMAGE_OBJECT`, `EMBED` and
  `FRAME_OBJECT` stubs (each gains a `type`), the node stub (it gains `getSVGDocument`), and the parametrize list (it
  gains three SVG cases). No test line from cbad2941 or earlier is removed or changed, and the branch has no merge
  commit (`evidence/issues/301-frame-owner-roles/r2-verifier/tests-untouched.txt`).
- **Ruling: accepted.** The four earlier cases stay, with the same assertions, and three cases are added. The stubs now
  carry the `type` and `getSVGDocument()` values that Chrome gives (`rf1-coder/svg-probe.txt`). One side effect stays
  open as should-fix R2-1 in `r2-verifier/verdict.json`: with `type: "image/png"` on `IMAGE_OBJECT`, the image-type
  clause alone keeps the `object` cases out, so no test fails when the `<object>` `contentWindow` clause, the V1 fix,
  is replaced by `true` (`r2-verifier/mutation-object-clause.txt`). Chrome gives `type` "" for an `<object>` with no
  `type` attribute and a null `contentWindow` when it shows an image (`r2-verifier/contentwindow.txt`), so on such a
  page only that clause keeps `text` from reading the AX tree (`r2-verifier/seen.txt`, `_uimgobject.html`). The unit
  suite passes 1072 at 08f47c56 (`r2-verifier/unit.txt`).
- **Undo.** Revert 946ab2f1.

## Ruling: the #301 rf2 fix wave's changed line in abx/tests/test_frames.py (2026-12-21, #301, burn-down loop 5, r3 verifier)
- **What.** Commit ad5511fa changes one line that f89b9ec3 added and 946ab2f1 changed after tests commit cbad2941:
  the `IMAGE_OBJECT` stub's `type` goes from `"image/png"` to `""`. No test line from cbad2941 or earlier is removed or
  changed, and the branch has no merge commit (`evidence/issues/301-frame-owner-roles/r3-verifier/tests-untouched.txt`).
- **Ruling: accepted.** The test cases and their assertions stay as they were. The stub now carries the value Chrome
  gives an `<object data=_logo.png>` with no `type` attribute: `type` "" and a null `contentWindow`
  (`r2-verifier/contentwindow.txt`). With the change, replacing the `<object>` clause `? f.contentWindow` with
  `? true` fails 2 tests in `test_frames.py`; with the old stub it failed none (`r3-verifier/mutation-g.txt`). This
  closes should-fix R2-1. Dropping the image-type clause still fails the 2 cross-site SVG cases
  (`r3-verifier/mutation-e.txt`), so the change unpins no clause. The unit suite passes 1072 at ef76a62d
  (`r3-verifier/unit.txt`).
- **Undo.** Revert ad5511fa.

## #301 review fix: a t_abx.py check keeps `snapshot` of a PDF tab to the viewer's frame (2026-12-21, #301, burn-down loop 5, rvf1 coder)
- **What.** A new `t_abx.py` check (`check_pdf_frames`, commit 12de61fa) opens `stealth-check/www/doc.pdf`, waits
  until Chrome has made the PDF content frame inside the viewer, runs `snapshot` and reads the agent's state. It
  passes when the state records exactly one frame, the viewer's `chrome-extension://` frame. The check guards the
  `:not([type="application/x-google-chrome-pdf"])` clause in `OWNERS_JS`, which no test covered: with the clause
  deleted, all 1072 unit tests still passed (the reviewer's should-fix RV1,
  `evidence/issues/301-frame-owner-roles/r1-review/mutation-pdf-embed.txt`).
- **Why it reads the agent's state.** With the clause deleted, `snapshot` prints the same lines, and the state records
  a second frame, the PDF content frame (`rvf1-coder/proto-state-branch.txt`, `rvf1-coder/proto-state-mut.txt`). A
  trimmed harness run (the launch check, then this check) fails with the clause deleted and passes on the branch
  (`rvf1-coder/mutation-pdf-check-mut.txt`, `rvf1-coder/pdf-check-trimmed-branch.txt`).
- **Why the PDF spike's deferral does not cover it.** The spike's entry above (#364) gives `t_abx.py` no PDF check
  until the owner rules, and its follow-up (#393) names those checks in its Done-when: `snapshot` lists the PDF's
  sentences, `text` prints one, and `wait --text` finds it. This check reads no PDF text. It holds the behaviour main
  has today, where `snapshot` of a PDF tab records one frame, the viewer (`r1-coder/pdf-main-vs-branch.txt`). If the
  owner allows the attach, the frames this check expects change with it, and that test-line change needs a ruling.
- **Undo.** Revert 12de61fa.

## #301 gatekeeper: merge with the open nits sent to follow-up issues (2026-12-21, #301, burn-down loop 5, gatekeeper)
- **What.** PR #430 merges with no fix wave for the open nits. The last verifier (rvf1) and the last reviewer (r2)
  passed with no blocking or should-fix finding, and the loop was below its cap. The open nits go to issues:
  the `<embed>` in a shadow root and the cross-site untyped SVG `<object>` (coder nits C3 and C4) to #431, and the
  `frame_owners` docstring and the fake that pins its call shape (reviewer nit R2-1) to #432. The ARIA-role owner in a
  closed shadow root (coder nit C1) is a comment on #396, which covers closed shadow roots. The PDF viewer frame
  listed for an `<object>` or `<embed>` PDF (coder nit C2) waits on the owner's ruling in #393. The stale REPORT.md
  line and its missing tables (reviewer nit R2-2) are fixed in REPORT.md.
- **Why.** The merge rule sends only should-fix findings to a fix wave before the cap. Each of these nits needs a
  design choice or a test fake rewrite outside #301's Done-when.
- **Evidence.** `evidence/issues/301-frame-owner-roles/gates.txt`, `r2-review/verdict.json`,
  `rf1-coder/verdict.json`, `r1-coder/verdict.json`, `rebased-tests.txt`.
- **Undo.** Reopen #301, or work #431 and #432.

## #348: r1 verifier rules the two t_abx.py lines of check 288 changed after the tests commit (2026-12-21, burn-down loop 5)
- **What.** After tests commit `7b87118a`, commit `c69d5554` changes two lines of check 288 (`wait --url`) in
  `stealth-check/t_abx.py`: its `ALL_CHECKS` text and its gate. The gate was "at most 2500 ms after the page's logged
  click and no earlier than its logged pushState"; it is now "0 to 500 ms after the logged pushState". The other test
  commits (`2615488a`, `b0a44bbc`) add lines only, and the branch has no merge commit
  (`evidence/issues/348-wait-gone-url/r1-verifier/tests-diff.txt`). Accepted.
- **Why.** The page pushes `?sort=price` from a 2 s `setTimeout`. With the timer on time, both gates give abx the
  same 500 ms after the push. On the locked screen the timer fired late: the push came 2599 to 2667 ms after the
  click in this verifier's three loads (`r1-verifier/adhoc-branch/results.json`) and 2495 ms after it in spin1 of the
  integration run (`r1-verifier/integration.txt`, check 288). The old gate would fail those loads on the page's timer,
  while abx returned 25 to 122 ms after the push. The new gate keeps the lower bound and holds abx to the same 500 ms.
  The check still prints the time from the click.
- **Undo.** Revert `c69d5554`.

## #348: spinner.html pushes `?sort=price` 4 s after the Sort by price click (2026-12-21, burn-down loop 5, rvf1 coder)
- **What.** The Sort by price link in `stealth-check/www/spinner.html` pushes `?sort=price` from a 4 s `setTimeout`.
  The issue asked for 2 s, and its Done-when says `wait --url` "returns ok within 2.5 s of the click". Check 288 holds
  the wait to 0 to 500 ms after the page's logged pushState (the r1 verifier's ruling above), and that bound is
  unchanged; with the new timer the wait ends about 4 s after the click. Two lines of `stealth-check/t_abx.py` change
  with the timer, for this round's verifier to rule: check 288's `ALL_CHECKS` text drops "(2.5 s after its logged
  click when the page's 2 s timer fires on time)" and says the wait starts before the logged pushState, which its gate
  has required since commit `95c7038a`; the docstring of `check_spinner` says 4 s.
- **Why.** Check 288 fails when `wait --url` starts after the pushState. `click` settles for at least 1.5 s, and the
  harness spawned the wait 1825 to 1836 ms after the page's logged click
  (`evidence/issues/348-wait-gone-url/r2-verifier/url-start.txt`). With a 2 s timer firing on time, about 170 ms
  separated the spawn from the push, so a slower click would fail check 288 while abx is correct (review finding RV-1,
  `r1-review/verdict.json`). With 4 s, the harness spawned the wait 1824 to 1837 ms after the click and 2545 to 2573 ms
  before the push, which fired 369 to 404 ms late on the locked screen; `wait --url` ended 35 to 42 ms after the push
  (`rvf1-coder/url-start.txt`). With the timer on time the gap would be about 2.16 s (4000 ms less the 1837 ms spawn).
- **Undo.** Set the timer in `spinner.html` back to 2000 and revert the two `t_abx.py` lines.

## #348: rvf1 verifier rules the two t_abx.py lines changed with the 4 s timer (2026-12-21, burn-down loop 5)
- **What.** Commit `465c6062` changes two test lines in `stealth-check/t_abx.py`. Check 288's `ALL_CHECKS` text drops
  "(2.5 s after its logged click when the page's 2 s timer fires on time)" and now says the wait starts before the
  page's logged pushState. The docstring of `check_spinner` says the push comes 4 s after the click. No line of the
  check's code changes: `git diff 95c7038a HEAD -- stealth-check/t_abx.py` holds only these lines, and the branch has
  no merge commit (`evidence/issues/348-wait-gone-url/rvf1-verifier/tests-diff.txt`). Accepted.
- **Why.** The new text states what the gate asserts. The gate has required `u.t0 * 1000 < pushed` since `95c7038a`
  and `0 <= ms after the push <= 500` since `c69d5554`; it has not asserted a time from the click since `c69d5554`,
  so the dropped parenthetical described the old 2 s timer and nothing the check tests. The docstring matches
  `spinner.html`, whose timer is now 4000 ms. In this verifier's run at `354e7a6f` check 288 passed: the wait was
  spawned 1816 to 1839 ms after the logged click and 2473 to 2562 ms before the logged pushState, and exited 38 to
  107 ms after it, 3 of 3 loads (`rvf1-verifier/url-start.txt`, `rvf1-verifier/integration.txt`).
- **Undo.** Revert `465c6062`.

## #351: `forward` stays out of a crashed or still-loading tab, and `back` loads nothing when the history runs out during its wait (2026-12-21, burn-down loop 5, r1 coder)
- **What.** `back` and `forward` share one step through the tab's history (`Run.step_history` in `abx/abx/cli.py`).
  Two choices came with it. (1) `forward` in a crashed tab, or in one Chrome holds while a page is on its way, exits 1
  as other acts do; only `open` and `back` go on there (#334). (2) When the history read after the pacing wait has no
  entry that way, both commands exit 1 with `error: no previous page in this tab` or `error: no next page in this tab`
  and load nothing. On main, `back` then indexed entry -1 and loaded the tab's newest entry: in the red run main printed
  `ok` and `url=http://b.test/`, the page the tab was already on (`evidence/issues/351-forward/r1-coder/red.txt`,
  `test_no_entry_left_that_way_after_the_pacing_wait_loads_nothing[back]`).
- **Why.** (1) The issue asks for none of it, and the crashed-tab error already tells the agent to `open` the URL.
  (2) A page that navigates during the wait drops the entries after it, so without the check `forward` raised an
  `IndexError` there; the same check stops `back` from loading an entry the agent did not ask for.
- **Undo.** (1) Add `"forward"` beside `"open", "back"` in `Run.act` and test it as `test_hung_page.py` tests `back`.
  (2) Revert the `if not (now := …)` check in `step_history`.

## #351 gatekeeper: merge with the open nits sent to a follow-up issue (2026-12-21, #351, burn-down loop 5, gatekeeper)
- **What.** PR #438 merges with no fix wave for the open nits. The last verifier (r1) and the last reviewer (r1)
  passed with no blocking or should-fix finding, and the loop was below its cap. Two doc nits go to follow-up issue
  #439: SKILL.md says `forward` at the newest entry sends nothing, though abx takes its error screenshot (verifier
  nit V351-1), and SKILL.md's unreachable-page paragraph does not name `forward` (reviewer nit R351-1). The
  back/forward-cache restores that `forward` now reaches (verifier nit V351-2, coder nit C1-F2) are a comment on #318,
  which covers them. The coder's other nits are fixed in the PR (C1-F1), recorded above (C1-F3) or need nothing (C1-F4).
- **Why.** The merge rule sends only should-fix findings to a fix wave before the cap. Neither doc nit changes what
  abx does.
- **Evidence.** `evidence/issues/351-forward/gates.txt`, `r1-verifier/verdict.json`, `r1-review/verdict.json`,
  `rebased-tests.txt`.
- **Undo.** Reopen #351, or work #439.

## #353: where the sort state prints, and how abx reads `aria-sort` (2026-12-21, burn-down loop 5, r1 coder)
- **What.** (1) The default snapshot lists a `columnheader` or `rowheader` only with `--all`, so a sorted header
  gives `sorted <value>` to the first line listed inside it: its sort button, or its text when it has no button.
  Later lines in the header get nothing. (2) The read is one script in the abx isolated world (`SORTED_JS`), which
  returns the deepest node that holds every element with `aria-sort`, then one `DOM.describeNode` of that node (depth
  -1, pierce), which gives each value with its backend id. It runs only when the AX tree has a column or row header.
  (3) Only the page's own headers count: headers inside iframes print as on main. (4) Only the values `ascending`,
  `descending` and `other`, in lower case, print; `none`, other spellings, and `aria-sort` on any other role print
  nothing.
- **Why.** (1) The issue asks for the state on the line the default snapshot shows for the header. (2) A script
  cannot return backend ids, and the snapshot matches AX nodes by them; both CDP methods are on the allowlist. On
  table.html a snapshot makes one more isolated-world call and one `DOM.describeNode` than main (9 calls on main, 12
  on the branch); slider.html, with no header, makes 9 on both. The describe answer was 4.3 KB on table.html, 0.5 KB
  for one sorted header in a shadow root, and 38.8 KB when sorted headers sit in two tables whose nearest common
  ancestor is the body. (3) Each frame would need its own read, and the issue's proof is on the page. (4) Chrome's AX
  node for a sorted header carries no sort property, so abx reads the attribute as the page wrote it.
- **Evidence.** `evidence/issues/353-table-sort-state/r1-coder/calls-main.txt`, `calls-branch.txt`, `capture.txt`.
- **Undo.** (1) to (4): revert the PR. (3) alone: call `Tab.sorts` for each listed frame's Tab and key the result by
  frame.

## #353: the sort read climbs a form's real parent (2026-12-22, burn-down loop 5, rf1 coder)
- **What.** (1) `SORTED_JS` reads `parentNode` and `shadowRoot` through the getters on `Node.prototype` and
  `Element.prototype`, and keeps its climb to the deepest node that holds every element with `aria-sort`. (2)
  `Tab.sorts` gets no `exceptionDetails` check (the r1 verifier's nit V353-2). (3) The new integration check 296 loads
  table.html with `?sort=points`, so the page's own script sorts the table, and runs no `abx click`.
- **Why.** (1) A `<form>` answers to its controls' names ahead of its own properties, in the abx world as in the page's.
  With a control named `parentNode`, the climb never ended and the tab stayed hung; with two controls named
  `shadowRoot`, the script threw and the snapshot failed. The getters keep the read as the r1 entry above describes it:
  one script, then one `DOM.describeNode` of the node it returns. (2) The script now reads a property only on
  `document`, on an open shadow root, or through the getters: `document`'s named properties do not reach the abx world,
  and a shadow root has none. No page found makes it throw, and the check would turn a script bug into a missing sort
  state. (3) `abx click` on a button inside such a form leaves the page hung on main as well, because the click path
  climbs `parentNode` itself; a separate issue covers it.
- **Evidence.** `evidence/issues/353-table-sort-state/rf1-coder/repro/shadow-probe.txt`, `rf1-coder/red-check.txt`,
  `rf1-coder/green-check.txt`, `rf1-coder/repro/click-hang-main.txt`.
- **Undo.** (1) Revert the fix commit. (2) In `Tab.sorts`, return `{}` when the evaluate answer has `exceptionDetails`.
  (3) Click the Points button with abx once the click path's climb is fixed.

## #354: how the snapshot names the rows a grid has drawn (2026-12-22, burn-down loop 5, r1 coder)
- **What.** (1) A `grid`, `treegrid` or `table` of the page that sets `aria-rowcount` gets a line in the default
  snapshot, and its contents move one level under it. (2) The line names the drawn rows as runs of their
  `aria-rowindex` values, `rows 1, 64-92 of 500`, where the issue asked for the first and last index. (3)
  `aria-rowcount=-1` prints `of unknown`; a grid whose rows carry no index that is a number prints `500 rows`; a count
  that is no whole number from -1 up, or -1 with no index, prints nothing. (4) `Tab.rows` reads the attributes with
  the script `Tab.sorts` uses (`SORTED_JS`, renamed `HOLDER_JS` and given the attribute's name), then one
  `DOM.describeNode` of the node it returns. It runs only when the AX tree has a grid, treegrid or table. (5) Only
  the page's own grids count: grids inside iframes print as on main. (6) (rf1 coder) A grid's range leaves out the
  rows inside a grid in it that sets its own `aria-rowcount`. The rows of a grid in it without one still count.
- **Why.** (1) The issue asks for the range on the grid's line, and the default snapshot lists no grid. (2) A grid's
  header row stays drawn while its body scrolls: on table.html after a scroll the drawn indexes are 1 and 64 to 92,
  so the first and last index would print `rows 1-92` and name rows the page has not drawn. (3) ARIA defines -1 as
  "total unknown", the case where an agent most needs to hear the grid is partial. (4) Chrome 159's AX tree carries
  neither attribute (`capture.txt`). Both CDP methods are on the allowlist. On table.html a snapshot makes 15 calls
  on the branch and 12 on main: one more isolated-world call and one `DOM.describeNode`, whose answer is 36.7 KB for
  the 30 drawn rows, and 77.5 KB when a second grid sits in a shadow root elsewhere in the body. With
  `aria-rowcount` removed it makes 14 and prints as on main; slider.html makes 9 on both. (5) Each frame would need
  its own read, as with the sort state (#353). (6) On the verifier's nested.html, an outer grid of 100 rows that
  draws rows 1-5 printed `rows 1-5, 900-902 of 100`, taking the rows of the detail grid in its row 3 (V354-1). A
  grid with its own count gets its own line and range. To tell the rows of a nested grid without one apart, the read
  would need each element's role, and `DOM.describeNode` gives a role only when the page sets the attribute.
- **Evidence.** `evidence/issues/354-grid-row-range/r1-coder/capture.txt`, `calls-main.txt`, `calls-branch.txt`;
  (6) `r1-verifier/proof-branch/results.jsonl` (step nested.html), `rf1-coder/red.txt`, `rf1-coder/nested.jsonl`.
- **Undo.** Revert the PR. (2) alone: print `rows <first>-<last>` from the lowest and highest index. (5) alone: call
  `Tab.rows` for each listed frame's Tab and key the result by frame. (6) alone: drop the third argument of the
  `_attrs` call in `Tab.rows`.

## #349: how `abx wait` waits on a control's state (2026-12-22, burn-down loop 5, r1 coder)
> Changed in rf1: (2) now moves the last paced read before the timeout to the timeout, and the stall numbers below
> are r1's. See "#349 rf1" below.
- **What.** (1) The shape is `abx wait --ref <ref> --state enabled|disabled|expanded|collapsed|checked|unchecked` and
  `abx wait --ref <ref> --value "<text>"`. `--state` and `--value` join `wait`'s one-of group; `--ref` goes with
  them and nothing else, checked in `cli.main` after parsing (exit 2). (2) The wait reads the ref's AX node, as
  `snapshot` does, and its AX tree again only after 9 × the last read's time. (3) `collapsed` and `unchecked` need an
  AX `expanded` false or `checked` "false"; a node with neither property never counts. (4) A frame ref whose frame
  has gone is refused as a stale ref: `Run.on_ref` now also maps a `getFullAXTree` error to it. (5) The fixture is a
  new page, `stealth-check/www/waitstate.html`, where the issue suggested `spinner.html`: its From field fills in 3 s
  after load, Continue is enabled 5 s after load (the issue: 4 s), and Fare details expands 4 s after its click (the
  issue: 2 s).
- **Why.** (1) The issue's own example; one option per condition keeps `wait`'s one-of rule. (2) An AX read stalls a
  big page's main thread (TELLS B14); past the first read this keeps the reads to about a tenth of the wait, the
  bound `wait --text`'s frame listing keeps. A 12 s wait on a 16 000-element page stalled it for 1.8 to 2.0 s, two
  reads of about 0.9 s (`wait --text` there: 0 to 475 ms). On waitstate.html a read takes 1 to 30 ms and the AX tree
  shows a change within about 30 ms of the DOM, so the waits still end 58 to 370 ms after the change. (3) A wait for a plain button to be "collapsed"
  would otherwise print ok for a change that never happened. (4) Without it, a removed same-origin iframe printed
  `error: CDPError: Accessibility.getFullAXTree: Frame with the given frameId is not found.`; a removed cross-site
  iframe's session is gone (`Session with given id not found`). (5) The `wait --gone` checks on `spinner.html`
  (#348) time the Search click's settle against a 3 to 8 s overlay, and timers on the same page would change its
  text during that settle. A `click` settles for 1.5 s or more (the two clicks on spinner.html in #348's integration
  run took 2.3 and 2.7 s), so a 2 s expansion could land before the next command's wait begins. With Continue at
  5 s, its waits began 1.6 to 1.8 s before the change in the prototype runs.
- **Evidence.** `evidence/issues/349-wait-state/r1-coder/prototype/ax-lag.txt`, `ax-first-read.txt`, `output.txt`;
  `prototype2/output.txt`, `frame-gone.txt`, `oopif-gone-trace.txt`; `r1-coder/red.txt`; `r1-coder/bench/summary.txt`
  (the stall); the click times:
  `evidence/issues/348-wait-gone-url/r1-coder/integration/transcript.txt`.
- **Undo.** Revert the PR. (3) alone: list `None` beside `False` and `"false"` for `collapsed` and `unchecked` in
  `page.WAIT_STATES`. (4) alone: drop `getFullAXTree` from the pattern in `Run.on_ref`.

## #349 rf1: a ref wait reads the node at its timeout (2026-12-22, burn-down loop 5, rf1 coder, r1-verifier V1)
- **What.** In `cmd_wait`, a read that would be the last paced read before the timeout comes at the timeout
  instead: after a read that started at `start` and took `took`, the next comes at `start + 10 * took` when the read
  after it could still start by the timeout (`start + 20 * took <= end`), and at the timeout otherwise.
- **Why.** On a 16 000-element page (reads of about 0.9 s), the next read came 9 × the last read's time later, past
  the timeout of an 8 s wait. A Continue button enabled about 3 s before the timeout was never read again: the wait
  exited 1 and named the state `(disabled)`, 3 of 3 loads (`r1-verifier/stale-now/output.txt`). With this change
  the same repro exits 0 in 3 of 3 loads, 3.8 to 4.0 s after the change (`rf1-coder/stale-now/output.txt`).
  The verifier proposed `relist = min(end, …)`. That change passes the two new unit cases, but it reads the tree
  once more, at the timeout, less than 9 × a read's time after the read before it. Its 3 s wait with 0.2 s reads
  made three reads, and the existing pacing test (`test_a_slow_accessibility_tree_is_read_at_most_about_a_tenth_of_the_wait`)
  failed (`rf1-coder/min-end-tried.txt`). Moving the last paced read keeps reads at least 9 × a read's time apart,
  except in a wait shorter than ten reads, which reads at its start and at its timeout. A 12 s wait on a
  16 000-element page still logged two read gaps, and 1.6 to 2.1 s of stall in all (r1: 1.8 to 2.0 s).
  Cost: (a) a wait that times out now ends after the read at its timeout: 13.3 to 13.6 s for that 12 s wait (r1:
  12.3 to 12.4 s). (b) On a page whose read takes `took`, a change less than `19 * took` before the timeout may be
  seen only at the timeout read. With 30 ms reads, that window is at most 0.57 s.
- **Evidence.** `evidence/issues/349-wait-state/rf1-coder/red.txt` (the two new unit tests fail before the change),
  `min-end-tried.txt`, `unit.txt`, `stale-now/output.txt`, `bench/summary.txt`, `integration.txt`.
- **Undo.** Revert the rf1 fix commit. `relist = start + 10 * took` alone restores r1's pacing.

## #347: how `abx drag` presses, moves and releases (2026-12-22, burn-down loop 5, r1 coder)
- **What.** (1) The shape is `abx drag <ref> --to <ref>` or `abx drag <ref> --by <dx> <dy>`, one of the two
  required. (2) A source that is, or sits in, an element with computed `-webkit-user-drag: element` (what
  `draggable=true` gives) is refused before any input and before the pacing turn, in the issue's words. (3) Links and
  images are not refused before the drag. Before the press, abx adds a `pointercancel` listener in the abx world of the
  source's document; a pointercancel during the drag exits 1 after the release (`drag: Chrome took the drag over as
  its own …`). (4) With `--by`, the press point comes from the part of the source where the drop point is in the
  viewport too, when there is one. (5) A drop point outside the viewport is refused before the press. (6) The drag
  waits `human.hold_ms` (40 to 140 ms) after the press and again before the release, and moves along
  `human.mouse_path` with the default target width of 40 px. (7) The fixture is a new page,
  `stealth-check/www/drag.html`, and `probe.js` logs each pointer event sent while a button is down (`x.held`).
- **Why.** (1) The issue left the shape to the coder. With `--to`, an agent drops one snapshot ref onto another and
  needs no pixel positions, which a snapshot does not give. With `--by`, the distance is what counts, as on a map or a
  slider. The delta is two numbers because argparse reads `-200` as a value and `-200,0` as an unknown option (Python
  3.13.13 here). (2) The issue's rule. Chrome's user-agent style turns `draggable=true` into that computed value, and
  the computed value also follows a page that overrides it. (3) The spike pressed, moved 25 times with `buttons=1` and
  released on 8 elements of a local page, on a locked screen with focus emulation on. On a link and an image (computed
  `auto`), and on a `draggable=true` box, the page got dragstart, pointercancel, a drag and a dragover for each later
  move and dragend at the release, and no pointerup, mouseup or click; the tab stayed on its page and no tab
  opened. With `draggable=false`, with `-webkit-user-drag: none`, or with a dragstart listener that cancels it, an
  image or a link got a full pointer drag: 25 pointermoves with `buttons=1`, then pointerup. The page can cancel
  Chrome's drag from a script, so a check before the press would refuse drags that work there. The listener catches
  the drag Chrome took. Whether Chrome hands such a drag to macOS on an unlocked screen, where it could follow the
  user's own mouse, is unmeasured. (4) The press point is random in the inner 60 % of the source: a map near the
  viewport's left edge dragged 200 px left would otherwise be refused at random. (5) `human.mouse_path` keeps a path
  inside the viewport only when both its ends are inside (TELLS C20). (6) A click's press already holds 40 to 140 ms
  between down and up; the issue asks for the click's curve at hand speed. A person's drag speed is not measured.
- **Evidence.** `evidence/issues/347-pointer-drag/r1-coder/spike/spike.txt` (the 8 elements);
  `spike/spike-r1.txt` (the first run, with no focus emulation, where every second `mouseMoved` got no answer within
  4 s and the others took about 1 s); `r1-coder/red.txt`, `r1-coder/red-unit.txt`; `r1-coder/integration.txt`.
- **Undo.** Revert the PR. (3) alone: drop the two `DRAG_*_JS` calls from `cmd_drag`, and a drag that Chrome takes
  prints `ok`.

## #347 rf1: a `--to` drop target is cut to what shows and hit-tested (2026-12-22, burn-down loop 5, rf1 coder, r1-verifier V347-1)
- **What.** `drag --to` picks its drop point from the part of the target's box inside the viewport and inside every
  box that clips the target, on both axes, then runs the click's hit test at that point. With no part left it refuses
  `off-screen`; when the hit test finds something else there it refuses with the cover's name. Both refusals come
  before the press. abx does not wheel the target into view. After a covered point, the next one comes from the
  largest part of what is left above, below, left or right of the box of the node it hit, 4 points at most (rvf1,
  review finding R347-1).
- **Why.** Before this, the point came from the box cut to the viewport only, so a release over a banner or below a
  scroll box printed `ok` (Severity b). A wheel during the drag would move the source the press already chose.
  `click` also refuses a covered point it cannot wheel from under the cover. A drop target hidden in its scroll box is
  refused `off-screen`; `click` would wheel that box instead. With one point, a target half under a banner was
  refused on 5 of 12 fresh loads and got the release in the other 7. More random points of the same part would still
  refuse at random; cutting out the cover's box reaches a strip below every point a first try can take.
- **Evidence.** `evidence/issues/347-pointer-drag/rf1-coder/repro/shelves-summary.txt` (drag.html's Shelves before
  and after); `repro/compare.txt` (every r1 verifier scenario before and after); `repro/clip-two-debug.jsonl` (the
  verifier's Clip two: its scroll box shows none of its text in this Chrome, so `off-screen` is right there);
  `rf1-coder/red-unit.txt`, `rf1-coder/unit.txt`. The half-covered target: `r2-verifier/repro/partial.txt` (one
  point), `rvf1-coder/repro/partial.txt` (with the cut); `rvf1-coder/red-unit.txt`, `rvf1-coder/mutants.txt` (more
  random points of the same part fail the strip test).
- **Undo.** Revert the rf1 fix commit; `drag --to` then releases over whatever is at a point of the target's box
  on screen. Revert the rvf1 fix commit alone; `drag --to` then tests one point and refuses at random a target that
  a cover hides only in part.

## #347 gatekeeper: pressure 0 is not a new tell; four nits deferred (2026-12-22, burn-down loop 5, gatekeeper)
- **What.** (1) The page sees pressure 0 on a drag's held pointermoves. The gatekeeper rules this a tell main already
  has, not a new one under Severity (d), and files it as #451. (2) Review nits R347-2, R347-3, R347-5 and R347-6 are
  deferred to #452, and PR #450 merges with them open.
- **Why.** (1) On main, every abx click already gives the page a pointerdown with pressure 0 and buttons 1. A page
  that reads pressure sees that on the drag's pointerdown before any move, on main and on the branch alike. Both come
  from the same `Input.dispatchMouseEvent` call sent with no `force` (TELLS C8). (2) The last reviewer and the last
  verifier left no blocking or should-fix finding; the four are nits.
- **Evidence.** `evidence/issues/347-pointer-drag/r1-verifier/repro/compare.txt` (main's `vdrag click` row:
  pointerdown pressure 0, buttons 1), `r1-verifier/repro/force.txt`; `r2-review/verdict.json`.
- **Undo.** (1) Reopen it as a blocking finding: send `force` 0.5 on the press and on held moves (#451) before
  merging the next drag change. (2) Work #452.

## #149: the test Chrome allows popups on the probe origin, and the wait-popup page opens its tab after the click's user activation (2026-12-25, burn-down loop 6, r1 coder)
- **What.** `t_abx.py` writes `profile.content_settings.exceptions.popups` for `BASE` into the throwaway profile's
  `Default/Preferences`, next to the download folder (#290). `www/waitpopup.html` opens its tab 6 s after the click
  (was 4 s) and shows the text `wait --text` looks for at 8 s (was 6 s). The check's detail line starts with
  `page's tab opened=<bool>`, read from `/json/list`.
- **Why.** The page's `window.open` needed the click's user activation, and the 4 s timer landed close to its end.
  With the screen locked, the page was hidden after `click` returned, and its timers fired on one-second ticks: the
  4 s timer at 4561 to 4853 ms after the click in 9 runs. The page read its activation as true at 4853 ms at the latest
  and as false from 5485 ms after the click. When the timer fired later than that, Chrome blocked the tab, `wait` and the next snapshot saw no
  new tab, and the check failed. With the profile setting the tab opens without activation. The 6 s timer keeps it
  that way: if the setting stops working, the check fails in every run and its detail says the tab never opened.
- **Evidence.** `evidence/issues/149-wait-popup-flake/r1-coder/exp-main-4000.txt` (timer and activation readings at
  4 s), `exp-main-lifespan.txt` (activation without a popup), `exp-6000-block.txt` and `exp-6000-allow.txt` (a 6 s
  `window.open`: `opened: false` in 3 of 3 runs without the setting, `opened: true` in 3 of 3 with it); `red.txt`,
  `green.txt`, `main-vs-branch.txt`.
- **Tests.** The tests commit (336af9ae) changes the check's docstring and adds two lines to `check_wait_popup`; the
  fix commit changes the Preferences line. Both need the verifier's ruling.
- **Undo.** Revert the squash commit; the check goes back to the 4 s popup and its activation timing.

## Ruling: the #149 changed lines in stealth-check/t_abx.py (2026-12-25, #149, burn-down loop 6, r1 verifier)
- **What.** Against main 53cfd545, tests commit 336af9ae changes the first two lines of `check_wait_popup`'s docstring
  and adds two (4 s becomes 6 s; the activation and popup-exception reason), and adds the `opened` read and its
  detail line. Fix commit b54ccb36 changes the throwaway profile's Preferences line to add
  `profile.content_settings.exceptions.popups` for `BASE`, and adds one comment line. No other test line is removed or
  changed, and the branch has no merge commit
  (`evidence/issues/149-wait-popup-flake/r1-verifier/tests-diff.txt`).
- **Ruling: accepted.** The check's condition is the same expression as on main. The `opened` read feeds only the
  detail line. The docstring now gives the page's timing (6 s) and why the tab opens. Three runs show the check still
  decides on tab adoption: with late-tab adoption switched off in abx (`r1-verifier/mutant.diff`), it failed 3 of 3
  with `page's tab opened=True` (`r1-verifier/mutant.txt`). Without the Preferences exception it failed 3 of 3 with
  `page's tab opened=False` (`r1-verifier/red.txt`), and with it the check passed 10 of 10 (`r1-verifier/green.txt`),
  8 of 8 alternating with main (`r1-verifier/main-vs-branch.txt`) and in the full run at d67347d5
  (`r1-verifier/integration.txt`). The exception covers the whole probe origin, so the self-close page's
  `window.open` no longer needs the click's user activation either (nit V149-1 in `r1-verifier/verdict.json`).
- **Undo.** Revert the squash commit.

## #149: popups are allowed on localhost alone, so a probe-origin page's tab still needs the click's activation (2026-12-25, burn-down loop 6, rvf1 coder)
- **What.** `t_abx.py` names a second origin for the same probe server, `POPUP_BASE` (`http://localhost:<web
  port>`), and writes the popup exception for it alone. `check_wait_popup` opens `waitpopup.html` there and reads its
  tab's URL from it. Pages on `BASE` (`127.0.0.1`) keep Chrome's popup blocking.
- **Why.** With the exception on `BASE`, the self-close page's `window.open` (checks 231 and 232) opened a tab
  without the click's user activation, so no check failed if abx's `click` stopped giving activation (review finding
  R149-1).
- **Evidence.** With abx's `click` changed to a script click (`evidence/issues/149-wait-popup-flake/rvf1-coder/mutant.diff`),
  the r1 head 8d831117 passed both self-close checks in 2 of 2 runs, and its second "Choose seat" click printed
  `new tab: http://127.0.0.1:8795/selfclose-popup.html`. This wave's commit 0a1df922 failed check 232 in 2 of 2 runs,
  and the same click opened no tab (`rvf1-coder/mutant-selfclose.txt`, `rvf1-coder/mutant-choose-seat.txt`). Without
  the mutant, 0a1df922 passed both self-close checks in 2 of 2 runs (`rvf1-coder/selfclose.txt`) and
  `check_wait_popup` in 5 of 5 with `page's tab opened=True` (`rvf1-coder/waitpopup.txt`).
- **Tests.** Commit 0a1df922 adds the `POPUP_BASE` line and changes six lines of `t_abx.py`: the Preferences line and
  its comment, one docstring line of `check_wait_popup`, and the check's `open`, `want` and `opened` lines
  (`rvf1-coder/tests-diff.txt`). They need the rvf1 verifier's ruling.
- **Undo.** Revert 0a1df922; the exception covers `BASE` again.

## Ruling: the #149 lines the review fix changed in stealth-check/t_abx.py (2026-12-25, #149, burn-down loop 6, rvf1 verifier)
- **What.** The review fix commit (0a1df922) adds one line, `POPUP_BASE = f"http://localhost:{WEB_PORT}"`, and
  changes six: the Preferences line now writes the popup exception for `POPUP_BASE` in place of `BASE`, its comment
  says so, one docstring line of `check_wait_popup` names `POPUP_BASE` ("about 5 s" became "~5 s"), and the check's
  `open`, `want` and `opened` lines build their URLs from `POPUP_BASE`. No test line is removed, no file under
  `abx/tests` changes, and the branch has no merge commit
  (`evidence/issues/149-wait-popup-flake/rvf1-verifier/tests-diff.txt`).
- **Ruling: accepted.** The check's condition is the same expression as before; only the origin of the page it opens
  changed. Four runs show the check still decides on the right things. With the exception put back on `BASE` while
  the page opens on `localhost`, the check failed 2 of 2 with `page's tab opened=False`, and the branch passed 2 of 2
  alternating with it (`rvf1-verifier/waitpopup-red.txt`): the `localhost` exception is what opens the late tab, and
  an exception on one origin does not reach the other. With abx's `click` changed to a script click
  (`rvf1-coder/mutant.diff`), self-close check 232 failed 2 of 2, and the branch without the mutant passed it 2 of 2
  (`rvf1-verifier/mutant-selfclose.txt`, `rvf1-verifier/mutant-choose-seat.txt`). The full run at b5b6ec71 passed
  (`rvf1-verifier/integration.txt`: `SUMMARY: 308 PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0`).
- **Undo.** Revert the squash commit.

## #456: `t_abx.py` runs named checks alone, cleans up on SIGTERM and checks its ten web ports first (2026-12-25, burn-down loop 6, r1 coder)
- **What.** `--only check_a,check_b` calls those functions in order after the usual setup (probe server, focus
  monitor, frontmost-app note), and records `INFO <function> — took N.N s` after each. The end-of-run `FAIL` lines
  for unreported `ALL_CHECKS` names do not run. A name that does not start with `check_`, or names nothing in the
  script, is a `SETUP ERROR` (exit 2). `main` installs a SIGTERM handler that calls `sys.exit(143)`, so a stopped run
  leaves through `main`'s `finally`: it kills the Chrome by its profile path, stops the probe server and copies the
  `--out` files. `WEB_PORTS = range(WEB_PORT, WEB_PORT + 10)` is read by the CDP-port assert, by the setup guard and
  by every check server's port (`WEB_PORTS[n]`). `port_open` connects to 127.0.0.1 and to ::1. The frontmost-app note
  moved from `run_checks` to `main`.
- **Why.** The issue asks to "print the seconds each check took" in its `--only` item; this change prints them for the
  functions `--only` runs. The full run gets no new timing: its checks sit inline in `run_checks`, and timing each one
  would touch the lines that the check-by-name change (#374, PR #480) rewrites. Exit 143 is 128 plus SIGTERM's
  number, the code a shell reports for a process that signal killed; `uv run` passes it on. Six of the ten servers
  bind ::1 (the 429, caps, challenge, 429-challenge, ordinary-title and cached-429 checks), so the guard connects to
  both addresses. A server port written as `WEB_PORTS[10]` raises IndexError when the script loads, which fails every
  harness unit test; the guard and the docstring still said six after the range had grown to ten. An `--only` run
  needs the frontmost app for `check()`'s locked-screen rule, so `main` records it for both kinds of run.
- **Evidence.** `evidence/issues/456-only-sigterm-ports/r1-coder/`: `red.txt` and `unit.txt` (unit tests),
  `only-wait-popup.txt`, `sigterm-branch-python.txt`, `sigterm-branch-uv.txt`, `sigterm-main-python.txt` (main's
  harness leaves its Chrome on 9335 and its server on 8771), `taskstop.txt` (a background run ended by TaskStop),
  `port-taken.txt`, `integration.txt`.
- **Tests.** The tests commit (65035faa) adds `abx/tests/test_it_run.py`. The fix commit (2bf56117) changes 23 lines
  of `stealth-check/t_abx.py` (`r1-coder/tests-diff.txt`): docstring lines, the CDP-port assert, `port_open`, `main`'s
  port guard and its last line, the three frontmost-app lines moved out of `run_checks`, the `PRE_FRONT` comment and
  the nine `*_PORT = WEB_PORT + n` lines. They need the r1 verifier's ruling.
- **Undo.** Revert the squash commit.

## Ruling: the #456 changed lines in stealth-check/t_abx.py (2026-12-26, #456, burn-down loop 6, r1 verifier)
- **What.** Against the tests commit 65035faa, the fix commit 2bf56117 removes or changes 23 lines of
  `stealth-check/t_abx.py`: three docstring lines (the usage line gains `--only`, "up to six above it" becomes "the
  nine above it", the cleanup line adds SIGTERM), the CDP-port assert (`WEB_PORT <= CDP_PORT <= WEB_PORT + 6` becomes
  `CDP_PORT not in WEB_PORTS`), the three lines of `port_open` (it now connects to ::1 as well as 127.0.0.1), the
  `PRE_FRONT` comment, `main`'s two-line single-port guard and its `return run_checks()` line, the three
  frontmost-app lines that move from `run_checks` to `main`, and the nine `*_PORT = WEB_PORT + n` lines, now
  `WEB_PORTS[n]` for the same n. No file under `abx/tests` changes after the tests commit, and the branch has no merge
  commit (`evidence/issues/456-only-sigterm-ports/r1-verifier/tests-diff.txt`).
- **Ruling: accepted.** No `check()` call, check condition or `ALL_CHECKS` entry changes, and the full run still
  calls `run_checks()`. `WEB_PORTS[n]` is `WEB_PORT + n`, so every check server keeps its port. The assert and the
  port guard refuse more than before, never less: the assert covers ten ports in place of seven, and `port_open`
  reports a listener on either address. The frontmost-app lines run unchanged, at the same point of a full run
  (after the probe server and the focus monitor start, before the first `abx open`). The full run at 8fbe7299
  reports the same counts as main's last runs (`r1-verifier/integration.txt`: `SUMMARY: 308 PASS, 0 FAIL, 23 not
  exercised, 1623 INFO; exit 0`, each NOT-EXERCISED line lock-forced).
- **Undo.** Revert the squash commit.

## Ruling: the #456 fix wave's changed line in stealth-check/t_abx.py (2026-12-26, #456, burn-down loop 6, r2 verifier)
- **What.** The fix wave for the empty `--only` value (2392cfa4) changes one line of `main()` in
  `stealth-check/t_abx.py`: `only = args.only.split(",") if args.only else []` becomes
  `only = args.only.split(",") if args.only is not None else []`. The r1 fix commit (2bf56117) added that line, so
  against the tests commit 65035faa it reads as an added line. The 23 removed or changed lines are the same set the
  r1 ruling above accepts. The fix wave adds 7 lines to `abx/tests/test_it_run.py` and removes none, and the branch
  has no merge commit (`evidence/issues/456-only-sigterm-ports/r2-verifier/tests-diff.txt`).
- **Ruling: accepted.** Without `--only`, `args.only` is None and the run still calls `run_checks()`. With
  `--only ''`, the value splits to `['']`, and the existing unknown-name check refuses it: `SETUP ERROR`, exit 2 after
  0.2 s, no Chrome (`r2-verifier/only-empty.txt`). No `check()` call, check condition or `ALL_CHECKS` entry changes.
  The full run at 1fffd083 reports the same counts as at 8fbe7299 (`r2-verifier/integration.txt`: `SUMMARY: 308
  PASS, 0 FAIL, 23 not exercised, 1623 INFO; exit 0`, each NOT-EXERCISED line lock-forced).
- **Undo.** Revert the squash commit.

## #456 review fix wave: a second SIGTERM no longer cuts `t_abx.py`'s cleanup short (2026-12-26, #456, burn-down loop 6, rvf1 coder)
- **What.** The first line of `main`'s `finally` in `stealth-check/t_abx.py` sets SIGTERM to `SIG_IGN` (fbe6986c),
  so a SIGTERM that arrives during the cleanup is ignored and the cleanup runs to its `run dir:` line. The tests
  commit (971ae7ac) adds a two-signal test and an autouse fixture to `abx/tests/test_it_run.py`. After each test,
  the fixture puts back the SIGTERM handler that the test process had before it.
- **Why.** A SIGTERM sent to the whole process group can reach the harness twice, once from the kernel and once
  forwarded by `uv run`. The second one raised `SystemExit` inside the cleanup and skipped `pkill -9`, the `--out`
  copies and the `run dir:` line (reviewer finding R456-1). The unit tests call `main` inside the pytest process, and `main` leaves `SIG_IGN` there once it
  returns (`rvf1-coder/sigterm-leak-after.txt`), so without the fixture that process would ignore SIGTERM for the
  rest of the run.
- **Evidence.** `evidence/issues/456-only-sigterm-ports/rvf1-coder/`: `double-sigterm-before.txt` (b1471d61, two
  signals: the stand-in Chrome still listening, no `--out` files), `double-sigterm-after.txt` (fbe6986c, one, two and
  three signals: nothing listening, all five `--out` files), `red.txt`, `unit.txt`, `sigterm-after-pytest.txt`.
- **Undo.** Revert fbe6986c and 971ae7ac.

## #475: the `type --settle` check takes its starting counts from the probe's last line before the last key (2026-12-26, #475, burn-down loop 6, rf1 coder)
- **What.** In `check_type_settle` (`stealth-check/t_abx.py`), `moved()` now compares the probe's mousemove, wheel and
  scroll counts in the page load's last line before the last key with its last line by the end of `type` (+300 ms).
  It compared the first line after the last key before (efa4b8fe). The check's name in `ALL_CHECKS` and at its
  `check()` call says so, and says the window ends 300 ms after `type` returns (nit V475-2). The call keeps its name
  as text, the form the open check-name PR (#480) gives every call.
- **Why.** In 10 of the 18 recorded settle runs, the first line after the last key came 202-219 ms after it. Input in
  that span reached both compared lines, and the check passed (verifier finding V475-1).
- **Evidence.** `evidence/issues/475-seven-missing-tests/rf1-coder/`: with the harness at 8ade3407, three mousemoves
  written into settle1's first line after the last key (219 ms after it) and into settle2's (5 ms after it) both pass
  the check (`repro-head.txt`). With the harness at efa4b8fe both fail, and all 18 recorded settle runs of six
  integration runs still pass (`repro-fixed.txt`). `unit.txt`: 1227 passed.
- **Tests.** Commit efa4b8fe adds 9 lines to `stealth-check/t_abx.py` and removes 8, all in the settle check that the
  tests commit (c2cbe625) added for #372: one `ALL_CHECKS` entry (2 lines), the `moved()` docstring's first line and
  body, and the name at the check's `check()` call (`rf1-coder/tests-diff.txt`). They need the next verifier's
  ruling. Against main the branch still only adds test lines.
- **Undo.** Revert efa4b8fe.

## Ruling: the #475 fix wave's changed lines in stealth-check/t_abx.py (2026-12-26, #475, burn-down loop 6, r2 verifier)
- **What.** The fix commit efa4b8fe adds 9 lines to `stealth-check/t_abx.py` and removes 8, all in the #372 settle
  check that the tests commit c2cbe625 added: its `ALL_CHECKS` entry and the name at its `check()` call (2 lines
  each), the first line of `moved()`'s docstring, and `moved()`'s body, which takes the starting counts from the load's
  last probe line before the last key instead of its first line after it. No `abx/tests` line changes, the branch has
  no merge commit, and against main 8cd9cdc3 the branch removes no test line
  (`evidence/issues/475-seven-missing-tests/r2-verifier/tests-diff.txt`).
- **Ruling: accepted.** The probe's `mmEv`, `wheels` and `scrolls` only count up within a page load
  (`stealth-check/www/probe.js` lines 27, 75 and 77), and the new starting line is posted no later than the old one.
  So the check fails wherever the old one failed, and it also fails on input sent before the old starting line was
  posted. Replayed on the recorded logs of 13 integration runs (39 settle runs), the starting line holds the same counts
  as the first and last lines after the last key in all 39. The check passes on all 13 runs, and 3 mousemoves added
  from the first line after the last key fail it in all 39 variants. The check before the fix (8ade3407) passes all
  39 (`r2-verifier/replay-r2-summary.txt`). The name at the `check()` call is `ALL_CHECKS[313]`, the only #372 entry
  (`r2-verifier/check-name.txt`).
- **Undo.** Revert efa4b8fe.

## #475: merge with the live t_abx.py run of the two new checks not exercised (2026-12-26, #475, burn-down loop 6, gatekeeper)
- **What.** The PR (#484) merges although no round ran `stealth-check/t_abx.py` live with its two new checks (the
  typed-URL headers of an `open` from a loaded page, and the `type --settle` input counts). The follow-up issue (#485)
  asks for one live run on main.
- **Why.** Every round's brief reserved `t_abx.py` for lane A's ports. The merge rule allows a not-exercised item once
  one follow-up issue names it. The checks' code passes on the recorded logs of 13 integration runs, and main's 8 nav
  and settle checks get the same status from the branch's harness in all 13.
- **Evidence.** `evidence/issues/475-seven-missing-tests/r2-verifier/replay-r2-summary.txt`, `r2-verifier/verdict.json`,
  `rebased-tests.txt`, `REPORT.md` ("Deferred").
- **Undo.** Revert the squash commit of the PR (#484), or fix the check that fails in the live run under the follow-up
  issue (#485).

## #461: `forward`, `tabs`, `wait --url`, `wait --ref --value` and the `sorted` mark are removed (2026-12-26, burn-down loop 6, r1 coder)
- **What.** abx no longer has the `forward` and `tabs` commands, the `wait --url` and `wait --ref --value` options, or
  the `sorted <value>` state that `snapshot` printed on a sorted column or row header. Each is now an argparse usage
  error (exit 2). In `abx/abx/cli.py`, `cmd_tabs` and `cmd_forward` go, and `step_history` becomes `cmd_back` with
  `previous_entry`. `cmd_wait` loses its url and value branches, and `Tab.location` loses the `wait` parameter that
  only the url branch passed. In `abx/abx/page.py`, `has_value`, `HEADERS`, `SORTS`, `Tab.sorts` and the `sort` carry
  in `format_snapshot` go. The skill text, the `--help` lines, the README rows, the `DESIGN-abx.md` entries and the
  `aria-sort` clause of TELLS B13 go with them; `abx/tests/CONTRACT.md` has no entry for any of the five. Kept:
  `wait --gone`, `wait --ref --state`, `drag`, `type --settle`, and the grid row range with `HOLDER_JS`, `_holder`
  and `_attrs`.
- **Why.** The issue's reason: loop 5 added these for needs nobody had met on a real site. The usage log
  (`~/.abx/runs`) holds 54 real commands, all from before loop 5, and `back` itself has 0 uses. Each has a second
  route to the same result, and each costs skill words that every agent reads. Two independent reviewers
  (2026-12-22) agreed on the removals, and the owner accepted them on 2026-12-25.
- **Decisions made without the user.**
  - In `stealth-check/t_abx.py`, the nine slots that the removed checks free in `ALL_CHECKS` take the nine names
    that ended the list (the drag checks, #347). Only those nine call sites change index; every other name keeps its
    index. A renumbering of every later name would touch about 80 call sites that the check-by-name change (#374,
    PR #480) also rewrites. An open PR that appends names would then merge without a conflict and report under
    shifted names. With the list's end moved, it conflicts there. `r1-coder/relist.py` made the move and asserted
    that each of the 275 constant-index call sites reads the same name as before, or the rewritten check's new name.
  - Two #353 checks stay, rewritten. The rows check (Points values after one and two clicks on the header) proves
    the route the issue names in place of the mark: read the first rows with `text`. The form check proved that
    `HOLDER_JS` climbs out of a `<form>` whose controls shadow `parentNode` and `shadowRoot`; it now reads the row
    range. For that, `table.html?form=` makes the Season scoring table set `aria-rowcount`, so the row-count read
    climbs out of the form to the Players grid. Only the check of the mark itself goes.
  - The tabs-journey chain check reads each click's `url=` line where it read `abx tabs`'s `(current)` marker.
  - The pages only removed checks loaded go: `hist-a.html` to `hist-c.html`, `tabs2.html` and `tabs3.html`.
    `tabs.html` loses the link that started the tab chain (#350), and `spinner.html` its Sort by price link and
    pushState, which only `wait --url` used.
- **Tests.** The tests commit (ddbb02dc) adds `abx/tests/test_removed_commands.py` and moves the `back` case of
  `test_forward.py` to `test_back_close.py`. The fix commit after it deletes and changes test lines in
  `abx/tests/test_forward.py`, `test_tabs.py`, `test_wait_gone_url.py`, `test_wait_state.py`, `test_snapshot.py` and
  `stealth-check/t_abx.py`, each listed with its reason under "Deleted and changed tests" in
  `evidence/issues/461-remove-five-features/REPORT.md`. They need the r1 verifier's ruling.
- **Evidence.** `evidence/issues/461-remove-five-features/r1-coder/`.
- **Undo.** Revert the squash commit.

## Ruling: the #461 removed and changed test lines (2026-12-26, #461, burn-down loop 6, r1 verifier)
- **What.** The tests commit ddbb02dc only adds lines (`test_removed_commands.py`, and the `back` case moved into
  `test_back_close.py`). The fix commit e45bd795 deletes `abx/tests/test_forward.py` and `abx/tests/ax_table.json`,
  deletes the #350 tests of `test_tabs.py` (its #34 and #146 tests stay unchanged), the #353 block of
  `test_snapshot.py`, the `--url` tests of `test_wait_gone_url.py` and the `--value` tests of `test_wait_state.py`;
  it drops the `--url` and `--value` cases of four parametrized tests, the `sorts` stub of one fake tab, and the
  matching docstring words. In `stealth-check/t_abx.py` it deletes `check_forward`, `check_tabs` and nine
  `ALL_CHECKS` names, and rewrites seven checks. The branch has no merge commit, and the commit after e45bd795
  (274d706c) touches evidence only (`evidence/issues/461-remove-five-features/r1-verifier/tests-diff.txt`).
- **Ruling: accepted.** Each deleted test or check asserts only a command, option or output the issue removes, and
  each removed option is now a usage error that `test_removed_commands.py` asserts (exit 2, argparse's own message).
  The dropped parametrized cases still exit 2 on the branch. The one `back` case in `test_forward.py` moved
  unchanged in substance to `test_back_close.py` before the file went. The rewritten checks keep their kept-behaviour
  conditions: the `--gone` and `--state` halves are unchanged; the tabs-journey check reads each click's `url=` line
  where it read `abx tabs`; the form check reads the row range, and a `HOLDER_JS` mutant still fails it
  (`r1-coder/mutant-form-check.txt`). An independent pairing of every `ALL_CHECKS[n]` call site before and after
  the fix commit finds 283 that read the same text and 3 that read a rewritten name, with nothing else moved
  (`r1-verifier/check-ids.txt`). The full integration run at 274d706c passes every check except one strip check
  that then passes 3 of 3 repeats (`r1-verifier/integration.txt`, `r1-verifier/strip-repeat-{1,2,3}.txt`).
- **Undo.** Revert the squash commit.

## #460: named profiles are removed, and `ABX_PORT` alone keeps the wrong-profile warning (2026-12-26, burn-down loop 6, r1 coder)
- **What.** abx no longer has the `--profile NAME` flag, the `ABX_PROFILE_NAME` variable or the
  `$ABX_HOME/profiles.json` lookup. `abx --profile x snapshot` is an argparse usage error (exit 2, before any run
  starts). `ABX_PROFILE_NAME` is ignored: no code reads it or `profiles.json`. `cli.profile_settings` reads only
  `ABX_PROFILE` and `ABX_PORT`, and the agent name is `ABX_AGENT` or `main`. `Run.any_profile` goes, so with
  `ABX_PORT` alone abx compares the running Chrome's profile with the default `~/.agent-chrome` and warns on a
  mismatch. abx adds no refusal to launch. The warning's hint drops `profiles.json`. `stealth-check/t_profiles.py`
  goes, with the skill sentence, the README rows and paragraph, the `DESIGN-abx.md` entries and the named-profile
  clause of TELLS A7. Kept: the refusal of the everyday Chrome's data dir, the numeric check on `ABX_PORT`, the
  empty-dir check and the warning line.
- **Why.** The issue's reason: no `profiles.json` exists on the owner's machine 18 days after named profiles merged
  (PR #63), and the usage log (`~/.abx/runs`, 54 commands) shows none of the three named routes. Two independent
  reviewers (2026-12-22) agreed to remove them, and the owner accepted on 2026-12-25. With the `ABX_PORT`-alone
  exemption, a user who set the port and forgot the dir reached a Chrome with other logins and saw no warning.
- **Decisions made without the user.**
  - `--profile` is a usage error with argparse's own message, because the flag no longer exists, and
    `ABX_PROFILE_NAME` is an ignored variable. The issue allowed either for each; a refusal of the variable would
    need code that reads it.
  - The fake-Chrome fixtures in eleven test files gain one added line each (two in `test_paced_refusal.py`):
    `monkeypatch.setattr(chrome, "user_data_dir", lambda port: None)`. These fixtures set `ABX_PORT` alone, so the
    exemption kept `check_profile` from running `lsof` and `ps`. Without it, `lsof` finds the pytest process on the
    fake server's port, its command line has no `--user-data-dir`, and six tests failed on the warning line
    (`r1-coder/unit-before-stubs.txt`). The stub fakes the Chrome's profile as the fixtures already fake `ensure`.
    The docstring of the `test_challenge_count.py` fixture loses its sentence saying that `ABX_PORT` alone keeps the
    profile check off the port.
  - `t_profiles.py` goes whole. Unit tests cover its kept-behaviour checks (the warning, the everyday-dir refusal);
    no integration check replaces it. The end-to-end proof of `ABX_PORT` alone is a main-against-branch run on a
    throwaway Chrome (`r1-coder/port-alone.txt`).
  - The dated pages under `docs/` and the loop walkthrough keep their named-profile text, because each describes
    the project at a date. The lane instructions in `dev-skills/devel-loop-workflow/scripts/burn-down.js` still
    name `t_profiles.py`; workflow files change through the Learning review, so the coder proposes an issue.
- **The port range issue (#238) and the `~name` crash issue (#239).** Both stay open. The port range check still
  applies to `ABX_PORT`; its `profiles.json` port half no longer applies, and neither do its two review nits: the
  `ABX_PROFILE_NAME` case of `test_relative_dir_is_taken_from_the_working_directory` (RV2-1) is gone, and
  `profile_settings` has one branch, so `profile` is always a str before `Path()` (RV2-2). The `~name` crash (#239)
  still applies to `ABX_PROFILE`; its `profiles.json` `dir` half no longer applies. The PR closes the `lsof` call
  without `-b` in `t_profiles.py` (#241), which concerns only the deleted script.
- **Tests.** The tests commit (df4343d2) only adds lines. The fix commit after it deletes and changes test lines in
  `abx/tests/test_profiles.py`, `test_it_scripts.py`, `test_challenge_count.py` (the fixture docstring) and ten
  other files' environment clearing (`ABX_PROFILE_NAME` dropped), and deletes `stealth-check/t_profiles.py`, each
  listed with its reason under "Deleted and changed tests" in `evidence/issues/460-remove-named-profiles/REPORT.md`.
  They need the verifier's ruling (r1).
- **Evidence.** `evidence/issues/460-remove-named-profiles/r1-coder/`.
- **Undo.** Revert the squash commit.

## Ruling: the #460 removed and changed test lines (2026-12-26, #460, burn-down loop 6, r1 verifier)
- **What.** The tests commit df4343d2 only adds lines. The fix commit bd465fe5 is the only later commit that touches
  tests (c30e043b is evidence only, and the branch has no merge commit;
  `evidence/issues/460-remove-named-profiles/r1-verifier/tests-diff.txt`). It deletes `stealth-check/t_profiles.py`
  and, in `abx/tests/test_profiles.py`, the `registry` helper and the 12 tests whose every case sets a named
  profile; it drops the named case of three parametrized tests (non-numeric port, relative dir, empty dir), deletes `test_mismatch_prints_a_warning` and `test_abx_port_alone_means_whatever_chrome_is_on_that_port`,
  and renames `test_no_name_keeps_the_defaults`. It removes `ABX_PROFILE_NAME` from the environment clearing of ten
  fixtures, drops `t_profiles.py` from `test_it_scripts.py` (and renames its docs test), and shortens one fixture
  docstring in `test_challenge_count.py`. The `chrome.user_data_dir` stubs in eleven fixtures are added lines.
- **Ruling: accepted.** Each deleted test or case asserts only `--profile`, `ABX_PROFILE_NAME` or `profiles.json`,
  which the issue removes, and the issue lists `t_profiles.py` for removal. Kept behaviour keeps a test: the warning
  with `ABX_PROFILE` and `ABX_PORT` (the issue's required rewrite of `test_mismatch_prints_a_warning`) and with
  `ABX_PORT` alone are the two cases of `test_a_chrome_with_another_profile_on_the_port_prints_the_warning`, which
  asserts the whole line where the old test asserted three substrings; the exit 2 before Chrome is touched moved to
  `test_the_everyday_chrome_dir_exits_2_before_chrome_is_touched`; the non-numeric, relative-dir and empty-dir tests
  keep their `ABX_PORT`/`ABX_PROFILE` cases. `test_abx_port_alone_means_whatever_chrome_is_on_that_port` asserts the
  exemption the issue deletes. The environment-clearing lines name a variable no code reads. The kept checks of the
  deleted `t_profiles.py` (the warning from a real Chrome's `ps` line, the everyday-dir refusal with no Chrome
  started) ran end to end on throwaway Chromes, main against the branch (`r1-verifier/repro.txt`, cases 1, 4, 7).
  Unit suite at c30e043b: 1178 passed (`r1-verifier/unit.txt`).
- **Undo.** Revert the squash commit.

## #460: a listener that is not Google Chrome has no known profile (2026-12-26, #460, burn-down loop 6, rf1 coder)
- **What.** `chrome.parse_user_data_dir` returns the default data dir for a command line without `--user-data-dir`
  only when the text before its first ` -` ends in `/Contents/MacOS/Google Chrome`. Any other program gives `None`,
  so `Run.check_profile` adds no line. `user_data_dir` and `profile_pid` read that `None` as an unknown dir.
- **Why.** The round 1 verifier found that with `ABX_PORT` alone pointed at a forwarder to a Chrome running
  `~/.agent-chrome`, the branch warned that the everyday Chrome's data dir runs there, where main printed nothing
  (finding V460-1, `r1-verifier/repro.txt` case 10). abx read the forwarder's own command line as Chrome's and took
  the missing flag for the default dir. Google Chrome with no flags does run the default dir: the everyday Chrome's
  browser process on this Mac has the command line `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`
  and nothing more (`rf1-coder/chrome-argv0.txt`).
- **Decisions made without the user.**
  - Another Chrome build without the flag (Canary, Beta, Chrome for Testing) also gives `None`. Their default data
    dirs differ from Google Chrome's, so the old answer named the wrong dir for them too.
  - The `chrome.user_data_dir` stubs that round 1 added to the fake-Chrome fixtures stay. Their six failures without
    the stubs (`r1-coder/unit-before-stubs.txt`) were this fault: the listener there is the pytest process. With the
    fix, the eleven fixture files pass without the stubs (`rf1-coder/no-stubs.txt`: 148 passed; 6 failed before the
    fix). The stubs keep those tests from calling `lsof` and `ps`, as the fixtures' fake `ensure` keeps them from
    starting Chrome.
  - A listener with `--user-data-dir` in its command line keeps that dir whatever the program, as before.
- **Tests.** The test commit 24fe1134 only adds lines (one parametrized test in `abx/tests/test_profiles.py`), so it
  needs no ruling.
- **Evidence.** `evidence/issues/460-remove-named-profiles/rf1-coder/`.
- **Undo.** Revert the squash commit.

## `abx type` refuses by Unicode category, so characters newer than Python's tables type (2026-12-08, #279, burn-down loop 4, r1 coder)
- **What.** `key_for_char` (`abx/abx/human.py`) refuses a character whose category is Cc, Cf, Cs, Co, Zl or Zp
  (control, format, surrogate, private use, line and paragraph separators) instead of one `str.isprintable()` rejects
  unless it is a space separator. The one difference is category Cn, every code point the running Python's Unicode
  tables do not know: it is now typed like 😀 (one keyDown with `text`, `code ""`, keyCode 0) instead of refused.
  Measured over all 1,114,112 code points on CPython 3.11 (Unicode 14.0), 3.13 (15.1) and 3.14 (16.0): only Cn
  changes, and only from refuse to accept (`evidence/issues/279-type-unknown-unicode/r1-coder/predicate-diff.txt`,
  `other-pythons.txt`). No new CDP method and no new event shape.
- **Why.** Python's tables lag Chrome's: CPython 3.13 refused U+1FAE9 🫩 (Unicode 16) and the riyal sign U+20C1
  (Unicode 17), and 3.11 also refused 2022 emoji such as U+1FA77 (`r1-coder/categories.txt`); Chrome 158 inserts
  U+1FAE9 and U+20C1 as typed (the `stealth-check/t_abx.py` check "type: emoji and symbols newer than Python's
  Unicode tables land as trusted insertText, keydowns with no key (#279)"). The refusal said "not a single printable
  character", which was false, so an agent would strip text the user asked for.
- **Tradeoff accepted.** Python cannot tell a character assigned after its tables from one never assigned, so Cn also
  lets through the 66 noncharacters (U+FFFE, U+FDD0...) and code points unassigned in every version. abx types them
  as asked rather than refuse. Rejected: shipping newer tables (a `unicodedata2` dependency to keep current for one
  check); refusing noncharacters by number (a guard for text no agent has been seen to send).
- **Undo.** Restore main's condition `not (ch.isprintable() or unicodedata.category(ch) == "Zs")`, or revert the
  squash commit.

## Test-change ruling: `test_separators_surrogates_and_private_use_raise` escapes only (2026-12-08, #279, burn-down loop 4, rvf1 verifier)
- **What.** Review fix wave 1 (commit 5c27cbca) changed one test line after the tests commit 0ab79a67:
  `abx/tests/test_human.py:291`, the parametrize list of `test_separators_surrogates_and_private_use_raise`, now
  writes U+2028, U+2029 and U+E000 as `"\u2028"`, `"\u2029"`, `"\ue000"` instead of the raw invisible characters.
  Ruled **accepted, encoding-only**: `ast.literal_eval` of the list gives the same four values before and after
  (U+2028 Zl, U+2029 Zp, U+D83D Cs, U+E000 Co), the test body is unchanged, and it is the only removed or changed
  test line on the branch (`evidence/issues/279-type-unknown-unicode/rvf1-verifier/r2-encoding-check.txt`,
  `rvf1-verifier/tests-untouched.txt`). The other fix-wave test lines are additions
  (`test_noncharacter_claims_no_key_on_every_python`) and need no ruling.
- **Why.** Review finding R2: the raw characters rendered in `gh pr diff` as two spaces and an empty string, which
  read as the opposite of what the test asserts. The escaped line is ASCII-only and renders as written.
- **Undo.** Put the raw characters back; behaviour is identical either way.

## Gatekeeper closes review round 2's two doc findings itself (2026-12-08, #279, burn-down loop 4, gatekeeper)
- **What.** r2-review left two should-fix findings, both in text the gatekeeper writes, with the loop under its cap.
  R2-1: the test-change ruling above quoted the raw U+2028, U+2029 and U+E000 it says were replaced; it now shows the
  ASCII escapes, and no raw Zl, Zp or Co code point is left in this file
  (`evidence/issues/279-type-unknown-unicode/gk/decisions-ascii-check.txt`). R2-2: REPORT.md and the PR body were
  stale; both are rewritten from every round's verdict. The ruling's substance is unchanged. R2-3 (raw U+20C1 in
  three test lines, a nit) is left as is, since escaping it would be a changed test line needing its own ruling.
- **Why.** Both fixes are docs and evidence, not product or test code, and the gatekeeper rewrites REPORT.md and the
  PR body in every case. A fresh coder, verifier and reviewer round for them would re-check text the gatekeeper
  verifies mechanically.
- **Undo.** Revert the gatekeeper commit; the product and test code are unchanged by it.

## The type-unicode integration check passes its name as text (2026-12-26, #279, burn-down loop 6, c2 coder)
- **What.** The integration check for characters newer than Python's tables (#279) in `stealth-check/t_abx.py` now
  passes its name as text: `check("type: emoji and symbols newer than Python's Unicode tables land as trusted
  insertText, keydowns with no key (#279)", …)` (commit fc72c226). It read `ALL_CHECKS[186]` before. The merge of
  `origin/main` (6fc603a9, main at c47404ed) keeps main's `ALL_CHECKS` names in their places and appends this
  check's name after main's last one, at index 305, so no index that main's checks read moves. A new unit test,
  `abx/tests/test_it_check_sites.py`, counts a name read by index and a name passed as text as one call site each,
  and fails when one name has two.
- **Why.** Main gives `ALL_CHECKS[186]` to the challenge-title check (#280)
  (`evidence/issues/279-type-unknown-unicode/gk-loop5/index-collision.txt`). The loop-6 brief says the change that
  looks checks up by name (#374) has merged. On main at c47404ed it has not: its PR (#480) is open, and main's calls
  still read by index. `check()` on main already takes the name as text, so the call works on main as it is and
  under that PR's convention. With the name left in its old place, ahead of main's names, main's `ALL_CHECKS[186]`
  read would report this check's name too. `test_it_check_ids.py` passes that tree, and the new test fails it
  (`evidence/issues/279-type-unknown-unicode/c2-coder/red-naive-merge.txt`). Once the by-name PR merges, its
  `test_it_check_ids.py` also counts names passed as text and covers the new test.
- **Tests.** Two test changes wait for this round's verifier to rule: the changed `check()` line (fc72c226) and the
  `ALL_CHECKS` conflict resolution in the merge (`evidence/issues/279-type-unknown-unicode/c2-coder/tests-untouched.txt`).
  The new test file adds lines only.
- **Undo.** Revert the two commits and change the call back to an index read, `ALL_CHECKS[305]` on main at c47404ed.

## Test-change ruling: the type-unicode check passes its name as text, and its list entry moves to the end (2026-12-26, #279, burn-down loop 6, r4 verifier)
- **What.** Two test changes after the tests commit 0ab79a67 are ruled **accepted**. First, the type-unicode
  integration check in `stealth-check/t_abx.py` (#279) passes its name as text instead of reading `ALL_CHECKS[186]`
  (commit fc72c226). Second, the merge of `origin/main` (6fc603a9) moves that check's `ALL_CHECKS` entry from the
  conflict, ahead of main's names, to the end of the list, at index 305.
- **Why.** The check keeps the same name and the same condition. Before fc72c226, `ALL_CHECKS[186]` resolved to the
  #279 name. At HEAD, the text equals `ALL_CHECKS[305]` character for character, and the condition, detail and design
  arguments are identical by `ast.dump` (`evidence/issues/279-type-unknown-unicode/r4-verifier/check-call-ruling.txt`).
  The list entry's text did not change. At HEAD, `ALL_CHECKS` is main's 305 names in main's order plus that one name,
  and the 273 index reads match main's (`r4-verifier/allchecks-main-vs-head.txt`). With the name left at index 186,
  main's challenge-title check (#280) would report the #279 name, and the new `abx/tests/test_it_check_sites.py`
  fails that tree (`r4-verifier/new-test-red-on-naive-merge.txt`). The integration run at HEAD reports the check under
  its own name (`r4-verifier/integration-branch.txt`). The new test file adds lines only and needs no ruling.
  The tests diff is `r4-verifier/tests-untouched.txt`.
- **Undo.** Change the call back to `check(ALL_CHECKS[305], ...)` on main at c47404ed; the list entry stays at the end.

## Gatekeeper merges #279 with the lock-forced checks not exercised and no follow-up issue (2026-12-26, #279, burn-down loop 6, gatekeeper)
- **What.** PR #302 merges with no follow-up issue. Two not-exercised items are counted as needing none. First, the
  prerender check is one of the 20 lines `t_abx.py` reports NOT-EXERCISED because the screen was locked, on main and
  on the branch alike, so it is treated like the focus checks a locked screen forces. Second, rvf1-verifier2 did not
  rerun the integration or main-vs-branch runs after a wave that changed only `DECISIONS.md` and evidence;
  r4-verifier's runs at e4a54f31 count for the merged code, since the product and test files are the same
  (`evidence/issues/279-type-unknown-unicode/gk-loop6/spot-check.txt`, `r4-verifier/main-vs-branch.txt`).
- **Why.** The diff touches no prerender, launch or focus code, and nothing a rerun could check changed since e4a54f31.
- **Undo.** File the follow-up issue: one unlocked `t_abx.py` run on main covers the prerender and focus checks.

## `back` waits until the page being left stops answering as itself, then settles (2026-12-06, #171, burn-down loop 4; r1 coder, rewritten in fix wave 1)
- Changed in burn-down loop 5 (the c2 coder entry below): the wait reads `[performance.timeOrigin, location.href]`,
  runs only for a back to another URL, and comes after a first settle. The claim below that every other case takes about main's time did not hold
  for an opaque-origin `#below` back, an entry an opaque-origin page pushed with its own URL, or an iframe's entry.
- What: `cmd_back` reads `[performance.timeOrigin, navigation.currentEntry.key]` in the isolated world before
  `Page.navigateToHistoryEntry`. Then, for at most 10 s, it waits while the page still answers with that value and
  `Page.getNavigationHistory` still points at the previous entry, and then runs the normal settle. No new CDP method and
  no TELLS change: both reads were already allowed, the page cannot see an isolated-world read, and the history read
  is browser-side. t_abx.py gains two checks: back to a no-store page Chrome must fetch again (the issue's route; r1)
  and back from `www/backframe.html` (V1).
- Why: Chrome answers `navigateToHistoryEntry` when it takes the back. It holds protocol messages to the page only
  once the navigation has started, and that is after every frame's `beforeunload`. Until then the page being left
  answers reads. With a main-frame `beforeunload`, a read sent 3 ms after the answer came back from the page being left
  at 6 ms (0 ms handler) and at 1.504 s (1500 ms handler) (`evidence/issues/171-back-slow-url/r1-verifier/pending-probe-v.jsonl`).
  There settle still landed right (15/15, `r1-verifier/main-vs-branch.txt`), because the handler blocks the page's own
  thread and its next poll is held until the commit. A cross-site iframe runs its `beforeunload` in its own process,
  so the page stays free, calm and `complete`, and settle stopped on it after about 0.9 s. `back` printed the url= of the
  page it left in 6/6 runs at 1500 and 3000 ms (`r1-verifier/repro-iframe-*.jsonl`; again at efd5e81 in
  `rf1-coder/repro-iframe-before.jsonl`), and the tab reached the previous page seconds later. The r1 entry said settle
  "never reads the old page", from a probe page with no `beforeunload`; that was wrong (r1-verifier V2).
- Signals, Chrome 158 (`rf1-coder/entry-probe.jsonl`): `currentIndex` points at the target entry from the answer on,
  and at the page being left again once Chrome drops the back ("Leave site?" dismissed: 7, then 6, then 7 at 0.63 s).
  `navigation.currentEntry.key` is readable in the isolated world. It changes on a same-document back to an entry
  with the same URL, where timeOrigin and href do not (samepush). It is null on an opaque-origin page (data:), where
  timeOrigin still changes (`rf1-coder/entry-probe-opaque.jsonl`). A read that fails means the document went away at
  the commit, so it ends the wait at once. Waiting one more poll cost 0.2 s on the issue's route
  (`rf1-coder/main-vs-branch-3e7730f.txt`).
- Not chosen: a larger `nav_s`. Settle measures it from its first poll, so a fast back/forward-cache back would always
  wait it out (the issue says so).
- Main vs branch (`rf1-coder/main-vs-branch.txt`, `rf1-coder/main-vs-branch-v.txt`): V1 went from 0/3 to 3/3 right
  url=. Every other case (the issue's route, main-frame `beforeunload` 0/1.5/3 s, slow body, "Leave site?" dismissed,
  same-URL entry, `#hash`, back/forward cache) prints the same url= as main in about the same time. The
  back/forward-cache back is 0.3 s faster (1.48 to 1.19 s).
- Fix wave 2 (`rf2-coder/main-vs-branch.txt`, the r2 verifier's `repro_r2.py` on both trees): a previous entry
  that now answers 204 ends the wait the way "Leave site?" does, and back prints the page it stayed on in 1.19 s, as
  main does. A back from an opaque-origin (data:) page takes 1.2 s. The bound: with a 12 s iframe `beforeunload`,
  back waits 10 s and prints the page it left at 11.3 s, the same url= main prints at 1.15 s.
- Kept from r1: `no-store` alone is restored from the back/forward cache on Chrome 158 (1 GET), so `www/back.html`'s
  "Next page" sets a cookie and Chrome must fetch the page again (`r1-coder/probe-r0/README.txt`).
- Found along the way (r1, still true): a previous page slower than 15 s makes `back` exit 3 with "page not
  responding". The held read reaches `CDP.send`'s 15 s timeout (`r1-coder/repro-main.jsonl`, 17 s row). It is out of
  scope and proposed as a new issue.
- Undo: revert the fix commit (`abx/abx/cli.py`); `test_back_commit.py` and the V1 t_abx check then fail.

## Test-change ruling, #171 r1 verifier (2026-12-06, burn-down loop 4)
- `git log -p --first-parent --no-merges f97a3a2..HEAD -- abx/tests stealth-check/t_abx.py` is empty: no test line
  was removed or changed after the tests commit. The one later change to a test fixture, `stealth-check/server.py` in
  54f8966, moves the `nostore` route's inline comment to the usage line; the code is byte-for-byte the same
  (`evidence/issues/171-back-slow-url/r1-verifier/tests-diff.txt`). Ruled: accepted, nothing weakened.

## #171 c2 coder: merge with main; `back` settles first and waits only for a back to another URL (2026-12-19, burn-down loop 5)
- **Merge.** `origin/main` (`7b34b0c`) was merged into the branch (`e33022b`). Five files conflicted, and each
  resolution keeps both sides. `cmd_back` paces on the previous entry's domain and reads the history again inside the
  act (#275, R106-1), then waits for the back to commit (#171). `t_abx.py` keeps main's checks in place. The two #171
  check names move to the end of `ALL_CHECKS` (235 and 236), and their calls run after main's. `server.py` sends the
  `nostore` header beside main's `.csv` headers. `DESIGN-abx.md` and this file keep both texts. The unit suite passed
  927 on the merge (`evidence/issues/171-back-slow-url/c2-coder/pytest-merge.txt`).
- **What changed (RV2-1).** The wait now reads `ENTRY_JS = [performance.timeOrigin, location.href]` (the issue's
  proposed fix) and runs only when Chrome's history lists the previous entry under another URL than the current one.
  The navigation API key is no longer read. `back` settles first and waits only if the page still answers as before
  and the back is still pending; after the wait it settles again. The 10 s bound counts from the back.
- **Why.** The r2 reviewer found that a same-page `#below` back on an opaque-origin page (`Content-Security-Policy:
  sandbox`) waited out the 10 s bound: there `navigation.currentEntry` is null and the document stays, so the old
  `ENTRY_JS` read the same value after the commit. The c2 coder found two more backs that waited out the bound for the
  same reason: an entry an opaque-origin page pushed with its own URL, and an iframe's entry after a click inside the
  iframe on a normal origin. Main printed the right url= in 1.1 s in all three. The branch at `e33022b` took
  11.1-11.2 s (`c2-coder/repro-main.jsonl`, `c2-coder/repro-before.jsonl`, rows P, Q and F). A back to an entry with
  the same URL prints the same url= whether it has committed or not, so it skips the wait. Any other back changes the
  URL the page shows when it commits. `timeOrigin` stays for a back that lands on a new document at the URL it left:
  a sign-in page that sends the signed-in user on to the page being left (row R; main and the branch print the
  account page in 1.1-1.2 s).
- **Why settle first.** On the issue's own route the branch at `e33022b` took 3.16-3.18 s and main `7b34b0c`
  2.86-2.87 s (`c2-coder/repro-before.jsonl`, `c2-coder/repro-main.jsonl`, rows A). At the r3 verifier's run both took
  about 3.2 s. A trace of each CDP call of `back` shows why (`c2-coder/trace-a/`). Chrome holds the first read until
  the back commits, 2.03-2.04 s after it starts, on every tree (`trace-a/summary.txt`). On main that read is settle's
  first poll, and `back` ends 0.68-0.69 s after the commit. At `86fc4b9` it was the wait's read, and settle then
  started with its 0.3 s sleep, so `back` ended 1.01-1.02 s after the commit. With settle first, the held read is
  settle's poll again: 0.71 s after the commit, and `back` takes 2.86-2.88 s (`trace-a/settle-first.jsonl`).
- **Not chosen.** The reviewer's fix, adding `location.href` to the old `ENTRY_JS`, ends the wait for the opaque-origin
  `#below` back only; the same-URL and iframe backs still wait out the bound. A `gone` hook in `Tab.settle`, under
  which a poll counts only once the page has left, gives the same timing. It needs a new argument through
  `Run.settle` and changes the `settle` fakes in `test_back_close.py` and `test_settle.py`.
- **Residual.** If Chrome starts holding the page's calls in the few milliseconds between settle's last poll on the
  page being left and the next read, that read returns the new page once the back commits, and `back` prints its url=
  without a second settle. Main prints the same url= in that case without settling the new page either. Not observed.
- **Tests.** `test_back_commit.py` gains three tests: the opaque-origin `#below` back, a back that changes nothing the
  page shows, and the sign-in back. The first two failed at `e33022b` (`c2-coder/red.txt`, 11.07 s each). Each
  condition of the wait has a test that fails without it (`c2-coder/mutants.txt`).
- **Test lines changed (ruling pending: the next verifier rules them).**
  - The merge `e33022b` changes two lines of `stealth-check/t_abx.py`: `ALL_CHECKS[131]` and `[132]` become `[235]` and
    `[236]`, because main's new checks took positions 131 onward. The two names moved to the end of the list unchanged.
    The merge also adds four lines to the fake Chrome in `test_back_commit.py`: it answers `cli.AGE_JS` and
    `cli.TRANSFER_JS`, which main's `check_status` reads (#285). Evidence: `c2-coder/remerge-diff-tests.txt`.
  - Commit `9f7e722` changes the fake's history in `test_back_commit.py`: with `same_doc` it lists the previous entry
    under L's URL, as Chrome lists an entry the page pushed with its own URL (`rf1-coder/entry-probe.jsonl`, case
    `samepush`, entries 5 and 6). One code line changed (split over two) and one docstring line changed. The existing
    same-URL test keeps its assertions and passes before and after the fix.
- **Undo.** Revert the fix commit; the opaque-origin `#below` test and the test of a back that changes nothing the
  page shows then fail.

## Ruling: the #171 c2 fix wave changes five test lines (2026-12-19, burn-down loop 5, r4 verifier)
- **What.** After tests commit `f97a3a2`, the branch changes test lines in two places
  (`evidence/issues/171-back-slow-url/r4-verifier/tests-diff.txt`). (1) The merge of `origin/main` `7b34b0c`
  (`e33022b`) moves the two #171 check names in `stealth-check/t_abx.py` from the middle of `ALL_CHECKS` to its end,
  with the text unchanged, changes `check(ALL_CHECKS[131], …)` and `check(ALL_CHECKS[132], …)` to `[235]` and `[236]`,
  and moves the two check calls after main's. It also adds four lines to the fake Chrome in `test_back_commit.py`.
  (2) Commit `9f7e722` changes one docstring line and one code line of that fake: with `same_doc`, its history lists
  the previous entry under L's URL instead of S's.
- **Ruling: accepted.** No check loses a condition. At the branch head `ALL_CHECKS` holds 237 names; indices 235 and 236
  are the two #171 names, and main's checks hold 131 and 132 (`r4-verifier/all-checks-index.txt`). The fake's new
  history line matches Chrome: an entry a page pushed with its own URL is listed under that URL
  (`rf1-coder/entry-probe.jsonl`, case `samepush`, entries 5 and 6 both `back.html?next&ep=samepush`). The same-URL
  test keeps its assertions, and removing the same-URL gate from `cmd_back` makes it fail (`c2-coder/mutants.txt`).
  The four added lines answer reads main's `check_status` makes.
- **Undo.** Revert the #171 squash commit.

## `back` settles again only when the back commits or drops within 10 s (2026-12-19, burn-down loop 5, #171 review fix wave 1)
- **What.** `Run.settle` returns the note it printed (`settle: cycling …` or `settle: timeout`), or None. If the wait
  sees the page leave, or Chrome drop the back, before 10 s from the back, `back` removes the first settle's note and
  settles again. If the 10 s pass with the back still pending, `back` stops waiting and settles no more: it prints
  the page being left with that note. The same-URL gate moves from `pending()` to its one caller, and the wait reads
  `pending()` once per 0.2 s poll. The other callers of `Run.settle` ignore its return value.
- **Why.** The r3 reviewer found two faults (`evidence/issues/171-back-slow-url/r3-review/verdict.json`). First, the
  first settle's note about the page being left stayed beside the url= of the page gone back to: a carousel's
  `settle: cycling` hint printed for a static page in 2 of 3 runs on Chrome (RV3-1, `r3-review/carousel-branch.txt`).
  Second, when that settle used up 10 s on a page that never calms, a second settle ran on the same page: `back`
  took 20.6 s and printed `settle: timeout` twice, where main takes 10.3 s and prints it once (RV3-2,
  `r3-review/never-calm.txt`).
- **Evidence.** In `rvf1-coder-loop5/`: both review tests fail at `51d0b06` (`red.txt`), and each condition of the
  wait fails a test without it (`mutants.txt`). The reviewer's harnesses at `20b3d15`: the carousel back prints `url=`
  of the page gone back to with no note in 3 of 3 runs (`carousel-branch.txt`); the fake never-calm back takes
  10.29 s with one timeout line (`never-calm.txt`). The 10 s bound case (row M) takes 10.24 s, down from 11.13 s at
  `51d0b06` (`regress/main-vs-branch.txt`, `../r4-verifier/regress/main-vs-branch.txt`).
- **Not chosen.** The reviewer's fix, deleting every line printed after the first settle (`7577dcf`), also deletes a
  `dialog:` line: `on_dialog` runs inside any CDP call, so a dialog abx answers during the first settle or the wait
  prints its line there. A test of that fails at `7577dcf` and passes at `51d0b06` (`red-dialog.txt`,
  `dialog-at-51d0b06.txt`).
- **Tests.** `test_back_commit.py` gains three tests, added lines only, so no ruling is needed (`tests-diff.txt`).
- **Undo.** Revert the two fix commits; the three new tests then fail.

## #171 loop 6 coder: merge with main; `back` stops waiting once Chrome's current entry has another URL (2026-12-26, burn-down loop 6, c2-coder-loop6)
- **Merge.** `origin/main` (`6d416c4f`) was merged into the branch (`e0365fc1`). Four files conflicted, and each
  resolution keeps both sides.
  - `cmd_back` keeps main's `previous_entry` read after the pacing wait and its "no previous page in this tab"
    refusal (#461), and main's `ready_tab` call for a tab abx could not read (#334). The #171 wait is rebuilt on
    `previous_entry`. The history check compares Chrome's current entry with the entry the back goes to. The
    back-to-another-URL check compares that entry's URL with the `location.href` that `ENTRY_JS` read before the
    back; the loop 5 code compared the URLs of two history entries. The fake Chrome in `test_back_commit.py` lists
    each entry under the URL the page shows there (`rf1-coder/entry-probe.jsonl`, case `samepush`).
  - A back from a tab abx could not read before the back (still loading or crashed) skips the wait. Without that,
    the `ENTRY_JS` read raises `Crashed`, and three of main's crashed-tab tests in `test_hung_page.py` fail
    (`evidence/issues/171-back-slow-url/c2-coder-loop6/merge-without-unready-guard.txt`).
  - In `stealth-check/t_abx.py` main's checks keep their places. The two #171 names go at the end of `ALL_CHECKS`,
    and their `check()` calls pass the name instead of an index (#374), so a later merge moves no index (RV4-4).
  - `DESIGN-abx.md` joins main's #334 text and the #171 text in one entry. This file keeps main's entries, then the
    #171 entries.
  - The unit suite passed 1215 on the resolution (`c2-coder-loop6/pytest-merge.txt`).
- **What changed (RV4-1).** `pending()` compares the URL of Chrome's current entry with the URL the back goes to. The
  merge compared the entry's id. The `ENTRY_JS` comment is reworded (RV4-2).
- **Why.** The loop 5 reviewer found that a single-page app whose `popstate` handler puts the URL it left back with
  `history.replaceState` made `back` wait out its 10 s bound, where main answers in about 1 s with the same url=
  (RV4-1, `review2/verdict.json`). The back commits in the same document, so the page answers `ENTRY_JS` as before,
  and Chrome's current entry is the one the back went to, now listed under the URL left. The reviewer suggested
  also requiring that entry to keep its pre-back URL. The URL comparison alone also ends the wait when Chrome drops
  the back: the current entry is then the page being left, and the wait runs only when its URL differs from the URL
  the back goes to. So the id comparison goes.
- **Evidence.** Real Chrome, local page, the reviewer's harness `review2/repro_spa_guard.py`, three runs per tree
  (`c2-coder-loop6/spa-guard-main.txt` at main `6d416c4f`, `c2-coder-loop6/spa-guard-branch.txt` at `326d8077`):
  - main: `RESULT replace run 1: exit 0, back 1.17s`, `run 2: exit 0, back 1.12s`, `run 3: exit 0, back 1.15s`.
  - branch: `RESULT replace run 1: exit 0, back 1.14s`, `run 2: exit 0, back 1.14s`, `run 3: exit 0, back 1.15s`.
  - Every run on both trees prints `url=http://127.0.0.1:8781/spaguard.html?mode=replace&step=2 title=SPA guard`. The
    `pushguard` control takes 1.15-1.16 s on main and 1.15-1.17 s on the branch.
  - The new unit test failed at `e0365fc1` (`secs` 10.06, `c2-coder-loop6/red.txt`) and passes at `326d8077`. Each
    condition of the wait, removed alone, fails at least one test, and the merge's id comparison fails the new test
    (`c2-coder-loop6/mutants.txt`).
  - The main-vs-branch runs of the loop 4 and loop 5 harnesses give the same results as the loop 5 verifier's
    (`c2-coder-loop6/regress/main-vs-branch.txt`, `c2-coder-loop6/regress-c2/main-vs-branch.txt`). The V1 rows F, D
    and R print the page gone back to in 0/8 runs on main and 8/8 on the branch. In every other run the branch prints
    the same url= line and exits as main, at most 0.12 s slower, except the 10 s bound (row M): both print
    `url=http://127.0.0.1:8786/bunextfr.html?bu=12000&r3=1 title=BU frame next` with exits `[0, 0, 0]` and nothing
    on stderr; main takes 1.11 s and the branch 10.28 s.
- **Test lines changed (ruling pending: the next verifier rules them).** The merge `e0365fc1` changes two lines of
  `stealth-check/t_abx.py`: `check(ALL_CHECKS[235], …` and `check(ALL_CHECKS[236], …` become `check("<name>", …`,
  with each name as `ALL_CHECKS` lists it. The conditions and details of both checks are unchanged. Commit `87c3fe7a`
  adds one test to `test_back_commit.py`, added lines only (`c2-coder-loop6/tests-diff.txt`).
- **Undo.** Revert the fix commit `326d8077`; the single-page-app test then fails.

## Ruling: the #171 loop 6 merge changes two test lines (2026-12-26, burn-down loop 6, r4 verifier)
- **What.** Since the last ruled head (`66ae3e8`), the branch's own commits add 17 lines to
  `abx/tests/test_back_commit.py` (`87c3fe7a`) and remove or change none. The merge of `origin/main` `6d416c4f`
  (`e0365fc1`) changes two lines of `stealth-check/t_abx.py` in its conflict resolution: `check(ALL_CHECKS[235], …` in
  `check_back_refetched` and `check(ALL_CHECKS[236], …` in `check_back_slow_frame` now pass the check's name
  (`evidence/issues/171-back-slow-url/r4-verifier-loop6/tests-diff.txt`, the `--remerge-diff` part).
- **Ruling: accepted.** No check loses a condition: the remerge diff changes only the first line of each call, and the
  condition and detail lines after it are unchanged. Each name is exactly an `ALL_CHECKS` entry, at indices 307 and 308
  of 309 (`r4-verifier-loop6/all-checks-names.txt`), and `fail_unreported` would record a FAIL for a name no call used.
  Both checks pass by name in this verifier's integration run (`r4-verifier-loop6/integration.txt`). Passing the name
  means a later merge that appends to `ALL_CHECKS` moves no index (RV4-4, #374).
- **Undo.** Revert the #171 squash commit.

## #171 row M, the 10 s bound: the Severity side case, quoted for the gatekeeper (2026-12-26, burn-down loop 6, r4 verifier)
- **What.** In the main-vs-branch run, one row has main ahead: a back held 12 s by a cross-site iframe's
  `beforeunload` (row M, past `back`'s 10 s wait). Both runs, `evidence/issues/171-back-slow-url/r4-verifier-loop6/regress/main.jsonl`
  and `.../regress/branch.jsonl`, row M:
  - main: `"exits": [0, 0, 0]`, `"back_url_line": "url=http://127.0.0.1:8786/bunextfr.html?bu=12000&r3=1 title=BU frame next"`,
    `"tab_after_back": "http://127.0.0.1:8786/bunextfr.html?bu=12000&r3=1 · BU frame next"`, `"back_secs": 1.13`, `"back_stderr": ""`.
  - branch: `"exits": [0, 0, 0]`, the same `back_url_line` and `tab_after_back`, `"back_secs": 10.25`, `"back_stderr": ""`.
- **Side-case conditions.** Same exit codes and `url=`; the page has no fields and `back` presses nothing on either
  tree; the branch's `url=` names the page the tab is on when it prints (`tab_after_back`), so it is not a false line;
  the branch adds no `Input.*` call over main (its only added CDP call in `cli.py` is `Page.getNavigationHistory`);
  the branch is 9.12 s slower, under 10 s. So this is `should-fix`, not `blocking`. #236 tracks the change (say the
  back is still pending when the wait runs out), filed in loop 4.
- **Undo.** Delete this entry; the classification then falls to the gatekeeper.

## #171 fix wave after the r4 verifier: a back still on its way after 10 s says so (2026-12-26, burn-down loop 6, rf4 coder)
- **What.** When `back`'s 10 s wait runs out with the back still pending, `cmd_back` adds the line
  `back: still on its way to <url>; run abx snapshot in a moment before you act (another back now goes one page further back)`.
  The `url=` line still names the page the tab is on. `skills/browser/SKILL.md` (`abx back`) and `DESIGN-abx.md`
  describe the line. `test_back_commit.py` gains two tests, added lines only (`9ee6c57c`); the fix is `21ecdf14`.
- **Why.** The r4 verifier's should-fix finding (V6-1, row M): a cross-site iframe's 12 s `beforeunload` holds the back
  past the wait, and both trees printed only the `url=` of the page left, main in 1.13 s and the branch in 10.25 s. An
  agent that reads that line runs back again: the failure this PR fixes (#171). A shorter wait brings that failure
  back for backs that land within 10 s: in rows F and D the branch's back takes 4.7-6.2 s and prints the page gone
  back to. The wait stays, and now ends with a line that says the back is still on its way. The open follow-up issue
  (#236) suggested this line; this fix wave takes it into the PR. Row M no longer prints the same stdout on both
  trees, so the side-case entry above describes the branch before this fix.
- **Evidence.** Before the fix: `evidence/issues/171-back-slow-url/rf4-coder/m-main-6d416c4f.jsonl` (1.12 s) and
  `rf4-coder/m-pre-c3df07f4.jsonl` (10.26 s), the same stdout. After: `rf4-coder/m-fix-21ecdf14-lands.jsonl` prints
  the line in 10.25 s, and in its transcript `abx wait --text "Same-page link"` then prints the `url=` of the page gone
  back to. Red run `rf4-coder/red.txt`; unit suite `rf4-coder/pytest.txt`.
- **Undo.** Revert `21ecdf14` and `9ee6c57c`; the follow-up issue (#236) then stays open as filed.

## #171 row M at 3c30275e, after the fix wave: compared lines quoted for the gatekeeper (2026-12-26, burn-down loop 6, r5 verifier)
- **What.** Row M of the main-vs-branch run (a back held 12 s by a cross-site iframe's `beforeunload`, past `back`'s
  10 s wait), main `6d416c4f` against the branch at `3c30275e`.
  `evidence/issues/171-back-slow-url/r5-verifier/regress/main.jsonl` and `.../regress/branch.jsonl`, last line of each:
  - main: `"exits": [0, 0, 0]`, `"back_url_line": "url=http://127.0.0.1:8786/bunextfr.html?bu=12000&r3=1 title=BU frame next"`,
    `"tab_after_back": "http://127.0.0.1:8786/bunextfr.html?bu=12000&r3=1 · BU frame next"`, `"back_secs": 1.11`, `"back_stderr": ""`.
  - branch: the same `exits`, `back_url_line`, `tab_after_back` and `back_stderr`, `"back_secs": 10.26`, and one more
    stdout line: `back: still on its way to http://127.0.0.1:8786/back.html?nostore&r3=M1; run abx snapshot in a moment before you act (another back now goes one page further back)`.
- **The added line is true.** The back lands on the page it names: `r5-verifier/lands/branch.transcript.txt`, after
  `abx back`, `abx wait --text Same-page link` prints `url=http://127.0.0.1:8786/back.html?nostore&r3=M1 title=Back test`.
  A second `abx back` at once goes one page further back, to P: `r5-verifier/twice/branch.jsonl`
  `"tab_15s_later": "http://127.0.0.1:8786/back.html?r3=P1 · Back test"`; main ends on P too (`twice/main.jsonl`), but its
  second back prints the page it left again (`"back2_stdout": "ok\nurl=http://127.0.0.1:8786/bunextfr.html?bu=12000&r3=1 title=BU frame next\n"`).
- **Side-case conditions.** Same exit codes and `url=`; the page has no fields and `back` presses nothing; no false
  line in the branch's stdout or stderr; the fix wave adds no CDP call (`git show 21ecdf14 -- abx/abx/cli.py` adds one
  `self.lines.append`); the branch is 9.15 s slower, under 10 s. Only speed favours main here. If the gatekeeper reads
  that as main doing better, the side case holds as quoted.
- **Undo.** Delete this entry; the classification then falls to the gatekeeper.

## #171 gatekeeper: row M is should-fix under the Severity side case, and its fix is in the PR (2026-12-26, burn-down loop 6)
- **What.** The gatekeeper opened both row M runs the r5 verifier quoted
  (`evidence/issues/171-back-slow-url/r5-verifier/regress/main.jsonl` and `.../regress/branch.jsonl`, last line of each),
  the lands transcript and the twice runs. Both runs show `"exits": [0, 0, 0]`, the same `back_url_line` and
  `tab_after_back`, and `"back_stderr": ""`. Main takes 1.11 s and the branch 10.26 s, 9.15 s slower. The branch's one
  added stdout line, `back: still on its way to http://127.0.0.1:8786/back.html?nostore&r3=M1; …`, is true:
  `r5-verifier/lands/branch.transcript.txt` then prints `url=http://127.0.0.1:8786/back.html?nostore&r3=M1 title=Back test`.
  The page has no fields, `back` presses nothing, and the PR adds no `Input.*` call (its one added CDP call in `cli.py`
  is `Page.getNavigationHistory`).
- **Ruling.** Main is faster on row M, so this is a Severity (a) finding, and the side case holds: it is `should-fix`.
  The PR uses the side case here, once. The fix wave after the r4 verifier (`21ecdf14`, V6-1) is its fix: the line
  tells the agent the back is still on its way. The 10 s wait stays, because a shorter wait would print the page left
  in rows F and D, where the branch's back takes 4.7-6.2 s and prints the page gone back to. The last verifier and
  reviewer rounds (`rvf1-verifier-loop6/`, `review4/`) list no open `should-fix`, so no follow-up issue is filed.
- **Undo.** Revert the #171 squash commit.

## `type` moves to the next part of a date or time field at a separator, then reads each part back (2026-12-19, #311, burn-down loop 5, r1 coder)
- **What.** On a date or time `<input>`, `type` reads which part has focus before each letter or digit of the text
  (`PARTS_JS`, run on the input's first part in the abx world). Where the text has a separator (a character that is
  neither a letter nor a digit) and the part that took the last letter or digit still has focus, `type` presses
  ArrowRight. After the last key it reads each part's `aria-valuenow` and `aria-valuetext`, and it exits 1 when a part
  does not show what was typed into it: the number its digits make, or a name its letters begin. A text with more
  parts than the field exits 1 before the extra parts are typed. A field where no part has focus (the page hides
  them all) exits 1 before any key.
- **Why.** Chrome leaves a part by itself only once the part is full. A month field's Month is a named part and never
  moves on; a datetime-local Year moves on after six digits. On main, `"03/2028"` left the year at 2027 and
  `"02/16/2029 10:30 AM"` set `202910-02-16T03:00`, each with `ok`
  (`evidence/issues/311-month-datetime-type/r1-coder/probe/steps1.txt`). In the same runs ArrowRight and Tab each
  moved from Month to Year and from Year to Hours. ArrowRight on the last part leaves focus there
  (`r1-coder/probe/steps2.txt`), so the keys of a text with too many parts never reach another field.
- **The issue's fallback.** The issue also suggests refusing month and datetime-local fields and naming the part refs.
  The field's ref is the one an agent finds by label, and with the moves the text that works on a date field works
  on these too.
- **Not a tell.** No new CDP method. `PARTS_JS` is a `Runtime.callFunctionOn` in the abx isolated world: one per
  letter or digit, one after each ArrowRight and one after the last key; no script runs in the page's world. The page gets the text's keys as
  before, plus one ArrowRight (sent as `press` sends it) at a separator where Chrome did not move on.
- **Test change for the verifier to rule.** The tests commit (5959cddf) changes the time case of
  `test_date_or_time_field_is_pressed_in_its_first_part_then_typed` from typing "01/15/2028" to typing "01:15 PM".
  Typed into a time field, the date's "2028" goes to the AM/PM part, which cannot show it, so `type` now exits 1
  there.
- **Limits.** `type` into one part's own `spinbutton` ref keeps the old path, with no moves and no read-back. The
  read-back compares each part with what it took and knows nothing of the locale's order: `"16/02/2029"` fails only
  because Month cannot hold 16.
- **Undo.** Revert the #311 squash commit.

## Ruling: the #311 tests commit changes the time case of a #283 test (2026-12-19, #311, burn-down loop 5, r1 verifier)
- **What.** Tests commit 5959cddf changes four lines of `abx/tests/test_type.py`
  `test_date_or_time_field_is_pressed_in_its_first_part_then_typed`: the parametrize gains a `text` per case, and the
  time case types `"01:15 PM"` where both cases typed `"01/15/2028"`. The date case still types `"01/15/2028"`. No
  test line is removed or changed after 5959cddf, and the branch has no merge commit
  (`evidence/issues/311-month-datetime-type/r1-verifier/tests-untouched.txt`).
- **Ruling: accepted.** The test asserts where `type` presses (the first part) and that every key of the text reaches
  the page after that press; both assertions are unchanged. The old time text named a date. In real Chrome at main,
  `type <time ref> "01/15/2028" --clear` sets 13:15 and prints `ok` (AM/PM took "2028"); at the branch it exits 1
  with `the AM/PM part of … shows "PM" after "2028" was typed into it`, which is the read-back the issue asks for,
  and a time text sets the field (`r1-verifier/probe/main.txt`, `branch.txt`: Vtime `01/15/2028` and `1:15 PM`, 3 of 3
  each). A time text keeps the test about a time field.
- **Undo.** Revert the four lines in 5959cddf (the time case then fails on the read-back's exit 1).

## `type` into a date or time field: letters a number part drops, the dots of "a.m.", and a field left with no value (2026-12-19, #311, burn-down loop 5, rf1 coder)
- **What.** The r1 verifier found three texts that main sets with `ok` and the branch failed (finding V311-1):
  `"W05 2028"` and `"Week 05, 2028"` into a week field, and `"10:30 a.m."` into a time field. Chrome drops a letter
  typed into a number part, so `type` now moves on at a separator only from a part that kept the last character: a
  digit, or a letter while the part shows a name. A letter after a separator stays in a part that shows a name (the
  m of "a.m."). The read-back compares a number part with the digits after any letters it dropped ("W05" with 5).
  Letters typed into a number part still fail the read-back unless digits follow them in that part, so
  `"021620291030AM"` and a "PM" that lands in a Seconds part exit 1, as at r1. `type` reads each part after each letter or digit, where r1 read it
  before.
- **No value.** The verifier also found that a text whose parts each show what was typed can leave the input with
  no value, with `ok`: `"02/31/2029"` into a date field, and `"02/16/2029 10:30"` into an empty datetime-local field
  (finding V311-2). After the parts check, `type` reads the input's `validity.badInput` (`BAD_INPUT_JS`, run on the
  input in the abx world) and exits 1 when it is true. Chrome answers true for both texts and false for a real date
  (`evidence/issues/311-month-datetime-type/rf1-coder/probe/badinput-branch.txt`). A text with no letter or digit
  skips this read: Backspace empties only the focused part, so `type <ref> "" --clear` leaves badInput true, and main
  prints `ok` there.
- **Not a tell.** No new CDP method. `BAD_INPUT_JS` is one more `Runtime.callFunctionOn` in the abx world after the
  last key. The page gets the text's keys and, at a separator where Chrome did not move on, one ArrowRight, as at r1.
  In the probe every key event was trusted, and the medians of key dwell and flight are within 7 ms of main's
  (`rf1-coder/probe/keygaps.txt`).
- **Undo.** Revert the rf1 fix commit; its tests commit then fails 7 cases.

## #311 merges main's #312 refusal; three test lines changed in the conflict resolution (2026-12-26, #311, burn-down loop 6, c2 coder)
- **What.** The merge of `origin/main` (`aa8e74bc`) into the #311 branch is `dd4dee20`. Main refuses a date or time
  field whose page hides every part before any input (#312, `cannot type into <ref> (date or time field shows no
  part)`), and checks a mention chip's caret around the keys (#228). The merge keeps both: `Tab.date_parts` gives the
  parts, `Tab.first_part(node, parts)` returns None for such a field as on main, and `type` asks `CHIP_CARET_JS`
  before and after `type_parts` or `type_text`. A date input is not contenteditable, so the chip check answers None
  there and changes nothing.
- **Test change for the verifier to rule.** `git show --remerge-diff dd4dee20 -- abx/tests stealth-check/t_abx.py`
  shows three changed test lines:
  - `abx/tests/test_type.py` `test_field_whose_parts_all_hidden_fails_before_any_key` expects
    `cannot type into e7 (date or time field shows no part)` where it expected `no part of e7 has focus (typed "")`.
    Main's refusal runs before `type_parts`, so the branch's error no longer comes on that field. The test's other
    assertion, that no character of the text reaches the page, is unchanged. The new test
    `test_field_whose_press_leaves_no_part_focused_fails_before_any_key` (added lines, `2ab5436e`) keeps the
    branch's error under test, on a field whose press leaves no part focused.
  - `stealth-check/t_abx.py` `check_month_datetime_field` passes its two check names as text where it read them as
    `ALL_CHECKS[254]` and `[255]`. Main's #362 wizard checks took those two indices; the #311 names now come last in
    `ALL_CHECKS`, and a name passed as text survives any merge that adds names (`test_it_check_sites.py`). Each
    check's condition is unchanged; the first one's two lines join into one
    (`evidence/issues/311-month-datetime-type/c2-coder/tests-untouched.txt`).
- **Undo.** Revert the merge's resolution of these lines; the unit suite then fails the hidden-parts test, and
  `test_it_check_ids.py` fails on two call sites for `ALL_CHECKS[254]` and `[255]`.

## `type` reads a 24-hour hour back from a 12-hour time field's Hours and AM/PM parts (2026-12-26, #311, burn-down loop 6, c2 coder)
- **What.** The second code review found that `type <time ref> "13:15" --clear` and `"00:30" --clear` set 13:15 and
  00:30 and exit 1, where main prints `ok` (R311-r2-1, blocking). Chrome 158 takes "13" in a 12-hour Hours part as 1
  and sets AM/PM to PM, and "0" or "00" as 12 with AM/PM left as it was
  (`evidence/issues/311-month-datetime-type/c2-coder/probe/repro-branch.txt`, `repro-pm-branch.txt`). The read-back
  now takes an Hours part as either the number it shows or the 24-hour hour it shows with the AM/PM part: 1 PM is 13,
  12 AM is 0.
- **Why both, and why AM/PM.** A typed hour from 1 to 12 still has to match the Hours part alone, as before. From a PM
  time, `"00:30"` sets 12:30 (Hours 12, AM/PM PM), and main prints `ok` there; the branch exits 1. Comparing the
  Hours part with the typed hour modulo 12 alone would print `ok` for that 12:30.
- **Left as on main.** A text with no AM/PM keeps the field's AM/PM for an hour from 1 to 12: `"12:30"` from 07:05
  sets 00:30 with `ok` on both trees (`repro-branch.txt`). Chrome moves on from Hours after a first digit of 2 or
  more, so `"23:59"` puts 3 in Minutes and 59 in AM/PM and exits 1, where main prints `ok`.
- **Tests.** Added lines only (`2ab5436e`): the `ChromeParts` fake plays Chrome's 12-hour Hours for a number outside
  1-12, and 9 cases cover the texts above.
- **Not a tell.** No new CDP method and no new call: the read-back uses the parts `PARTS_JS` already read after the
  last key.
- **Undo.** Revert the fix commit `15813bb0`; its tests commit then fails 6 cases.

## Ruling: the #311 merge's conflict resolution changes three test lines (2026-12-26, #311, burn-down loop 6, r4 verifier)
- **What.** The merge `dd4dee20` of `origin/main` `aa8e74bc` changes the expected error in `abx/tests/test_type.py`
  `test_field_whose_parts_all_hidden_fails_before_any_key`, and `stealth-check/t_abx.py` `check_month_datetime_field`
  passes its two check names as text where it read `ALL_CHECKS[254]` and `[255]`. The branch's own commits after the
  tests commit `5959cddf` change no test line
  (`evidence/issues/311-month-datetime-type/r4-verifier/tests-untouched.txt`, sections 1 and 2).
- **Ruling: accepted.** The hidden-parts test still asserts that `type` fails and that no character of the text
  reaches the page; only the error text changes, to the one main's #312 refusal gives before `type_parts` runs. The
  branch's own error stays under test in `test_field_whose_press_leaves_no_part_focused_fails_before_any_key`
  (`2ab5436e`). For the two integration checks, an `ast` comparison at the PR head finds both literal names in
  `ALL_CHECKS` (indices 309 and 310), equal to what `ALL_CHECKS[254]` and `[255]` held at `f7c3f146`, and the function
  body equal to the pre-merge one apart from the name argument (`tests-untouched.txt`, section 3). Both checks pass in
  this round's integration run (`r4-verifier/integration/integration.txt`).
- **Undo.** Revert the merge's resolution of these lines; the hidden-parts test then fails on main's earlier refusal,
  and `test_it_check_ids.py` fails on the two index call sites.

## `click` and `type` press a text field's text area, off the buttons Chrome draws beside it (2026-12-27, #412, burn-down loop 6, r1 coder)
- **What.** `click_node` takes its point from the box `Tab.aim` returns, which was `Tab.thumb`. On an `<input>` other
  than a range (`INPUT_JS`), that is the DIV with id `editing-view-port` in its user-agent shadow tree
  (`DOM.describeNode`, depth -1, pierce), when it has one. On a range it is the thumb, as before (#346). Any other
  node, and a field without that DIV, keeps its own box.
- **Why.** Chrome 159 draws a number field's spin arrows beside that DIV, at the right end of the box and at the left
  end in a right-to-left field, and a search field's clear button
  (`evidence/issues/412-number-spin-click/r1-coder/describe-fields.txt`). A press on the arrows steps an empty field
  to 1, and a press on the clear button empties the field (`r1-coder/press-buttons.txt`). Main drew the point from 20
  to 80 percent of the input's box, so `type <Maximum price> 150` could leave 1150 and print `ok`. With the click point
  forced to the right tenth, main left 1150 in 3 of 3 loads of `shop/index.html` and the branch left 150
  (`r1-coder/main-vs-branch.txt`).
- **Why the shadow tree.** The issue suggested drawing x from the left part of a number field's box. In a
  right-to-left field Chrome draws the arrows at the left end (`describe-fields.txt`, input 2594), and a rule for
  number fields leaves a search field's clear button in reach. The text area's box comes from Chrome's own layout of
  each field.
- **The check forces nothing.** The issue asked for a t_abx.py check with the click point forced into the right fifth
  of the box. Forcing it needs a wrapper that replaces `human.click_point` inside abx, and a refactor of `click_node`
  could turn that wrapper into a no-op that still passes. `check_number_field` instead types into fields 2em wide,
  where abx's own random point lies over the arrows more often than not on main, and also checks that each press lies
  inside the text area. On main it failed both checks, before and after the change below
  (`r1-coder/red-integration.txt`, `red-integration-2.txt`). The forced run is kept as evidence
  (`main-vs-branch.txt`).
- **Each typed text fits its field.** The first full integration run at `db3ddad7` failed the probe-wide check
  "probe: no scroll without wheel (C7/C11)" on numberfield.html alone (`r1-coder/integration-first.txt`). "150"
  (22.2 px in the fields' 13.3 px Arial) is wider than a 2em number field's 11.7 px text area, and "boots socks"
  (70.4 px) than a 4em search field's, so Chrome scrolls the field's text as each key lands. The probe counts any
  scroll more than 1 s after a wheel. Commit `d0dea68e` types 2 into the two 2em fields and widens the search field
  to 7em (71.8 px of text area). After it the probe counts no such scroll on the page, and both #412 checks pass on
  the branch and fail on main (`r1-coder/branch-number-check.txt`, `red-integration-2.txt`). These are changed test
  lines after the tests commit `34d1b37c`, in `check_number_field` (its first check's name and the `fields` list)
  and in `www/numberfield.html`; the r1 verifier rules on them.
- **`check_shop` drops `--clear`.** The tests commit `34d1b37c` drops `--clear` from the Maximum price `type` in
  `check_shop`, as the "#359: the shop check types the maximum price with `--clear`" entry's undo says and the
  issue's comment asks. It is the one existing test line the tests commit changes; the r1 verifier rules on it.
- **Not a tell.** No new CDP method: `DOM.describeNode` was already on the allowlist (#9, #283, #346). The pointer
  path, events and timing are unchanged. The point on a number or search field now comes from its text line, the
  middle 15.5 px of a 21.5 px box in Chrome 159.
- **Cost.** One more `Runtime.callFunctionOn` (`INPUT_JS`) per click on a node that is not a range, and one
  `DOM.describeNode` per click on an `<input>`.
- **Undo.** Revert the fix commit; its tests commit then fails `test_number_click.py` and the two
  "type: … (#412)" checks.

## Ruling: the #412 tests commit drops `--clear` from `check_shop`, and d0dea68e refits the #412 check (2026-12-27, #412, burn-down loop 6, r1 verifier)
- **What.** The tests commit `34d1b37c` changes one existing line: `check_shop` types the Maximum price as
  `type <ref> 150`, without `--clear`. After it, `d0dea68e` changes `check_number_field`: the 2em Quantity and Price
  fields get `2` where they got `150`, the first check's name says so, and `www/numberfield.html` widens `#find` from
  4em to 7em. Nothing under `abx/tests` changes after the tests commit, and the branch has no merge commit
  (`evidence/issues/412-number-spin-click/r1-verifier/tests-untouched.txt`).
- **Ruling on `--clear`: accepted.** PR #410 added `--clear` so this defect could not fail the shop journey; the
  "#359" entry's undo and the issue's comment ask to drop it. Without it, the check types into the empty field the
  way the issue's reproduction does, so it asserts more than before. It passes at the branch head:
  "PASS shop: … `type` 150 into Maximum price and `click` Go … read 60, 30, 20, 20, 16, 12, 12 and 12 results …
  2 of 2 fresh loads (#359)" (`r1-verifier/integration.txt`).
- **Ruling on d0dea68e: accepted.** Both assertions of the check are unchanged: every `type` prints `ok` and leaves
  the typed text, and every press lies inside the field's `editing-view-port` box. A 2em field still puts main's
  random point over the arrows more often than not, and a press on the up arrow still shows as a wrong value (`12`
  where `1150` showed before). On main's abx code the refitted check still fails both lines: load 2's Price read
  `12`, and 5 of 12 presses lay outside the text area (`r1-verifier/red-number-check-main.txt`). "150" is wider
  than a 2em field's 11.7 px text area, so Chrome scrolled the field's text and the probe-wide check "no scroll
  without wheel (C7/C11)" failed on the page (`r1-coder/integration-first.txt`, `r1-coder/text-widths.txt`). That
  failure came from the page, not from abx.
- **Undo.** Restore `150` in the two 2em fields and 4em on `#find` (the C7/C11 check then fails on numberfield.html),
  or put `--clear` back in `check_shop`.

## A press on a field whose text area has no width is refused (2026-12-27, #412, burn-down loop 6, rf1 coder)
- **What.** `Tab.aim` takes `press` from `click_node`. For a press on an `<input>` other than a range, when the text
  area it found (`editing-view-port`) has no width, it raises `NotClickable("no room for text beside its buttons")`
  before any input. `click` and `type` then exit 1 with `error: not clickable (no room for text beside its
  buttons)`. A `hover` still moves over the field, and a range's thumb is aimed at as before.
- **Why.** The r1 verifier found that a number field 10 px wide still had its press land on an arrow (V412-1). Its
  text area is 0 px wide at the left edge of the content box, and its arrows start at the same x, 15 px wide
  (`evidence/issues/412-number-spin-click/rf1-coder/describe-tiny.txt`: `DIV 1748 ['id', 'editing-view-port']
  [116.8, 320.6, 0.0, 15.5]`, `DIV 1749 [... 'id', 'spin']  [116.8, 320.6, 15.0, 15.5]`). The r1 code pressed that
  x in every load. Each press stepped the value before any key, and `type 7` left 17 with `ok` in 6 of 12 loads and
  07 in the other 6 (`rf1-coder/repro-before.txt`).
- **Why refuse.** Outside the arrows, the field's box holds only its border and padding: 4 px on the left, 3 px above
  and below. A press there needs the arrows' box as a cut, a second path through `click_node` for a layout the
  verifier judged no real page likely has. The refusal is one condition and sends no input. Two other fixes were
  considered and not built: pressing the padding beside the arrows, and reading the value after the press (the field
  would already hold the stepped value).
- **Why text areas only.** A range's thumb can have no size too. With `width:0;height:0` on the thumb, `click` presses
  the thumb's point and the value stays 30, on main and on the branch, 3 of 3 each (`rf1-coder/range-zero-thumb.txt`).
  A rule for every aimed part with no width or height would refuse that click.
- **Main against the branch.** Main presses an arrow in every load as well. On 12 fresh loads, `type <Tiny number> 7`
  printed `ok` each time after an `input` event with no `inputType` and before any key, and the field read `17` in 7
  loads and `07` in 5 (the snapshot shows `7` for `07`). `click` printed `ok` and stepped the field to 1 or 0 in 3 of
  3 (`rf1-coder/repro-after-main.txt`). On the branch, `type` and `click` exit 1 in 15 of 15 and 3 of 3, with no event
  on the page; `hover` prints `ok` in 3 of 3 as on main; a text area 3 px wide still takes `type 7`, 3 of 3; and the
  issue's shop case leaves 150 in 9 of 9 (`rf1-coder/repro-after-branch.txt`).
- **Cost.** One more `DOM.getContentQuads` per press on an `<input>` with a text area.
- **Undo.** Revert the fix commit `d1f142c4`; the tests commit before it, `974c95a2`, then fails the two refusal
  tests in `test_number_click.py`.

## The #412 checks read a range's thumb and a field's text area with one helper (2026-12-27, #412, burn-down loop 6, rvf1 coder)
- **What.** `stealth-check/t_abx.py` replaces `thumb_boxes(url_part)` and `text_areas(url_part)` with
  `shadow_boxes(url_part, part_id)`. `check_range_thumb` calls it with `"thumb"`, and `check_number_field` with
  `"editing-view-port"`. In `abx/tests/test_it_proxy.py`, `test_thumb_boxes_reaches_the_test_chrome` becomes
  `test_shadow_boxes_reaches_the_test_chrome` and calls `t.shadow_boxes("probe.html", "thumb")`. Its assertions stay.
- **Why.** The r1 review found that `text_areas` repeats `thumb_boxes` with only the shadow-tree id, the docstring
  and local names changed (RV412-1, `evidence/issues/412-number-spin-click/r1-review/tests-diff.txt`). The unit test
  calls the helper by name: with its old line, both cases fail on the new `t_abx.py` with `AttributeError: module
  't_abx_under_test' has no attribute 'thumb_boxes'` (`rvf1-coder/test-it-proxy.txt`). Keeping `thumb_boxes` as a
  second name for the new helper was considered and not done.
- **Same boxes.** On one throwaway Chrome, the two old helpers and `shadow_boxes` return equal boxes for both ids, on
  two loads each of `rangethumb.html` and `numberfield.html`: `SUMMARY: 8 of 8 pairs equal` (`rvf1-coder/equiv.txt`).
  `t_abx.py --only check_range_thumb,check_number_field` gives `SUMMARY: 5 PASS, 0 FAIL, 0 not exercised, 2 INFO;
  exit 0` (`rvf1-coder/only-checks.txt`).
- **Changed test lines.** In `t_abx.py`: the helper's definition, `text_areas` (added by the tests commit
  `34d1b37c`, now removed), and the calls in `check_range_thumb` and `check_number_field`. In `test_it_proxy.py`:
  lines 90 and 91. The next verifier rules on them.
- **Undo.** Revert this round's `test(it)` commit.

## Ruling: the #412 fix wave rvf1 merges `thumb_boxes` and `text_areas` into `shadow_boxes` (2026-12-27, #412, burn-down loop 6, rvf1 verifier)
- **What.** Commit `48d5fac2` changes these test lines: the definition of `thumb_boxes` in `stealth-check/t_abx.py`
  (on main since #346) becomes `shadow_boxes(url_part, part_id)`, `text_areas` (added by the tests commit `34d1b37c`)
  is removed, and the calls in `check_range_thumb` and `check_number_field` pass `"thumb"` and
  `"editing-view-port"`. In `abx/tests/test_it_proxy.py`, lines 90 and 91 rename the test and call
  `t.shadow_boxes("probe.html", "thumb")`. The branch has no merge commit, and `test_allowlist.py` matches
  `origin/main` (`evidence/issues/412-number-spin-click/rvf1-verifier/tests-diff.txt`).
- **Ruling: accepted.** No check loses a condition. With docstrings removed, `shadow_boxes` has the same syntax tree as
  each old helper after renaming its locals and replacing its id literal with `part_id`: "SUMMARY: both identical". A
  negative control that leaves the `"thumb"` literal in place prints "SUMMARY: DIFFERENT"
  (`rvf1-verifier/helper-identity.txt`). The unit test keeps both assertions, `== {}` and `proxied_chrome ==
  ["DOM.getDocument"]`. The unit suite passes, 1394 tests (`rvf1-verifier/unit.txt`). The full `t_abx.py` run at
  `ed677ad6` gives "SUMMARY: 310 PASS, 0 FAIL, 20 not exercised, 1621 INFO; exit 0", including the three #346
  range checks and the two #412 numberfield.html checks (`rvf1-verifier/integration.txt`, lines 198 to 202).
- **Undo.** Revert `48d5fac2`.

## `text <ref>` prints the visible text of one element (2026-12-27, #116, burn-down loop 6, r1 coder)
- **What.** `abx text <ref>` calls `SUBTREE_TEXT_JS` on the ref's node with `Tab.call`, in the abx isolated world of
  the ref's frame, and prints what it returns, capped by `--max`. `TEXT_JS` is the same function called on the
  document, so `text`, `text <ref>` and `wait --text` share one reader.
- **A hidden element prints no text.** Chrome's `innerText` on an element that is not rendered returns its
  `textContent`, hidden lines included. The reader gives the ref's node the rule it gives a node in a shadow root, so
  a hidden element gives no text (exit 0) and a StaticText ref (a text node, which has no `innerText`) gives its own
  text. With `this.innerText` as the node's text, `check_text_ref` printed `Sold-out tee time` for the hidden region
  and nothing for the StaticText ref (`evidence/issues/116-text-subtree/r1-coder/mutant-innertext.txt`).
- **Frames inside the element are not read.** The issue asked for the element's subtree `innerText`; reading a frame
  inside it would need the frames' owners matched to the element. `skills/browser/SKILL.md` says an iframe inside the
  element is not read.
- **The ref is checked once, after the read.** A load that commits before the read lands it in a new document, where
  the backend id may name another node (#282). `check_ref` after the read refuses that and prints no text. `text` is
  no act and has no pacing wait, so the #309 check before the wait does not apply.
- **Not a tell.** No new CDP method: `Tab.call` sends `Page.createIsolatedWorld`, `DOM.resolveNode` and
  `Runtime.callFunctionOn`, as `click` and `type` do. A frame ref attaches only to a frame the last snapshot listed,
  as a click on it does (TELLS B13). No AX tree is read (TELLS B14).
- **Undo.** Revert the fix commit; its tests commit then fails 8 cases in `abx/tests/test_stale_ref.py` and the two
  "text <ref>: … (#116)" checks in `stealth-check/t_abx.py`.

## `text <ref>` of a node the page removed is a stale ref (2026-12-27, #116, burn-down loop 6, rf1 coder)
- **What.** The r1 verifier found that `text <ref>` of an element the page removed printed `ok` and no text, exit 0
  (finding V1, `evidence/issues/116-text-subtree/r1-verifier/removed-summary.txt`). Chrome resolves a removed node's
  backend id until it collects the node, so the read reached the node and found no box. `SUBTREE_TEXT_JS` now returns
  null for a node that is not `isConnected`, and `cmd_text` turns null into `error: stale ref, run snapshot`, exit 1.
  The check runs in the same call as the read, so no second CDP call is sent.
- **Why `this !== document`.** `TEXT_JS` calls the reader on the document, and plain `text` and `wait --text` keep
  reading it with no `isConnected` test. Without that clause, 18 `wait --text` and `wait --gone` unit tests fail: they
  run `TEXT_JS` in node on a stand-in document with no `isConnected`
  (`evidence/issues/116-text-subtree/rf1-coder/mutant-no-document-clause.txt`).
- **Proof.** Before the fix, the 8 reads after removal printed `ok` and no text
  (`evidence/issues/116-text-subtree/rf1-coder/v1-before.txt`). After it, all 24 reads after removal in 3 fresh loads
  gave the stale-ref error (`rf1-coder/v1-summary.txt`). The new `check_text_ref_removed` in `stealth-check/t_abx.py`
  failed before the fix and passes after it (`rf1-coder/red-integration-only.txt`, `rf1-coder/integration-only.txt`).
- **Tests.** The fix wave adds test lines only: a unit case whose removed node still resolves, and the integration
  check. No test line is removed or changed (`rf1-coder/tests-untouched.txt`), so no ruling is needed.
- **Undo.** Revert the fix commit; the unit case and `check_text_ref_removed` then fail.

## Cut SKILL.md to 2,067 words, with a task test fixed before the cut (2026-12-27, #462, burn-down loop 6, r1 coder)
- **What.** `skills/browser/SKILL.md` keeps setup, the observe-act-verify loop, two common page patterns (date fields,
  long lists), the output lines and exit codes, one line per command, the rules and site notes: 2,067 words, 4,582
  tokens to load. Six files under `skills/browser/references/` (`dates.md`, `forms.md`, `pages.md`, `output.md`,
  `commands.md`, `pacing.md`) hold the rest, and SKILL.md names each by the case that calls for it. Before the cut it
  had 8,455 words and 17,944 tokens (`evidence/issues/462-skill-cut/r1-coder/measure-before.txt`,
  `measure-780b1d5a.txt`).
- **The test came first.** The tests commit (94356469) holds eight task pages in `stealth-check/www/tasks/`, the
  runner `stealth-check/t_skill.py` and `abx/tests/test_skill_size.py`. Each run gives a fresh `claude -p` agent the
  skill and the task, with no settings, skills, plugins, MCP servers or CLAUDE.md, and only `abx` and a few read-only
  shell commands allowed.
- **Model: sonnet** (`claude-sonnet-5-5` in every run record). The issue's token figure was measured with sonnet, and
  a model that leans more on the skill's text makes a cut more likely to show. Undo: rerun with `--model opus`.
- **The runner changed once, before the counted baseline.** In the first baseline, one apply run stopped after the
  runner refused its `ls <skill>/../..` (Claude Code refuses `ls` on a path with `..` in dontAsk mode); a real session
  would have run it. The runner now allows `command -v`, `which`, `realpath`, `ls`, `echo` and `cat`, stamps its own
  hash in each record, and runs again a run where a refusal left the agent with no abx command (aafbe96f). The first
  baseline is kept in `r1-coder/before-v1/` and counts for nothing; the counted baseline is `r1-coder/before/`, from
  runner `c5ed26cd09b5`, as are all later runs.
- **Result: rule 1 holds, rule 2 fails after the two rounds the issue allows.** Every run passed: 24 of 24 before
  and 24 of 24 after each round. The median abx commands per passed run, against 5.5 before (limit 6.05): 7.0 on the
  cut skill (`r1-coder/compare.txt`), 6.5 after putting back the `snapshot` and `text` caps and the lazy-list recipe
  (`compare2.txt`), and 6.5 after putting back the date-field and long-list patterns (`compare3.txt`). As the issue
  says, the PR stays a draft with these numbers.
- **The same skill gave 5.5 and 6.0.** A second baseline on the pre-cut skill, run after the cut with the same runner
  (`r1-coder/before2/`), had a median of 6.0; against it the two restored versions pass rule 2
  (`compare-before2.txt`). It does not replace the counted baseline. Total abx commands over the 24 passed runs: 163
  before, 165 in the second baseline, 163 after the second round.
- **Who read a reference file.** On the cut skill, all three tee runs read `references/dates.md`; one feed run tried
  to read `references/pages.md` with `sed`, which the runner refused. After the first round, two of three tee runs
  read `dates.md`. After the second round, with the date pattern back in SKILL.md, no run read a reference file. No
  other run in the 72 on the cut skill read one. The commit message of the second round (780b1d5a) says no tee run
  read `dates.md`; the records of the runs after the first round show two did (`r1-coder/after2/runs.jsonl`,
  `other_calls`).
- **Not met: the page-text rule.** The issue asks to cut after "the page-text rule" has merged. That rule is a drafted
  issue that has not been filed. SKILL.md leaves 133 words under the 2,200-word cap for it.
- **Undo.** Revert the three `skills(browser)` commits; the tests commit then fails `test_skill_md_has_at_most_2200_words`.
