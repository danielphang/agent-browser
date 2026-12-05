# Automation tells — catalog, mitigations, regression tests

Living document. Every tell gets: mitigation, a test in `stealth-check/`, and status.
Status: **TESTED** (passes in harness; a quoted name like "click: …" is a gating check in `stealth-check/t_abx.py`) · **PROBE** (harness checks it, not yet run against abx) · **TODO** (no test yet) · **RESEARCH** (unclear if it's a real tell).
When a site blocks us, add the suspected tell here first, then a test, then the fix.

## A. Launch / environment
| # | Tell | Mitigation | Test | Status |
|---|---|---|---|---|
| A1 | `navigator.webdriver === true` (from `--enable-automation`) | Chrome launched by `bin/agent-chrome`, never by a framework | probe `webdriver`; t_abx.py "probe: webdriver false everywhere", "launch: exact Chrome flags" | TESTED |
| A2 | "controlled by automated test software" infobar | same as A1 | screenshot of window chrome | TODO (needs screen capture permission) |
| A3 | `HeadlessChrome` in UA | headful only | probe `ua` | TESTED (headless=new still leaks it) |
| A4 | Headless fingerprint (SwiftShader WebGL, 800×600 screen, outer=inner size, Notification perms) | headful only | probe `hw` (unmasked WebGL renderer not SwiftShader/llvmpipe/software, screen ≠ 800×600, outer > inner, `Notification.permission` consistent with `permissions.query`); t_abx.py "probe: no headless traits (A4)". No negative control (a software renderer needs launch flags) | TESTED locally (`evidence/issues/16-local-probes/r1-coder/integration.txt`) |
| A5 | Chromium / Chrome-for-Testing brands in UA-CH | stable Google Chrome only | probe `brands` includes `Google Chrome` | TESTED |
| A6 | "Unsupported command-line flag" bar (`--disable-blink-features=…`) | don't pass the flag (not needed, A1) | t_abx.py "launch: exact Chrome flags" (abx's flags are exactly the expected set); the bar itself is not screenshotted | TESTED (mitigation) |
| A7 | Debug port discoverable from the page (page probes `ws://127.0.0.1:9222`, a known port-scan technique) | bind 127.0.0.1; non-default port; rely on Chrome Local Network Access gating | public-origin page tries ws/fetch to the port | RESEARCH |
| A8 | Cold profile (no history/cookies, fresh install) | persistent `~/.agent-chrome`, human warm-up, real logins | n/a (operational) | — |
| A10 | Fully occluded window → page `hidden`, timers/rAF throttled (reliability + tell; `env.timing.coarse`, `beh.focus.never_visible`) | keep agent windows partially visible / on a separate Space?; rely on focus emulation | cover window fully, probe `vis` + input timing | RESEARCH |
| A11 | Main frame vs iframe vs Web Worker disagree on core fields (`env.tamper.context`) — only happens if something is overridden in the page but not the worker | never emulate (B7); no injected scripts | probe `ctx`: UA, platform, languages, hardwareConcurrency, time zone in main frame vs fresh iframe vs dedicated worker; t_abx.py "probe: iframe and worker agree with the main frame (A11)"; control `index.html?tamper=1` (main-frame override) is flagged | TESTED locally (`evidence/issues/16-local-probes/r1-coder/integration.txt`) |
| A9 | Overridden UA / viewport / timezone / locale mismatching the OS | never emulate anything; no viewport override | probe inner vs outer size, `Intl` tz vs IP geo | PROBE (partial) |

