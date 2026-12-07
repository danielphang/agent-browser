# #176 intent (coder r1, burn-down loop 4)

**Goal.** `abx open <url>` refuses a URL it cannot pace on the URL's own site: one with no scheme or no host
(`example.com`, `www.example.com`, `localhost:8000`, `127.0.0.1:8000/x`). That is a usage error: argparse prints
a message naming `https://` on stderr and exits 2 before Chrome is touched. Today such a URL has domain `''`, so
`act` paces, records and caps the open on the site the tab is already on (waiting out that site's 429 hold or cap),
then Chrome answers `CDPError: Page.navigate: Cannot navigate to invalid URL`, exit 1, plus an error screenshot.

**Out of scope.** URLs that have a scheme and a host but that Chrome still refuses (a space in the host, a scheme
Chrome cannot load); pacing of acts other than `open`; `pace_skipped` (an empty domain keeps being paced as today
for every other act); real websites; port 9222, `~/.agent-chrome` and the everyday Chrome. No CDP method changes.

**Done when / proof.**
- Unit, new `abx/tests/test_open_url.py`, red at the tests commit, green on the fix: `cli.main(["open", u])` for
  each schemeless/hostless `u` exits 2, stderr names `https://`, stdout is empty and `chrome.ensure` is never
  called. Full URLs the suite and t_abx.py use (`https://b.test/`, `http://127.0.0.1:8771/...`,
  `http://[::1]:8771/cap1`, upper-case scheme) still parse unchanged.
- Unit, with the test_site_notes.py-style fake and pacing on: `open https://b.test/` with the tab on a.test, which
  is held for 30 min, does not wait and records the slot on b.test only (guard: green before and after).
- Real CLI: `abx open example.com` prints `abx open: error: argument url: ... https://...` on stderr, exit 2, in a
  scratch ABX_HOME with no Chrome on its port (none is launched).
- Reproduction through `Run.cmd_open` with a fake Chrome (repro_open.py): main paces `example.com` on the held site
  and sleeps its hold before the CDPError; the branch exits 2 at parse time with no sleep.
- Full unit suite green; one integration run (lane A) since `open` is a browser command.

**Tier.** small: one argparse type in one module, easy to revert. No CDP method, no real site, no acceptance run.

## Design
- Data shape: `url` stays a `str`; the `open` argument gets `type=url_arg`, which returns it unchanged when
  `urlsplit(s).scheme` and `pace.domain_of(s)` are both non-empty, else raises `argparse.ArgumentTypeError`.
- One owner for "what open paces on": `pace.domain_of`. The parser accepts exactly the URLs whose domain `cmd_open`
  will pace, so `open` can never hand `act` an empty domain and the current-page fallback in `act` stays for the
  acts that navigate nowhere.
- The issue's second change (`domain if domain is not None` in `act`) is not made: with the parser guarantee it has
  no caller that passes `''`. Recorded in DECISIONS.md.
- Hostless schemes (`about:blank`, `file:///…`, `data:`) are refused too: none is documented for `open`, and on main
  they were paced on the current site, the same bug. Recorded in DECISIONS.md with how to undo.
- rf1, after the r1 verifier's V1: `about:`, `data:` and `file:` URLs are accepted again and paced on the empty
  domain, and `act` takes the issue's `domain if domain is not None`. See DECISIONS.md #176.
