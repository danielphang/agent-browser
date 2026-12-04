# 01 design review — round 1
Stage: design review · round 1 · role: design-reviewer agent (fresh context) · 2026-12-03 · verdict: FAIL (3 blockers)
Inputs: DESIGN-abx.md v1, PLAN.md, TELLS.md, DECISIONS.md, TESTS.md, spike_ax.py; CDP docs (chromedevtools.github.io/devtools-protocol);
site fetched read-only (`site/home.html`, `site/tt.html`).

## Site facts (raw: `site/`, orchestrator spot-check: `spotcheck-redirect.txt`)
- Homepage links to `/request-tt/` (several have `target="_blank"`, some `rel="noopener"`) → **302 to https://baylandsbw.ezlinksgolf.com** [spot-checked].
- EZLinks "EZBook Pro": AngularJS SPA, behind Cloudflare (Rocket Loader + `/cdn-cgi/challenge-platform/.../jsd/main.js` in a hidden iframe). Booking UI not in an iframe.

## Findings and disposition (→ DESIGN-abx.md v2)
| # | Finding | Severity | Disposition |
|---|---|---|---|
| 1 | websockets 1 MiB default max_size; no send timeout | blocker | accepted: `max_size=None`, per-send timeout |
| 2 | readyState≠SPA ready; old doc "complete" after click | blocker | accepted: settle = url + innerText length stable 2×300 ms (≤10 s); `wait --text` |
| 3 | new-tab via openerId unverified (noopener) | blocker | accepted: diff `Target.getTargets` before/after |
| 4 | key events lack code/keyCode/Shift | should | accepted: US-layout table, Shift wrapping |
| 5 | Meta+A doesn't select-all on mac via CDP | should | accepted: `commands:["selectAll"]` |
| 6 | mouse `buttons` missing | should | accepted |
| 7 | forbidden list → allowlist | should | accepted |
| 8 | stale refs across navigation may hit wrong node | should | accepted: refuse refs if URL changed since snapshot |
| 9 | focus emulation per session → focus/blur flicker per command | should | accepted as a test (probe logs focus/blur) |
| 10 | scrollable containers | should | accepted: wheel over the target's ancestor, re-measure |
| 11 | hrefs always | should | accepted |
| cut | pacing caps, frame walking, `tabs`, `js`, `wait <s>`, `--enter`, block-text heuristic, per-call world names | cut | accepted all; caps recorded as deferred (TELLS D1) |
| nits | transitionType typed; D12/D2 deferred; real-mouse jump note; native select check | nit | accepted |

## Reviewer's assumptions (to be proven by tests, not trusted)
Enter needs `text:"\r"`; mac `commands`; openerId for noopener; backend ids per process; emulation cleared on detach; default
`buttons`; isolated world reuse by name; EZLinks widgets (select vs custom).