## B. Protocol (CDP) leaks
| # | Tell | Mitigation | Test | Status |
|---|---|---|---|---|
| B1 | `Runtime.enable` / `Console.enable` (prepareStackTrace console probe) | patchright; abx never enables Runtime/Console | probe `cdpNow`; t_abx.py "probe: no cdpNow/cdpEver" | TESTED (patchright 0/7, agent-browser 6/9) |
| B2 | Framework globals (`__pwInitScripts`, `__playwright__binding__`, `cdc_`, `__puppeteer…`) | patchright; no `expose_binding`/init scripts | probe `globals`; t_abx.py "probe: no automation globals" | TESTED |
| B3 | Evaluate stack signatures (`__playwright_evaluation_script__`, `pptr:`) visible to page hooks | evaluate in isolated world only; avoid `eval` on main world | probe `b3`: 13 DOM APIs wrapped in the main world, a stack frame not from the page origin counts as foreign; t_abx.py "probe: no foreign stack frames in hooked DOM APIs (B3)"; control: a raw main-world `Runtime.evaluate` (test code) shows up as `at <anonymous>:1:10` | TESTED locally (`evidence/issues/16-local-probes/r1-coder/integration.txt`) |
| B4 | Patched natives (`Function.prototype.toString` ≠ `[native code]`) | no JS injection/stealth plugins | probe `webdriverGetterNative` + more natives | PROBE |
| B5 | Background/unfocused tab receiving input (`visibilityState=hidden`, `hasFocus()=false` at click time) | one window per agent (its tab is genuinely foreground) + patchright focus emulation | probe `inputHidden`/`inputUnfocused`; t_abx.py "probe: no input while hidden/unfocused (B5)" | TESTED (0 hidden/unfocused inputs in all 5 layouts — but see B6) |
| B6 | Focus emulation side-effect: several tabs report `visible`+`hasFocus()` simultaneously (impossible for a human); detectable by a site comparing its own tabs (BroadcastChannel/localStorage) | never run 2 tabs of the same site at once (pacing: one in-flight per domain); one window per agent | cross-tab probe: two same-origin tabs report focus via BroadcastChannel | TODO (observed in harness: tab-bg & tab-front both focused; t_abx.py prints per-command focus/blur as INFO "B6 focus/blur during …", not gating) |
| B8 | Navigation metadata from CDP `Page.navigate` (abx `open`) may differ from a typed URL or a clicked link: `Sec-Fetch-Site/-User`, `Referer`, `Upgrade-Insecure-Requests` (`hdr.fetch_meta.impossible`, `beh.nav.referer_broken`) | prefer clicking the site's own links; `open` only for the entry URL | server logs request headers; compare abx `open` vs human-typed URL vs link click | TODO [UNTESTED] |
| B9 | Request interception / resource blocking (`page.route`, `Fetch.enable`) → no CSS/JS/images fetched, odd timing (`beh.nav.no_assets`) | never route or block anything | server counts asset requests per page load | TODO |
| B10 | Side-channel HTTP to the target site from outside the browser (agent uses curl/WebFetch/requests, or `fetch()` via evaluate): tool TLS + UA, no cookies, no page before API (`tls.known_tool`, `hdr.ua.tool` = hard override ≥80, `beh.nav.api_direct`) | SKILL forbids it; abx has no raw-fetch command; evaluate is read-only DOM | review SKILL + abx command list | TODO |
| B7 | Emulation overrides patchright may send (`setDeviceMetricsOverride` when a viewport is set, `setEmulatedMedia`) | connect with no viewport (`no_viewport`), never set media/locale/tz | probe inner/outer size, matchMedia vs OS settings | PROBE |
| B11 | Tab closed by `Page.close` on its own session (#106: `abx back` in an adopted tab with no previous page). Chrome runs the same path as a person's tab close: `beforeunload` first, then `pagehide`/`visibilitychange`/`unload`; nothing runs in any page and no domain is enabled. `Target.closeTarget` (r1) skipped `beforeunload` (pagehide only), a sequence a person's close never makes, and silently discarded leave-guarded pages (V106-1, `evidence/issues/106-close-tab-opener/r1-verifier/repro-branch.txt`); it is now on the never list. A page that cancels `beforeunload` after user activation gets Chrome's "Leave site?" and stays open: abx exits 3 and leaves the choice to the user. Residuals: (a) Chrome picks the tab it shows next by its own rules (the opener, or another tab the opener opened earlier); abx cannot show the opener without a forbidden method, and `visibilityState` cannot tell (it follows focus emulation and occlusion: `evidence/issues/106-close-tab-opener/r1-coder/spike-visibility-NOTE.md`), so in that case the next act goes to a tab that is not the shown one, under focus emulation (B6 class); (b) Chrome's own UI close paths were not driven side by side (no allowed way to send a browser Cmd+W); the match rests on `Page.close` being documented to run `beforeunload` hooks and on the observed sequence | only for tabs the agent's own tab opened; never the agent window; never `Target.activateTarget` / `Page.bringToFront` / `Target.closeTarget` | unit `test_back_close.py`, `test_allowlist.py` NEVER; t_abx.py "back: no previous page in an adopted tab closes it…", "back: click in the opener after the close lands visible and focused (#106)", "back: closing an adopted tab runs its beforeunload first…", "back: a tab kept open by "Leave site?" is handed to the user…"; probe-wide B5 check covers the opener after the close | PROBE (local) |

## C. Input behaviour
| # | Tell | Mitigation | Test | Status |
|---|---|---|---|---|
| C1 | Untrusted events (`isTrusted=false`, JS `el.click()`) | CDP Input only | probe `untrustedInput`; t_abx.py "probe: no untrusted input" | TESTED (zendriver `.click()` fails) |
| C2 | Click without preceding mouse movement / pointer teleport / straight line (`beh.pointer.teleport`, `beh.pointer.linear`) | curved path (Bezier + jitter), 10–40 moves | count `mousemove` before each click; t_abx.py "click: >=10 mousemoves before the click", "probe: every mousedown preceded by >=10 moves, buttons==1". Path straightness: unit test only (`test_human.py::test_long_path_is_not_a_straight_line`) | TESTED (teleport); linear: unit only |
| C3 | Click at exact element centre | random point inside inner 60% of box | log offset from centre; t_abx.py prints "click: offset from centre (C3)" as INFO only (no assertion); unit test `test_human.py::test_click_point_inside_inner_60_percent_and_not_fixed` | TODO (harness logs, does not gate) |
| C4 | Zero mousedown→mouseup time | 40–140 ms hold | log down→up Δt; t_abx.py "click: mousedown buttons==1, mouseup buttons==0, hold>=30ms" | TESTED |
| C5 | Text inserted with no key events (`fill`/`insertText`) | `keyboard.type` per key | probe keydown count vs chars; t_abx.py "type: value and keydowns == chars typed" | TESTED (fill=0 keys, type=5) |
| C6 | Uniform keystroke timing — both flight (between keys) and dwell (down→up); rule fires at sd < 5 ms (`beh.key.uniform`). Playwright `keyboard.type` sends down/up back-to-back | own loop: `keyboard.down`, 50–120 ms dwell, `up`, log-normal flight, occasional pauses | log dwell + flight Δt sd; t_abx.py "type: key timing sd > 5 ms (dwell, flight)" | TESTED |
| C7 | Instant `scrollTo` jumps | mouse-wheel steps with easing | log wheel events vs scroll jumps; t_abx.py "scroll command: wheel steps", "probe: no scroll without wheel (C7/C11)" | TESTED |
| C9 | Mouse-move timing: Playwright `mouse.move(steps=n)` sends a straight line with **no delay** between steps [SOURCE: patchright coreBundle `Mouse.move`] → burst of moves, constant speed (`speed_sd`, `sample_interval_sd_ms`) | own move loop: 8–16 ms jittered intervals, Fitts-like total duration, ease-in/out velocity | probe logs move intervals, speed sd, straight-segment ratio — not yet: t_abx.py counts moves only. Unit tests `test_human.py::test_path_intervals_8_to_16_ms_and_at_least_10_moves`, `…duration_within_formula_25pct`, `…eases_in_and_out` | TODO (unit only) |
| C10 | Mouse position resets to (0,0) on every reconnect [SOURCE: `Mouse` ctor `_x = 0`] → since abx reconnects per command, every path would start at the top-left corner | persist last pointer position per agent in `~/.abx`; dispatch `Input.dispatchMouseEvent` ourselves from that point | probe logs first mousemove of each command; t_abx.py "probe: never a mousemove at (0,0) (C10)" (every abx command is a new process) | TESTED |
| C11 | Programmatic scroll before click: `locator.click/hover/fill` call `DOM.scrollIntoViewIfNeeded` / `scrollIntoView` [SOURCE] → scroll with no wheel (`wheel_vs_programmatic_ratio`) | never use locator actions; resolve ref → box, wheel-scroll into view, mouse-click at coordinates | probe counts scrolls not preceded by wheel; t_abx.py "scroll container: inner button clicked via wheel", "far target: page wheel-scrolled then clicked", "probe: no scroll without wheel (C7/C11)" | TESTED |
| C12 | Programmatic focus: typing into a field that was never clicked (`locator.type`/`press_sequentially` focus via script) | click the field (C2–C4) before typing | probe: focus with no pointerdown/Tab; t_abx.py "type: field clicked before typing (no programmatic focus)" | TESTED |
| C13 | Modifier key events with `KeyboardEvent.location` 0 (a real left Shift/Meta reports 1) — found by verifier r1 | send `location:1` for left modifiers (done) | probe logs `location` on keydown — not yet; unit test `test_focus.py::test_left_modifiers_carry_location_1` only | TODO (unit only) |
| C14 | Screenshot coordinates in device px vs CSS px → clicks at 2× offsets (reliability, and clicks landing on wrong elements) | screenshots captured at CSS scale (`page.py` clip `scale: 1/devicePixelRatio`); `click x,y` takes CSS px, so a screenshot point is a click point | t_abx.py "screenshot" checks only that a PNG is written, not its size; no check clicks a point | TODO (no size check) |
| C15 | Non-ASCII text without the events a real keyboard/IME makes (#10). `Input.insertText` = text with no key events (C5). On macOS, dead-key accents and CJK IMEs go through composition (`compositionstart/end`, `inputType: insertCompositionText`, keyCode 229), which `Input.dispatchKeyEvent` cannot produce. Residual: abx sends one plain trusted keyDown(text)+keyUp per char → `insertText`, no composition; CJK/emoji/€ and Unicode spaces (U+3000, NBSP) carry `code: ""`, keyCode 0 (no physical key claimed). abx sends one keystroke per code point: outside the BMP (😀, 𠀀) Chrome's `keypress` reports a lone high surrogate as charCode/keyCode (55357, 55360), and a combining mark (U+0301) or variation selector (U+FE0F in ❤️) gets its own keydown; the text still lands (verifier `evidence/issues/10-type-non-ascii/r1-verifier/e2e-summary.txt`). A detector that expects composition for CJK, or a layout-consistent `code` for accents, could flag it | accented Latin letter = its base letter's key (`é` → `KeyE`/69, capitals with Shift), as a layout with that letter reports it; never fake IME (`key: "Process"`/229 also fires a `keypress`, which a real IME never does: spike `evidence/issues/10-type-non-ascii/r1-coder/spike-variants.txt`) | t_abx.py "type: non-ASCII lands…"; probe logs beforeinput/input/composition | TESTED locally (`evidence/issues/10-type-non-ascii/`); residual composition gap ACCEPTED |
| C16 | Native `<select>` changed with no key or click behind it (script sets `value`/`selectedIndex`, synthetic `change`) | `abx select`: click, type-ahead with trusted keys, click to close (#6) | t_abx `select:` checks (trusted keydowns on the select, trusted `input`+`change`, no programmatic focus); unit `test_no_script_value_setting` | PROBE (passes on the local page, screen locked) |
| C17 | `abx select` side effects a page could see (#6): (a) the click that opens the menu shows a 1–10 ms mousedown→mouseup on the select (measured, screen locked; the 40–140 ms hold is sent, the page sees it compressed — on a real Mac the menu would swallow the mouseup instead); (b) type-ahead passes through options sharing the first letters, one trusted `change` each, including an empty placeholder (`Choose…`, value `''`) when its first letter matches (United States → Canada: `''` then `ca`, verifier r1 `verify.txt`); when typing stops on a look-alike, abx waits >1 s and presses the first letter again, one `change` per option walked (`2` with `10` selected: 20, 21 … 29, 2) (a keyboard user on Windows/Linux does the same; a Mac mouse user makes one) | none yet; `abx select` types only until the option is selected | `evidence/issues/6-native-select/r1-coder/proof.txt` | RESEARCH |
| C8 | Event property oddities from CDP dispatch (`screenX/Y` vs `clientX/Y`, `movementX`, `pointerType`, `sourceCapabilities`) | match real values if a gap is found | compare a human click vs abx click field-by-field | RESEARCH |

## D. Behaviour / pacing / network
| # | Tell | Mitigation | Test | Status |
|---|---|---|---|---|
| D1 | Superhuman action rate; also too-regular gaps (`beh.timing.regular`: CV < 0.05) and per-window caps (10 s / 1 min / 10 min / 1 h / 24 h per session, IP, query) | pacing engine with multi-window budgets per domain; log-normal gaps, CV ≥ 0.3 | abx unit test on pacing timings; t_abx.py "caps: …" | TESTED locally (#12: per-domain caps 5/10s · 20/1m · 120/10m · 400/1h · 2000/24h, `evidence/issues/12-pacing-window-caps/`); per-IP/per-query caps not modelled (one IP; abx has no notion of a query) |
| D2 | No dwell/read time after navigation; multi-field form done in < 1 s; first API call < 150 ms after page (`beh.timing.fast`) | log-normal dwell scaled by page text length; per-field think time | same | TODO |
| D3 | Deep-link jumping with no referrer / site navigation | prefer site UI for multi-step flows | — | — |
| D4 | Parallel tabs hitting one domain | one in-flight action per domain | — | TODO |
| D5 | Datacenter/VPN/Tor IP, forwarding headers, prior blocks on the IP (`net.*`) | home residential IP, no proxy/VPN while the agent runs | — | operational |
| D6 | TLS/HTTP2/TCP fingerprint, header set/order, client hints (`tls.*`, `h2.*`, `tcp.*`, `hdr.*`) | real Chrome on the real OS (intrinsic); never emulate UA | header parity: server logs abx-driven vs human-driven headers | intrinsic; parity test TODO |
| D7 | Retrying hard after a challenge; challenge loops (≥5 unsolved → block, `chal.loop`) | backoff + human handoff on challenge; ≤1 reload of a challenge page | t_abx.py "challenge: block page -> exit 3 + handoff message", "challenge: multiplier bumped + screenshot" (reload count not checked) | TESTED (handoff + backoff) |
| D8 | Periodic/scheduled runs (same minute every hour/day, 24/7 polling: `beh.timing.periodic`, `pat.no_sleep`) | jitter scheduled start by minutes; back off when nothing changes; no all-night polling — skill guidance (`skills/browser/SKILL.md` "Recurring checks"); abx itself does not detect periodic runs | — | skill guidance only |
| D9 | Honeypots: hidden links/fields (`display:none`, off-screen, opacity 0, `email_confirm`-style inputs, robots-Disallow paths) — hard override ≥80 (`beh.nav.honeypot`). An a11y snapshot can list visually hidden elements | snapshot marks/omits non-visible elements; abx refuses to click/type into an element that isn't visible or isn't the hit-test target at the click point (`elementFromPoint` in isolated world); never visit Disallow paths | honeypot link + field on probe page; abx must refuse: t_abx.py "snapshot: display:none honeypot not listed", "honeypot: opacity-0 link refused", "honeypot: off-screen input refused", "honeypot: covered button refused", "honeypot: covered StaticText refused", "honeypot: opacity-0 StaticText refused" (#66) (robots Disallow not checked) | TESTED |
| D10 | Enumeration / coverage / repeats (walking dates day by day, same query again: `pat.enumeration`, `pat.coverage`, `pat.repeat`, per-query limit) | ask only what the task needs; cache results within a run; no systematic sweeps; abx counts identical repeated queries. A real sweep looks like enumeration whatever we do | — | TODO |
| D11 | URL guessing → 4xx (`pat.errors`) | navigate via site UI; never guess URLs | — | TODO |
| D12 | Ignoring `Retry-After` (early retry doubles the penalty) | after an act lands on a 429/503 document (status read in the isolated world, no Network domain), the domain is held 120 s × 2^(n−1) (n-th in a row, cap 30 min, +0–20 % jitter), persisted per domain; `Retry-After` itself is unreadable without the Network domain, so a longer explicit value is still undercut | `t_abx.py` "429:" checks ([::1] server answering 429) | partial (#13) |
| D13 | Captcha farming (solver services, solving from another device/IP: `chal.farmed`) | user solves in the same agent window; never a solver service | — | operational |
| D14 | Session churn / cookie dropping (`pat.session_churn`, `hdr.cookie.never_returned`) | persistent profile; never clear cookies, never incognito; parallel agents never share a domain (one profile = one session) | — | intrinsic |

## External checks (run periodically, record in TESTS.md)
CreepJS, browserscan.net/bot-detection, bot.sannysoft.com, deviceandbrowserinfo.com/are_you_a_bot,
a Cloudflare Turnstile demo, plus the sites the user actually uses.

## Coverage vs "Research Bot Protection Server: Design" (2026-12-02)
Every rule in that doc, mapped to our tells. "Intrinsic" = passes because it's real Chrome on this Mac on the home IP, not because of anything abx does.
| Doc rules | Our tell(s) | Where we stand |
|---|---|---|
| `net.asn.*`, `net.ip.prior_block`, `net.forwarded.present`, `tcp.os_mismatch` | D5, D6 | intrinsic (home IP, no VPN) |
| `tls.*`, `h2.*` | D6 | intrinsic (same Chrome binary as a human) |
| `hdr.ua.*`, `hdr.ch.*`, `hdr.accept.*`, `hdr.lang.*`, `hdr.order.*`, `hdr.h2.forbidden` | D6, A9, B7 | intrinsic if we never emulate; parity test TODO |
| `hdr.fetch_meta.*`, `hdr.origin.foreign` | B8, B10 | **open** — CDP navigation metadata untested |
| `hdr.cookie.never_returned` | D14 | intrinsic |
| `env.webdriver` | A1 | TESTED |
| `env.automation.artefact` | B2 | TESTED |
| `env.automation.protocol` (console serialisation side effect) | B1 | TESTED (patchright 0 hits) |
| stack-trace format | B3 | TESTED locally |
| `env.tamper.native` | B4 | PROBE (we inject nothing) |
| `env.tamper.context` | A11 | TESTED locally |
| `env.ua.header_mismatch`, `env.os/browser.mismatch`, `env.lang.header_mismatch`, `env.tz.geo`, `env.hardware/screen.implausible` | A9, B7 | intrinsic if no emulation |
| `env.headless.traits` | A3, A4 | TESTED (headful) |
| `env.timing.coarse`, `beh.focus.never_visible` | A10 | RESEARCH |
| `env.probe.*`, `beh.nav.no_probe` | — | intrinsic (we never block scripts) |
| `env.device.shared` | — | intrinsic (one machine, one IP) |
| `beh.nav.api_direct`, `beh.nav.referer_broken`, request tokens | B10, D3, B8 | SKILL rule: use the site UI |
| `beh.nav.no_assets` | B9 | never block resources |
| `beh.nav.honeypot` | D9 | TESTED (abx refuses hidden/covered targets) |
| `beh.input.none`, `beh.pointer.teleport`, `beh.pointer.linear` | C2, C9, C10 | C2 (teleport), C10 TESTED; C9 and linearity unit-only |
| `beh.click.centred` | C3 | TODO (logged, not gated) |
| `beh.input.untrusted` | C1 | TESTED |
| `beh.key.uniform`, `beh.key.injected` | C5, C6 | TESTED (C6: dwell and flight) |
| scroll `wheel_vs_programmatic_ratio` | C7, C11 | TESTED |
| `beh.timing.fast/regular/periodic`, `pat.no_sleep` | D1, D2, D8 | pacing design |
| `vol.limit.*` (multi-window caps), 429 `Retry-After` | D1, D12 | pacing design |
| `pat.enumeration/coverage/repeat` | D10 | partly unavoidable for sweep tasks |
| `pat.errors` | D11 | SKILL rule |
| `pat.session_churn`, `pat.device_spread`, `pat.fleet` | D14 | intrinsic |
| `tok.binding.*`, `tok.shared` | — | intrinsic (same profile, IP, Chrome); a Chrome auto-update mid-token re-challenges, same as for a human |
| `chal.farmed`, `chal.loop` | D13, D7 | handoff design |

Not covered by that doc but in ours: B5/B6 (focus emulation, cross-tab focus), A2/A6 (infobars), C8 (CDP event properties).
