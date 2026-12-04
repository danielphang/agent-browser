# abx + browser skill — build report (2026-12-03)

**Result:** built and accepted. An agent that read only `skills/browser/SKILL.md` drove your new agent Chrome from
baylandsgolflinks.com → "BOOK TEE TIMES" (new tab) → EZLinks, set the date to 2026-12-04 and reported 29 tee times
(7:40 AM – 3:50 PM), all matching the page — in 8 act commands, with no errors and no bot challenge on a brand-new profile.
Grade: `evidence/05-acceptance-r1/GRADE.md`. Ledger of every stage and my spot-checks: `evidence/INDEX.md`.

## What was built
| Piece | Where | Size |
|---|---|---|
| `abx` CLI (raw CDP over one websocket; only dependency `websockets`) | `abx/abx/{cdp,chrome,page,human,pace,cli}.py` | 942 lines |
| Unit tests (written before the code by a separate agent) | `abx/tests/` | 109 tests |
| Integration test against a local probe page that records what a site's bot script would see | `stealth-check/t_abx.py`, `stealth-check/www/` | 44 checks |
| The skill (harness-neutral) + Claude Code link + pointer for other harnesses | `skills/browser/SKILL.md`, `.claude/skills/browser` → symlink, `AGENTS.md` | |
| Site notes (one per host) written by the acceptance agent | `skills/browser/sites/` | 2 files |
| Design (v2.4) and decisions | `DESIGN-abx.md`, `DECISIONS.md`, `TELLS.md` | |

Use it: in Claude Code the `browser` skill is available in this repo; any other agent: point it at `AGENTS.md`. Commands run
as `uv run --project abx abx <cmd>` (or `uv tool install --editable ./abx` to put `abx` on PATH).
Commands: observe `snapshot`, `text`, `screenshot`; act `open`, `click`, `type`, `press`, `scroll`, `back`, `wait --text`.
Exit codes: 0 ok · 1 error · 2 bad usage · 3 hand-off to you (challenge, login wall, JS dialog).

## How it was built (separate agents, nobody checked their own work)
| Stage | Rounds | Outcome | Evidence |
|---|---|---|---|
| Spike: raw CDP refs survive reconnect, no CDP-probe hit | — | pass | `evidence/00-spike/` |
| Design ↔ design reviewer | 2 | 3 blockers fixed (big messages, SPA settle, new tabs); found the EZLinks redirect + Cloudflare | `evidence/01-design-review-r*/` |
| Test-writer (failing tests first) | 1 | 106 tests + 43 integration checks, red for the right reason; found 2 design gaps | `evidence/02-tests-r1/` |
| Coder ↔ verifier | 3 + 3 | dead focus-restore code, stale-ref crash, shadow-DOM clicks, Shift/Meta `location` tell, screenshot scale, late tabs, delayed navigation, overlay-guard holes — all fixed | `evidence/03-*/` |
| Code reviewer ↔ coder (+ re-verify each round) | 3 | cross-agent window takeover (repro 3/3 → 0/6), JS-dialog hang, atomic state, pacing race; 982 → 942 lines; APPROVE | `evidence/04-*/` |
| Naive-agent acceptance on the real site | 1 of max 2 | PASS | `evidence/05-acceptance-r1/` |

## Proven (with evidence)
- No automation tells on the local probe: `navigator.webdriver` false, no CDP/`Runtime.enable` side effect, no framework
  globals, only trusted input; every CDP method is among the 18 methods abx uses, all on the allowlist enforced by a unit test (`abx/tests/test_allowlist.py`).
- Human-like input as the page sees it: 20–45 mouse moves per click at 10–14 ms intervals along curves, off-centre
  press, 40–140 ms holds, wheel scrolling, per-key dwell/flight timing, correct `code`/`keyCode`/Shift/`location`
  (`evidence/04-verify-r2/regress.txt`).
- Hidden-element traps refused (opacity-0 links, tiny buttons, overlays incl. closed shadow roots); native date inputs work.
- New tabs (incl. `rel=noopener`) followed; two parallel agents keep separate windows and take turns on one domain.
- Real site: full Baylands → EZLinks flow on a cold profile, no challenge.

## Not proven / known gaps (be skeptical here)
1. **Focus:** the 3 front-app checks passed in #4 round 1 with the screen unlocked (integration 44/44,
   `evidence/issues/4-prove-focus-restore/r1-coder/integration.txt`), and a cold launch restores the frontmost app
   (Chrome front ~0.5 s during launch, `.../r1-coder/cold-launch.txt`). Round 3 only deleted code; its integration
   run had the screen locked, so the front-app checks were not exercised again (`.../r3-coder/integration.txt`).
   Two known gaps (`.../r1-verifier/front-intervals.txt`, `.../r1-verifier/edge/edge.log`): a `target=_blank` click
   keeps the agent Chrome in front for ~2.4 s, restored before `abx` returns; and a page that opens a tab *after* the
   command returned (late `window.open`) leaves Chrome in front until the user switches away. abx does not take the
   front back between commands, because the user may be in the agent window on purpose (`DECISIONS.md`).
2. **Slow pages with carousels:** `settle` waits for the page text to stop changing; Baylands' rotating carousel never
   does, so `open` took 20 s and each click 10 s. Works, but slow — top follow-up.
3. Pacing never had to wait during acceptance (the agent's thinking time between commands was 7–16 s); pacing waits are
   proven on local pages only.
4. Only Cloudflare (silent check on EZLinks) seen on a real site; Turnstile/Akamai/DataDome and CreepJS not run yet.
5. Not built yet (by design): 1Password `--secret`, upload/hover/native `<select>`, iframes, per-window pacing caps,
   `Retry-After`. Navigation-header parity (TELLS B8) untested.
6. The new profile `~/.agent-chrome` is cold: no Google account or logins yet (the warm-up step from PLAN.md).

## Suggested walkthrough order
`skills/browser/SKILL.md` (what an agent sees) → `abx/abx/cli.py` (commands) → `page.py` (snapshot, hit test, settle,
input) → `human.py` (mouse/keys) → `chrome.py` (launch, windows, focus restore) → `pace.py` → `evidence/05-acceptance-r1/`.
The agent Chrome is still open on port 9222 with the EZLinks results tab. My old throwaway test Chromes on ports 9333/9334 are
still running too; close them whenever you like.
