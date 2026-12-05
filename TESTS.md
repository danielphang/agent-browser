# Stealth test results — 2026-12-01

Machine: macOS, Google Chrome 158.0.8127.91 (stable), throwaway `--user-data-dir` profiles.
Harness: `stealth-check/` — local page (`www/index.html`) served by `server.py` on 127.0.0.1:8765;
the page POSTs its own probe results every second, so reading results never requires a driver to attach.

## Probes (what the page checks)
- `navigator.webdriver` and whether its getter is native
- **CDP probe (current, 2026)** — copied from openfingerprint `sdk/src/automation.ts:184-197` (commit 2026-11-28):
  set `Error.prepareStackTrace` in a fresh iframe, `console.debug(err)`; V8 only formats it while a CDP client has `Runtime.enable` on
- legacy `error.stack` getter probe (control; expected dead since Chrome 137)
- automation globals (`cdc_`, `__pw*`, `__playwright*`, `__puppeteer*`, …), headless UA, UA-CH brands, plugin count
- `isTrusted` on mouse/keyboard events

## Validation of the harness
| Case | Result |
|---|---|
| Tab opened via `PUT /json/new` (port open, no session attached) | webdriver=false, CDP=false, brands=`Chromium|Not.A/Brand|Google Chrome`, plugins=5 |
| Raw websocket sends `Runtime.enable` for 4 s (positive control, `stealth-check/rt_enable.py` against a `tag=baseline` tab on port 9333) | CDP=**true** exactly during t≈6–8 s, false after disconnect ✅ probe works |
| Legacy stack-getter probe | always false on Chrome 158 (confirms it's dead) |

## Drivers attached to the same headful real Chrome (isolated runs, other test tabs closed)
| Driver | webdriver | CDP probe hits | untrusted input |
|---|---|---|---|
| zendriver 0.18.0 — `mouse_click`, `send_keys` | false | 0/11 | no |
| zendriver — `element.click()` (JS click) | false | 0/8 | **yes** ❌ never use |
| agent-browser 0.45.0 — connect, click, fill | false | **6/9** ❌ | no |
| patchright 1.64.4 — `connect_over_cdp`, goto, click, fill | false | 0/7 | no |
| patchright — aria_snapshot, evaluate, screenshot, role click, `keyboard.type(delay=120)` | false | 0/7 | no (5 trusted keydowns) |

patchright `connect_over_cdp` took 0.03 s → per-command reconnect is fine, no daemon needed.

## Launch flags
| Flags | webdriver |
|---|---|
| `--user-data-dir --remote-debugging-port` only | false |
| + `--disable-blink-features=AutomationControlled` | false (no change) |
| + `--enable-automation` (positive control) | **true** |

## Not yet tested (open)
- Real protected sites (Cloudflare Turnstile, Akamai, PerimeterX, DataDome), CreepJS, browserscan.
- Whether `--disable-blink-features=AutomationControlled` shows Chrome's "unsupported command-line flag" infobar (couldn't screen-capture).
- Chrome 136+ ignoring `--remote-debugging-port` on the *default* profile dir — from [Chrome's announcement](https://developer.chrome.com/blog/remote-debugging-port), not tested here (by design: never run against the real profile).
- browser-harness empirically (source shows `Runtime.enable` in `daemon.py`; not run).

## Focus stealing (2026-12-02) — `stealth-check/t_focus2.py`, `t_launch.py`
Method: before each step activate the terminal; poll `lsappinfo front` every 100 ms; "stole" = the test Chrome's main PID
became frontmost. Detector validated by two positive controls. (First run discarded: PID parse bug made it blind.)
| Step (Chrome already running unless noted) | Steals focus |
|---|---|
| `Target.createTarget {newWindow:true, focus:false}` | no |
| goto / click / type / aria snapshot / screenshot via CDP | no |
| `Target.createTarget {background:true}` (tab) | no |
| patchright `ctx.new_page()` | **yes** |
| `Target.createTarget {newWindow:true}` (default focus) — control | yes |
| `page.bring_to_front()` — control | yes |
| Launch: `open -gna`, `open -gjna`, direct exec detached | **yes, all three** |
Pages stayed `visible` with Chrome in the background; `hasFocus()` goes false once Chrome is inactive (natural),
patchright focus emulation covers input-time focus (B5). Full occlusion (window completely covered) not tested.
