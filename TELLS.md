# Automation tells — catalog, mitigations, regression tests

Living document. Every tell gets: mitigation, a test in `stealth-check/`, and status.
Status: **TESTED** (passes in harness) · **PROBE** (harness checks it, not yet run against abx) · **TODO** (no test yet) · **RESEARCH** (unclear if it's a real tell).
When a site blocks us, add the suspected tell here first, then a test, then the fix.

## A. Launch / environment
| # | Tell | Mitigation | Test | Status |
|---|---|---|---|---|
| A1 | `navigator.webdriver === true` (from `--enable-automation`) | Chrome launched by `bin/agent-chrome`, never by a framework | probe `webdriver` | TESTED |
| A2 | "controlled by automated test software" infobar | same as A1 | screenshot of window chrome | TODO (needs screen capture permission) |
| A3 | `HeadlessChrome` in UA | headful only | probe `ua` | TESTED (headless=new still leaks it) |
| A4 | Headless fingerprint (SwiftShader WebGL, 800×600 screen, outer=inner size, Notification perms) | headful only | probe `hw` (unmasked WebGL renderer not SwiftShader/llvmpipe/software, screen ≠ 800×600, outer > inner, `Notification.permission` consistent with `permissions.query`); t_abx.py "probe: no headless traits (A4)". No negative control (a software renderer needs launch flags) | TESTED locally (`evidence/issues/16-local-probes/r1-coder/integration.txt`) |
| A5 | Chromium / Chrome-for-Testing brands in UA-CH | stable Google Chrome only | probe `brands` includes "Google Chrome" | TESTED |
| A6 | "Unsupported command-line flag" bar (`--disable-blink-features=…`) | don't pass the flag (not needed, A1) | screenshot | TODO |
| A7 | Debug port discoverable from the page (page probes `ws://127.0.0.1:9222`, a known port-scan technique) | bind 127.0.0.1; non-default port; rely on Chrome Local Network Access gating | public-origin page tries ws/fetch to the port | RESEARCH |
| A8 | Cold profile (no history/cookies, fresh install) | persistent `~/.agent-chrome`, human warm-up, real logins | n/a (operational) | — |
| A10 | Fully occluded window → page `hidden`, timers/rAF throttled (reliability + tell; `env.timing.coarse`, `beh.focus.never_visible`) | keep agent windows partially visible / on a separate Space?; rely on focus emulation | cover window fully, probe `vis` + input timing | RESEARCH |
| A11 | Main frame vs iframe vs Web Worker disagree on core fields (`env.tamper.context`) — only happens if something is overridden in the page but not the worker | never emulate (B7); no injected scripts | probe `ctx`: UA, platform, languages, hardwareConcurrency, time zone in main frame vs fresh iframe vs dedicated worker; t_abx.py "probe: iframe and worker agree (A11)"; control `index.html?tamper=1` (main-frame override) is flagged | TESTED locally (`evidence/issues/16-local-probes/r1-coder/integration.txt`) |
| A9 | Overridden UA / viewport / timezone / locale mismatching the OS | never emulate anything; no viewport override | probe inner vs outer size, `Intl` tz vs IP geo | PROBE (partial) |

## B. Protocol (CDP) leaks
| # | Tell | Mitigation | Test | Status |
|---|---|---|---|---|
| B1 | `Runtime.enable` / `Console.enable` (prepareStackTrace console probe) | patchright; abx never enables Runtime/Console | probe `cdpNow` | TESTED (patchright 0/7, agent-browser 6/9) |
| B2 | Framework globals (`__pwInitScripts`, `__playwright__binding__`, `cdc_`, `__puppeteer…`) | patchright; no `expose_binding`/init scripts | probe `globals` | TESTED |
| B3 | Evaluate stack signatures (`__playwright_evaluation_script__`, `pptr:`) visible to page hooks | evaluate in isolated world only; avoid `eval` on main world | probe `b3`: 13 DOM APIs wrapped in the main world, a stack frame not from the page origin counts as foreign; t_abx.py "probe: no foreign stack frames (B3)"; control: a raw main-world `Runtime.evaluate` (test code) shows up as `at <anonymous>:1:10` | TESTED locally (`evidence/issues/16-local-probes/r1-coder/integration.txt`) |
| B4 | Patched natives (`Function.prototype.toString` ≠ `[native code]`) | no JS injection/stealth plugins | probe `webdriverGetterNative` + more natives | PROBE |
| B5 | Background/unfocused tab receiving input (`visibilityState=hidden`, `hasFocus()=false` at click time) | one window per agent (its tab is genuinely foreground) + patchright focus emulation | probe `inputHidden`/`inputUnfocused` | TESTED (0 hidden/unfocused inputs in all 5 layouts — but see B6) |
| B6 | Focus emulation side-effect: several tabs report `visible`+`hasFocus()` simultaneously (impossible for a human); detectable by a site comparing its own tabs (BroadcastChannel/localStorage) | never run 2 tabs of the same site at once (pacing: one in-flight per domain); one window per agent | cross-tab probe: two same-origin tabs report focus via BroadcastChannel | TODO (observed in harness: tab-bg & tab-front both focused) |
| B8 | Navigation metadata from CDP `Page.navigate` (abx `open`) may differ from a typed URL or a clicked link: `Sec-Fetch-Site/-User`, `Referer`, `Upgrade-Insecure-Requests` (`hdr.fetch_meta.impossible`, `beh.nav.referer_broken`) | prefer clicking the site's own links; `open` only for the entry URL | server logs request headers; compare abx `open` vs human-typed URL vs link click | TODO [UNTESTED] |
| B9 | Request interception / resource blocking (`page.route`, `Fetch.enable`) → no CSS/JS/images fetched, odd timing (`beh.nav.no_assets`) | never route or block anything | server counts asset requests per page load | TODO |
| B10 | Side-channel HTTP to the target site from outside the browser (agent uses curl/WebFetch/requests, or `fetch()` via evaluate): tool TLS + UA, no cookies, no page before API (`tls.known_tool`, `hdr.ua.tool` = hard override ≥80, `beh.nav.api_direct`) | SKILL forbids it; abx has no raw-fetch command; evaluate is read-only DOM | review SKILL + abx command list | TODO |
| B11 | `Page.enable` on the page's session (#8: needed to receive `Page.fileChooserOpened`). No page-visible effect known (it is not the console-serialisation leak of `Runtime.enable`, B1) | only inside `abx upload`, undone in `finally` (interception off, `Page.disable`); session ends with the command | probe after upload: cdpNow/cdpEver false, no untrusted input, no globals (`t_upload.py`) | TESTED locally (`evidence/issues/8-file-upload/r1-coder/integration-upload.txt`) |
| B7 | Emulation overrides patchright may send (`setDeviceMetricsOverride` when a viewport is set, `setEmulatedMedia`) | connect with no viewport (`no_viewport`), never set media/locale/tz | probe inner/outer size, matchMedia vs OS settings | PROBE |

## C. Input behaviour
| # | Tell | Mitigation | Test | Status |
|---|---|---|---|---|
| C1 | Untrusted events (`isTrusted=false`, JS `el.click()`) | CDP Input only | probe `untrustedInput` | TESTED (zendriver `.click()` fails) |
| C2 | Click without preceding mouse movement / pointer teleport / straight line (`beh.pointer.teleport`, `beh.pointer.linear`) | curved path (Bezier + jitter), 10–40 moves | count `mousemove` before each click | TODO |
| C3 | Click at exact element centre | random point inside inner 60% of box | log offset from centre | TODO |
| C4 | Zero mousedown→mouseup time | 40–140 ms hold | log down→up Δt | TODO |
| C5 | Text inserted with no key events (`fill`/`insertText`) | `keyboard.type` per key | probe keydown count vs chars | TESTED (fill=0 keys, type=5) |
| C6 | Uniform keystroke timing — both flight (between keys) and dwell (down→up); rule fires at sd < 5 ms (`beh.key.uniform`). Playwright `keyboard.type` sends down/up back-to-back | own loop: `keyboard.down`, 50–120 ms dwell, `up`, log-normal flight, occasional pauses | log dwell + flight Δt sd | TODO |
| C7 | Instant `scrollTo` jumps | mouse-wheel steps with easing | log wheel events vs scroll jumps | TODO |
| C9 | Mouse-move timing: Playwright `mouse.move(steps=n)` sends a straight line with **no delay** between steps [SOURCE: patchright coreBundle `Mouse.move`] → burst of moves, constant speed (`speed_sd`, `sample_interval_sd_ms`) | own move loop: 8–16 ms jittered intervals, Fitts-like total duration, ease-in/out velocity | probe logs move intervals, speed sd, straight-segment ratio | TODO |
| C10 | Mouse position resets to (0,0) on every reconnect [SOURCE: `Mouse` ctor `_x = 0`] → since abx reconnects per command, every path would start at the top-left corner | persist last pointer position per agent in `~/.abx`; dispatch `Input.dispatchMouseEvent` ourselves from that point | probe logs first mousemove of each command | TODO |
| C11 | Programmatic scroll before click: `locator.click/hover/fill` call `DOM.scrollIntoViewIfNeeded` / `scrollIntoView` [SOURCE] → scroll with no wheel (`wheel_vs_programmatic_ratio`) | never use locator actions; resolve ref → box, wheel-scroll into view, mouse-click at coordinates | probe counts scrolls not preceded by wheel | TODO |
| C12 | Programmatic focus: typing into a field that was never clicked (`locator.type`/`press_sequentially` focus via script) | click the field (C2–C4) before typing | probe: focus with no pointerdown/Tab | TODO |
| C13 | Modifier key events with `KeyboardEvent.location` 0 (a real left Shift/Meta reports 1) — found by verifier r1 | send `location:1` for left modifiers | probe logs `location` on keydown | TODO (fix in coder r2) |
| C14 | Screenshot coordinates in device px vs CSS px → clicks at 2× offsets (reliability, and clicks landing on wrong elements) | screenshots captured at CSS scale; bounds-check click points | — | TODO (fix in coder r2) |
| C15 | Non-ASCII text without the events a real keyboard/IME makes (#10). `Input.insertText` = text with no key events (C5). On macOS, dead-key accents and CJK IMEs go through composition (`compositionstart/end`, `inputType: insertCompositionText`, keyCode 229), which `Input.dispatchKeyEvent` cannot produce. Residual: abx sends one plain trusted keyDown(text)+keyUp per char → `insertText`, no composition; CJK/emoji/€ and Unicode spaces (U+3000, NBSP) carry `code: ""`, keyCode 0 (no physical key claimed). abx sends one keystroke per code point: outside the BMP (😀, 𠀀) Chrome's `keypress` reports a lone high surrogate as charCode/keyCode (55357, 55360), and a combining mark (U+0301) or variation selector (U+FE0F in ❤️) gets its own keydown; the text still lands (verifier `evidence/issues/10-type-non-ascii/r1-verifier/e2e-summary.txt`). A detector that expects composition for CJK, or a layout-consistent `code` for accents, could flag it | accented Latin letter = its base letter's key (`é` → `KeyE`/69, capitals with Shift), as a layout with that letter reports it; never fake IME (`key: "Process"`/229 also fires a `keypress`, which a real IME never does: spike `evidence/issues/10-type-non-ascii/r1-coder/spike-variants.txt`) | t_abx.py "type: non-ASCII lands…"; probe logs beforeinput/input/composition | TESTED locally (`evidence/issues/10-type-non-ascii/`); residual composition gap ACCEPTED |
| C16 | File chosen with no chooser interaction (#8): `DOM.setFileInputFiles` alone gives trusted `input`/`change` with no mousedown/click on the page and no user activation, ever. A person always clicks something that opens the dialog | `abx upload` clicks the ref (human click, C2–C4, D9 guard) with the chooser intercepted, then sets the files on the input Chrome names after 1–3 s. Page sees: mousedown/click on the input (or the button that calls `input.click()`), then trusted input/change ~1–3 s later. Residuals: no window blur/focus around the dialog (a real file sheet takes focus; unmeasured, needs a real dialog on an unlocked screen); a refused upload leaves a click with no `cancel` event | `stealth-check/t_upload.py` (`upload.html` logs click/input/change trust, user activation, the last mousedown, the files) | TESTED locally (`evidence/issues/8-file-upload/r1-coder/integration-upload.txt`); residuals RESEARCH |
| C8 | Event property oddities from CDP dispatch (`screenX/Y` vs `clientX/Y`, `movementX`, `pointerType`, `sourceCapabilities`) | match real values if a gap is found | compare a human click vs abx click field-by-field | RESEARCH |

## D. Behaviour / pacing / network
| # | Tell | Mitigation | Test | Status |
|---|---|---|---|---|
| D1 | Superhuman action rate; also too-regular gaps (`beh.timing.regular`: CV < 0.05) and per-window caps (10 s / 1 min / 10 min / 1 h / 24 h per session, IP, query) | pacing engine with multi-window budgets per domain; log-normal gaps, CV ≥ 0.3 | abx unit test on pacing timings | TODO |
| D2 | No dwell/read time after navigation; multi-field form done in < 1 s; first API call < 150 ms after page (`beh.timing.fast`) | log-normal dwell scaled by page text length; per-field think time | same | TODO |
| D3 | Deep-link jumping with no referrer / site navigation | prefer site UI for multi-step flows | — | — |
| D4 | Parallel tabs hitting one domain | one in-flight action per domain | — | TODO |
| D5 | Datacenter/VPN/Tor IP, forwarding headers, prior blocks on the IP (`net.*`) | home residential IP, no proxy/VPN while the agent runs | — | operational |
| D6 | TLS/HTTP2/TCP fingerprint, header set/order, client hints (`tls.*`, `h2.*`, `tcp.*`, `hdr.*`) | real Chrome on the real OS (intrinsic); never emulate UA | header parity: server logs abx-driven vs human-driven headers | intrinsic; parity test TODO |
| D7 | Retrying hard after a challenge; challenge loops (≥5 unsolved → block, `chal.loop`) | backoff + human handoff on challenge; ≤1 reload of a challenge page | — | TODO |
| D8 | Periodic/scheduled runs (same minute every hour/day, 24/7 polling: `beh.timing.periodic`, `pat.no_sleep`) | jitter scheduled start by minutes; back off when nothing changes; no all-night polling — skill guidance (`skills/browser/SKILL.md` "Recurring checks"); abx itself does not detect periodic runs | — | skill guidance only |
| D9 | Honeypots: hidden links/fields (`display:none`, off-screen, opacity 0, `email_confirm`-style inputs, robots-Disallow paths) — hard override ≥80 (`beh.nav.honeypot`). An a11y snapshot can list visually hidden elements | snapshot marks/omits non-visible elements; abx refuses to click/type into an element that isn't visible or isn't the hit-test target at the click point (`elementFromPoint` in isolated world); never visit Disallow paths | honeypot link + field on probe page; abx must refuse | TODO |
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
| `beh.nav.honeypot` | D9 | **new, important** — abx must refuse hidden targets |
| `beh.input.none`, `beh.pointer.teleport`, `beh.pointer.linear` | C2, C9, C10 | **C9/C10 found in patchright source** |
| `beh.click.centred` | C3 | TODO |
| `beh.input.untrusted` | C1 | TESTED |
| `beh.key.uniform`, `beh.key.injected` | C5, C6 | C5 TESTED, C6 TODO (dwell too) |
| scroll `wheel_vs_programmatic_ratio` | C7, C11 | **C11 found in patchright source** |
| `beh.timing.fast/regular/periodic`, `pat.no_sleep` | D1, D2, D8 | pacing design |
| `vol.limit.*` (multi-window caps), 429 `Retry-After` | D1, D12 | pacing design |
| `pat.enumeration/coverage/repeat` | D10 | partly unavoidable for sweep tasks |
| `pat.errors` | D11 | SKILL rule |
| `pat.session_churn`, `pat.device_spread`, `pat.fleet` | D14 | intrinsic |
| `tok.binding.*`, `tok.shared` | — | intrinsic (same profile, IP, Chrome); a Chrome auto-update mid-token re-challenges, same as for a human |
| `chal.farmed`, `chal.loop` | D13, D7 | handoff design |

Not covered by that doc but in ours: B5/B6 (focus emulation, cross-tab focus), A2/A6 (infobars), C8 (CDP event properties).
