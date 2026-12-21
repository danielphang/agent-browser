# abx unit-test contract (test-writer, 2026-12-03, DESIGN-abx.md v2.1)

The unit tests import exactly these names. Implement them with these signatures and return shapes; everything else in
the package is free. `rng` is always a `random.Random` instance (tests pass seeded ones); pure functions do no I/O.
Coordinates are CSS pixels, times in **milliseconds** in `human.py` and **seconds** in `pace.py`.

## abx/human.py (pure)
| name | signature | returns |
|---|---|---|
| `initial_pointer` | `(viewport_w: float, viewport_h: float, rng) -> tuple[float, float]` | pointer origin when none is saved: random, inside the central half of the viewport (`|x-w/2| <= w/4`, `|y-h/2| <= h/4`), never `(0,0)` |
| `click_point` | `(box: tuple[float,float,float,float], rng) -> tuple[float, float]` | `box=(x, y, w, h)`; random point inside the inner 60 % (`x+0.2w..x+0.8w`, same for y) |
| `mouse_path` | `(start: tuple[float,float], end: tuple[float,float], target_width: float, rng) -> list[tuple[float,float,float]]` | `[(x, y, t_ms), ...]`; `[0] == (*start, 0.0)`; last point == `end`; t strictly increasing, every step 8–16 ms; total duration within ±25 % of `250 + 120*log2(1 + dist/target_width)` (one-interval slack); cubic Bezier with jittered control points, ease-in-out. The dispatcher sends `mouseMoved` for points `[1:]` at their t offsets |
| `hold_ms` | `(rng) -> float` | mousedown→mouseup hold, 40–140 |
| `key_for_char` | `(ch: str) -> dict` | `{"key", "code", "windowsVirtualKeyCode", "text", "shift"}`, `key == text == ch`, `shift` bool. Printable ASCII (0x20–0x7E): the US-layout key. Other printable char (issue #10): an accented Latin letter whose NFD starts with an ASCII letter → that letter's key (`é` → `KeyE`/69; capitals `shift: True`); anything else (東, 😀, €, ß) → `code ""`, keyCode 0, `shift: False`. Not one printable code point (tab, newline, control, ZWJ, `""`, `"ab"`) → `ValueError` |
| `char_key_events` | `(ch: str) -> list[dict]` | `Input.dispatchKeyEvent` params, in order, no timing. Unshifted: `[keyDown(text), keyUp]`. Shifted: `[ShiftLeft down (modifiers 8), keyDown(text, modifiers 8), keyUp(modifiers 8), ShiftLeft up]`. Every event carries `key`, `code`, `windowsVirtualKeyCode`; only the char keyDown carries `text` |
| `press_key_events` | `(spec: str) -> list[dict]` | for `abx press`: names `Enter Tab Escape Backspace ArrowUp ArrowDown ArrowLeft ArrowRight PageUp PageDown Home End Space`, optional `Shift+ Meta+ Alt+ Control+` prefixes (modifier bits Alt 1, Control 2, Meta 4, Shift 8; modifier keys pressed first, released last). Unknown → `ValueError` |
| `clear_key_events` | `() -> list[dict]` | select-all + delete exactly as DESIGN `type --clear`: MetaLeft down; `a` keyDown with `modifiers:4, commands:["selectAll"]` and **no `text`**; `a` keyUp; MetaLeft up; Backspace down/up |
| `key_timings` | `(n: int, rng) -> list[tuple[float, float]]` | n × `(dwell_ms, flight_ms)`: dwell 50–120; flight log-normal median 140, σ 0.45, with occasional 300–900 pauses; flight = pause after this key's keyUp |
| `scroll_steps` | `(total_px: float, rng) -> list[tuple[float, float]]` | wheel steps `(delta_px, delay_ms)`: sign of `total_px` (positive = down), magnitude 80–120 except the last (may be smaller), sum == `total_px`, delay 30–90 |
| `dialog_ms` | `(chars: int, rng) -> float` | issue #11: pause before abx answers a JS dialog of `chars` characters: jittered reaction time plus reading time that grows with the text (capped), always 500–5000 |

Event `type` for a key with text is `"keyDown"`; for keys without text `"keyDown"` or `"rawKeyDown"` are both accepted.
`press_key_events` on a Mac (#169): the main key's down carries `commands`, the editing commands macOS binds to the
chord (the rows of Playwright's `macEditingCommands` for the keys `press` accepts, `insert*` commands dropped;
modifiers in any order), and no other event carries any; a key with text sends it only when no modifier but Shift
is held, otherwise its down is `"rawKeyDown"` with no `text`.
`mouse_path` (#183) also takes `viewport=(w, h)` (CSS px; default `None`, unbounded): every point of a path between
two points inside it stays inside it (`0 <= x < w`, `0 <= y < h`), and a long move along an edge still curves. When
`start == end` it returns that one point, `[(*end, 0.0)]`, so the dispatcher sends no `mouseMoved`.

## abx/pace.py
| name | signature | returns |
|---|---|---|
| `domain_of` | `(url: str) -> str` | lower-cased host without port, leading `www.` removed |
| `pace_skipped` | `(domain: str, env: Mapping[str,str] \| None = None) -> bool` | True for `localhost`/`127.0.0.1` or when `env["ABX_PACE"] == "0"` (`env` defaults to `os.environ`) |
| `sample_gap` | `(kind: str, multiplier: float, rng) -> float` | seconds; `kind` `"open"` (median 5) or `"act"` (median 2.5), log-normal σ 0.4, at least `FLOOR_S` (1.0), × multiplier |
| `Pacer` | `(state_path, *, clock=time.time, sleep=time.sleep, rng=None, env=None, max_wait=math.inf)` | state persisted in `state_path` (JSON, `fcntl` lock); every instance on the same path sees the same state; `max_wait`: longest wait `before` sleeps (issue #189; the CLI passes `ABX_MAX_WAIT`, default `MAX_WAIT_S` = 540) |
| `Pacer.before` | `(domain: str) -> float` | sleeps (via `sleep`) until `next_allowed(domain)` and until every window in `caps(domain)` holds fewer than its cap of recorded slots newer than `slot − window`; records the slot; prints `paced: waiting {s:.1f}s` to stderr first (plus ` (cap {n} per {w} on {domain})` when a cap set it, else ` (backoff after HTTP 429/503 on {domain})` during a 429/503 streak; `Pacer.cap` = `"{n}/{w}"`, else None); returns seconds waited; 0 and no sleep call when `pace_skipped`. A wait over `max_wait` → `TooLong` `paced: next act on {domain} allowed in {s:.0f}s ({reason}); not waiting` (reason as above without ` on {domain}`, the parentheses dropped when there is none), with no sleep and `pacing.json` unchanged (issue #189) |
| `Pacer.after` | `(kind: str, domain: str, landed_domain: str \| None = None) -> float` | samples gap × `multiplier()`, sets `next_allowed = clock() + gap` for `domain` and, if different, `landed_domain` (also recorded as a slot there) without shortening a later slot already there, e.g. a 429/503 hold or another agent's turn; the one value it may shorten is the `next_allowed` this Pacer's last `before(domain)` left (issue #114); returns gap |
| `Pacer.caps` | `(domain: str) -> dict[str, int]` | issue #12: `DEFAULT_CAPS` ← `pacing.json` `caps["*"]` ← `caps[domain]`, `null` entries dropped; a value that is not a positive int → `ValueError` mentioning `pacing.json caps` |
| `window_s` | `(key: str) -> int` | `"10s"`/`"1m"`/`"24h"` → seconds (units s, m, h; positive integer); else `ValueError` mentioning `pacing.json caps` |
| `Pacer.next_allowed` | `(domain: str) -> float` | epoch seconds, 0.0 if never set |
| `Pacer.challenge` | `() -> float` | multiplier ×2 (cap 4), records the time; returns new multiplier |
| `Pacer.response` | `(domain: str, status: int, landed_domain: str \| None = None, kind: str = "act", start_status: int = 0) -> float` | issue #13: HTTP status of a new document after an act of `kind` (`"open"` or `"act"`, as in `after`) paced on `domain` that started on a page with HTTP status `start_status` (0: none) and landed on `landed_domain` (they differ after a redirect, a cross-site click or `back`). 429/503: for each of the two, n = consecutive count for that domain (persisted), wait = `min(120·2^(n−1), 1800) × U(1.0, 1.2)`, `next_allowed = max(next_allowed, clock() + wait)`; returns the longest wait. Other status: resets n for `landed_domain or domain`, and for `domain` too when `kind == "open"` or `start_status` is not 0, 429 or 503, so only a `back` or click from `domain`'s own error page keeps its n (issue #175), returns 0. A `pace_skipped` domain gets nothing recorded; 0 when both are |
| `Pacer.multiplier` | `() -> float` | current multiplier; 1.0 once 24 h have passed since the last challenge |

## abx/page.py
| name | signature | returns |
|---|---|---|
| `format_snapshot` | `(nodes: list[dict], url: str, title: str, *, all_nodes: bool = False, max_chars: int = 12000, find: str \| None = None, on_screen: set[int] \| None = None, frames: dict \| None = None, names: dict \| None = None) -> str` | `nodes` = raw `Accessibility.getFullAXTree` `nodes`. Line 1 `"{url} · {title}"`; then one line per kept node `"{indent}- {role} \"{name}\" [e{backendDOMNodeId}]"`, links + `" -> {url}"` from the AX `url` property; between name and ref, ` = "{value}"` when the AX `value` is non-empty (whitespace collapsed, > 100 chars cut to 100 + `…`) and ` ({states})` listing, in the order checked, selected, pressed, expanded, disabled, readonly, required, invalid, focused, the AX properties that are true (`checked`/`pressed` `"mixed"` prints as `mixed`; false states print nothing) (#105); indent = 2 spaces per kept ancestor. Kept: interactive roles (DESIGN list), headings, named static text (except static text inside a kept interactive/heading node when the nearest such node has a non-empty AX value (the text draws that value, such as a date part's `01` or an empty one's `mm`) or a name that already contains the text, or when the text has no letter or digit, such as the `×` of a button labelled "Close"; other text inside, such as an aria-labelled link's visible text, is listed under it, #178). Ignored nodes are not printed but their children are walked; generic/none and other non-kept wrappers add no line and no indent. Names: whitespace runs collapsed to one space, stripped. `all_nodes=True` keeps every non-ignored node with a non-empty name. Output > `max_chars`: cut at a line boundary so the kept lines total ≤ `max_chars`, then one final line containing `truncated`. `find`: only lines whose role or name contains it (case-insensitive), plus their ancestors. Modal dialogs (AX `modal`) whose backend id is in `on_screen` (`None`: every one) are listed first, then a `--- (dialog open: …) ---` line, then the page (#3). `frames` = `{(parent frame key, <iframe> backend id): (frame key, that frame's AX nodes)}`, the page being key 0: each frame's content is listed under its `iframe` line with refs `f<key>e<id>` (#9). `names`, when given, gets `{ref: name}` for each kept line with a non-empty name, those `find` and `max_chars` leave out included (#355) |
| `detect_challenge` | `(title: str, frames: list[dict]) -> str \| None` | `frames` = `[{"src", "width", "height"}]` from the isolated world. Non-empty kind string if the whole title, in any letter case, is a block page's (`Just a moment...`, `Attention Required! \| Cloudflare`, `Access denied` alone or as `Access denied \| <site> used Cloudflare to restrict access`, `Access to this page has been denied` with or without its final `.`, `Pardon Our Interruption`; a title that only contains one of them is not, #280) or a frame src matches a challenge vendor (DESIGN list) **and** the frame is ≥ 30×30; else `None` |

## abx/cdp.py
| name | signature | behaviour |
|---|---|---|
| `CDPError` | `Exception` subclass | raised for an `error` response; `str(e)` contains Chrome's message |
| `CDP.connect` | `async classmethod (ws_url: str, *, timeout: float = 15.0) -> CDP` | websocket with `max_size=None` (messages > 1 MiB) |
| `CDP.send` | `async (method: str, params: dict \| None = None, *, session_id: str \| None = None, timeout: float \| None = None) -> dict` | unique increasing `id`; adds `sessionId` when given; returns `result` of the matching response, skipping events and other ids; raises `TimeoutError` after `timeout` (default the connect timeout) |
| `CDP.event` | `async (method: str, *, session_id: str \| None = None, timeout: float \| None = None) -> dict \| None` | issue #8: `params` of the first `method` event for that session — one `send` already read past (events are kept), or the next to arrive; `None` after `timeout` |
| `CDP.attach` | `async (target_id: str) -> str` | `Target.attachToTarget {targetId, flatten: true}` → `sessionId` |
| `CDP.close` | `async () -> None` | closes the socket |

## abx/chrome.py
| name | signature | behaviour |
|---|---|---|
| `create_agent_target` | `async (send) -> str` | `send` is `async (method, params) -> result` (e.g. `cdp.send`). Exactly one call: `Target.createTarget {url:"about:blank", newWindow:true, focus:false}`; returns `targetId`. The only place in `abx/` that names `Target.createTarget` |
| `pick_new_tab` | `(before: list[dict], after: list[dict], current_target_id: str) -> str \| None` | lists are `Target.getTargets` `targetInfos`. Among `type=="page"` targets in `after` whose `targetId` is not in `before`: the one whose `openerId == current_target_id`; else `None` (never an orphan page with no `openerId`, which may be the user's tab, nor a page opened by another target) |

## Package-wide (static test)
Every string matching `<CDP Domain>.<method>` anywhere in `abx/abx/*.py` must be in the DESIGN allowlist. Don't name
Python classes/modules after CDP domains (`Page`, `Target`, `DOM`, …) — the scan would flag `Page.foo`.
