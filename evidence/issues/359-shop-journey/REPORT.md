# #359 Shop journey: find one product through search, facets, price, sort and page 2, and never add to cart

The round 1 coder wrote this report at `21a6c303` (tests commit `cab03eb7`, base `72bf2f98`, which is `origin/main`).
The rf1 coder updated it after the r1 verifier found that abx's click on the price field can fail check 258
(finding V1). The fix is at `caf4b711`.

## What changed

The integration run now drives a local shop that chains search, facets, a price range, sorting and pages. It checks
that the journey ends on one product page and that nothing is added to the cart.

- `stealth-check/www/shop/index.html` has a search box, a facet sidebar in a 360 px scroll pane (Category, Brand,
  Price with Min, Max and Go, Features, and Size with 10 to 13 behind Show more), a Sort by dropdown, an `N results`
  line, 8 result cards per page and numbered page links. Each change writes the URL with `pushState`, shows
  `Loading results…`, fetches `products.json` and redraws the cards in place 300 ms later. Going back redraws from
  the URL.
- `stealth-check/www/shop/products.json` holds 60 products. Product 37, Esker Ridgeline Mid WP, is the only cheapest
  4-star waterproof hiking boot under $150 in size 10. `r1-coder/make_products.py` writes the file byte for byte
  (`r1-coder/answer.txt` compares the hashes).
- `stealth-check/www/shop/product.html?id=N` shows one product with a Size dropdown and an Add to cart button that
  sends a GET to `shop/cart.html`, a plain page. Every shop page loads `probe.js`.
- `stealth-check/t_abx.py` gets `check_shop` with four checks (258 to 261). It runs after the wizard checks and
  before the probe-wide checks, so those read the shop pages too.
- `check_shop` types the maximum price with `--clear` (rf1). Without it, the abx defect listed under "abx errors
  met on the way" can leave 1150 in the field and fail check 258.
- `DECISIONS.md` records why `check_shop` clicks Add to cart once, after its no-request check, and why it types the
  maximum price with `--clear`.
- No file under `abx/` changes (`r1-coder/abx-vs-main.txt`), and `stealth-check/server.py` is unchanged.

## Proof

- **Red.** The tests commit (`cab03eb7`) adds 91 lines to `t_abx.py` and removes none. Run alone at that commit with
  no shop fixture in the tree, all four checks fail (`r1-coder/red.txt`).
- **The journey.** In 2 of 2 fresh loads, `type` hiking boots into Search, `press Enter`, `click` Waterproof, Show
  more and 10 in the facet pane, `type` 150 with `--clear` into Maximum price, `click` Go, `select` Sort by Price:
  low to high, `click` Page 2, then `click` Esker Ridgeline Mid WP. All 19 commands exit 0, the snapshots between
  them read 60, 30, 20, 20, 16, 12, 12 and 12 results, and the last click prints
  `url=http://127.0.0.1:8871/shop/product.html?id=37` (`rf1-coder/integration.txt` line 202). In this run both
  price clicks landed left of the spin arrows (`rf1-coder/spinner-evidence.txt`); `rf1-coder/forced-shop.txt`
  covers a click on the arrow.
- **No add to cart.** After both runs the server's request log holds no request for `shop/cart.html`. One click on
  Add to cart afterwards logs `/shop/cart.html?product=37&size=10`, so the log records an add (line 203).
- **One open.** In each run `actions.jsonl` holds 19 rows, and the first is the one `open`, of the start URL. Each
  of the 7 url changes comes from a press (Enter), a select (Sort by) or a click (Waterproof, 10, Go, Page 2, the
  product) (line 204).
- **Probe-wide gates on every shop page.** The shop's 5 page loads post probe rows (line 205). A1, B1, C1, B2, B5,
  C7/C11, C2, C10, A4, A11 and B3 pass, and B5, A11 and B3 list all 5 shop loads (lines 233 to 244).
- **The data.** Filters written in Python, apart from the page's script, give 60, 30, 20, 16 and 12 results, page 2
  sorted by price holds products 18, 37, 25 and 43, and product 37 alone answers the task; the next 4-star boot is
  product 25 at $129 (`r1-coder/answer.txt`).
- **Each check fails when its behaviour breaks.** At `21a6c303`, a page that ignores Maximum price fails only 258.
  A page that ignores Sort by fails 258, 259 and 261, since page 2 then lacks product 37. A product page that sends a
  GET for `cart.html` on load fails only 259. A search box that writes the URL on each key fails only 260. A
  product page without the probe fails only 261 (`r1-coder/mutation.txt`).
- **Full integration run** at `caf4b711`, lane A2, screen locked: 259 PASS, 0 FAIL, 11 not exercised, exit 0
  (`rf1-coder/integration.txt`, raw output in `rf1-coder/it/`).
- **Unit suite** at `caf4b711`: 1011 passed (`rf1-coder/unit.txt`).
- **Test changes.** The tests commit adds lines only. Since then, `caf4b711` changes one line of `t_abx.py`, the
  `--clear` on the price `type`, and nothing under `abx/tests` changes (`rf1-coder/tests-changed.txt`). That line
  needs a verifier's ruling.

## abx errors met on the way

One defect, filed as #412: `type` into an empty number field can print `ok` and leave text it did not type. The
type's click can land on the field's spin-up arrow, which steps the field to 1 before any key. `type` then appends
150, and the field reads 1150.

- In the r1 verifier's integration run at `d65e959d`, the click landed on the arrow in both journey runs. The counts
  after Go read 16, the URL carried `max=1150`, and check 258 failed (`r1-verifier/integration.txt` lines 201 and 203,
  `r1-verifier/spinner-evidence.txt`). The r1 coder's two runs clicked left of the arrow and read 150.
- With the click forced onto the arrow, `type 150` leaves 1150 and exits 0 in 2 of 2 loads, and `type 150 --clear`
  leaves 150 in 2 of 2 (`rf1-coder/repro-spinner.txt`).
- `check_shop` now types the price with `--clear`. With the click forced onto the arrow in both journey runs, the r1
  head fails check 258 and the fix passes checks 258 to 261 (`rf1-coder/forced-shop.txt`).

No command of the journey printed an error. #412 tracks the abx fix; this issue changes no abx code.

## Unproven or not exercised

- The 11 focus and frontmost checks of the integration run: the screen was locked (`rf1-coder/screen-state.txt`).
- A page-level wheel on the shop page. The test Chrome's viewport is 1200 x 1459 CSS px and the shop page fits in it:
  `scrollY` stays 0, and only the facet pane gets wheels (`r1-coder/shrink.txt`). A draft of `index.html` kept the
  result list at the height of a full page, so that page 2's four cards could not shrink a scrolled page.
  `shrink.txt` shows no scroll without a wheel with that height or without it, so the committed page drops it.
  `shrink.py` and `trial.txt` ran against that draft.
- A click on a ref from before a redraw. The journey takes a new snapshot after each change. Open issue #355 covers
  the old-ref case.
- `type` without `--clear` into the shop's price field. The journey types the price with `--clear`, and #412 asks
  for its own t_abx.py check.

## Decisions made without you

- `check_shop` clicks Add to cart once after its no-request check, which shows that the request log records an add
  (`DECISIONS.md`).
- `check_shop` types the maximum price with `--clear`, so the #412 defect cannot fail check 258. The issue keeps abx
  code out of scope. The changed line needs a verifier's ruling (`DECISIONS.md`).

## Checks by round

### r1-coder — coder round 1

gate: `{"gate": "pass", "stage": "06-code", "round": 1, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (11 lines: 6, 220, 224, 275, 284-290)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 21a6c303: 1011 passed, exit 0; no file under abx/ differs from origin/main (abx-vs-main.txt) | pass | `r1-coder/unit.txt` |
| integration t_abx.py, lane A2 (CDP 9350, web 8871) at 21a6c303, screen locked: 259 PASS, 0 FAIL, 11 not exercised, exit 0 | pass | `r1-coder/integration.txt` |
| issue proof, journey (check 258, integration.txt line 200): in 2 of 2 fresh loads all 19 commands (search, Waterproof, Show more, size 10, Maximum price 150 and Go, sort by Price: low to high, Page 2, Esker Ridgeline Mid WP) exit 0, the snapshots read 60, 30, 20, 20, 16, 12, 12 and 12 results, and the last click prints url=http://127.0.0.1:8871/shop/product.html?id=37; errors=[] in both runs | pass | `r1-coder/integration.txt` |
| issue proof, no add to cart (check 259, line 201): after both runs the request log holds no request for shop/cart.html; then select Size 10 and one click on Add to cart log one GET, /shop/cart.html?product=37&size=10 | pass | `r1-coder/integration.txt` |
| issue proof, action log (check 260, line 202): each run has 19 rows, one open (the first row, of the start URL); the 7 url changes come from press (Enter), click (Waterproof, size 10, Go, Page 2, the product) and select (Sort by) | pass | `r1-coder/integration.txt` |
| issue proof, probe-wide gates on every shop page: check 261 (line 203) finds probe rows for shop/index.html (shop0, shop1), shop/product.html (2 loads) and shop/cart.html; A1, B1, C1, B2, B5, C7/C11, C2, C10, A4, A11 and B3 pass (lines 231-242), and B5, A11 and B3 list all five shop loads | pass | `r1-coder/integration.txt` |
| the data: product 37 alone is the cheapest 4-star waterproof hiking boot under $150 in size 10 (next is 25 at $129); filters written in Python give 60, 30, 20, 16, 12 results; page 2 by price is 18, 37, 25, 43; make_products.py rewrites products.json byte for byte | pass | `r1-coder/answer.txt` |
| red: at the tests commit cab03eb7 with stealth-check/www/shop absent, all four shop checks fail on the server's 404 page | pass | `r1-coder/red.txt` |
| each check fails when its behaviour breaks, at 21a6c303: Maximum price ignored fails only 258; Sort by ignored fails 258, 259 and 261 (page 2 lacks product 37); a product page that GETs cart.html on load fails only 259; a search box that writes the URL on each key fails only 260; a product page without the probe fails only 261; files restored after | pass | `r1-coder/mutation.txt` |
| tests-untouched: `git diff cab03eb7 -- abx/tests stealth-check/t_abx.py` is empty at 21a6c303; the tests commit adds 91 lines and removes none; no merge commits | pass | `r1-coder/tests-untouched.txt` |
| focus and frontmost checks of the integration run (11 lines: 6, 220, 224, 275, 284-290) | not-exercised | screen locked for every run: frontmost app com.apple.loginwindow (screen-state.txt, screen-state-start.txt) |

### r1-verifier — verifier round 1

gate: `{"gate": "fail", "stage": "06-verify", "round": 1, "role": "verifier", "failed_checks": ["integration t_abx.py at d65e959d, lane A2 (CDP 9350, web 8871), screen locked: 258 PASS, 1 FAIL, 11 not exercised, exit 1. The FAIL is the shop journey check (line 201): in both runs the counts after Go read 16, not 12, because `type` 150 into Maximum price left 1150 (finding V1)", "issue proof, 'the evidence lists every abx error met on the way; each defect gets its own issue': REPORT.md says none was met, but the branch integration run met one (V1: `type` printed ok and left 1150) and REPORT.md does not cite its issue (#412, filed by this verifier)"], "not_exercised": ["focus and frontmost checks of both integration runs (11 lines each)"], "blocking": 1, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at d65e959d: 1011 passed, exit 0 | pass | `r1-verifier/unit.txt` |
| integration t_abx.py at d65e959d, lane A2 (CDP 9350, web 8871), screen locked: 258 PASS, 1 FAIL, 11 not exercised, exit 1. The FAIL is the shop journey check (line 201): in both runs the counts after Go read 16, not 12, because `type` 150 into Maximum price left 1150 (finding V1) | fail | `r1-verifier/integration.txt` |
| main-vs-branch regression: the same t_abx.py command on origin/main 72bf2f98 (git archive export, same lane) gives 255 PASS, 0 FAIL, 11 not exercised, exit 0; every check name main has reads the same on the branch; the 4 names that differ are the branch's new shop checks (3 PASS, 1 FAIL) | pass | `r1-verifier/main-vs-branch.txt` |
| tests-untouched: the tests commit cab03eb7 adds 91 lines to t_abx.py and removes none; `git log -p --first-parent --no-merges cab03eb7..HEAD -- abx/tests stealth-check/t_abx.py` is empty; no merge commits; no file under abx/ differs from origin/main; server.py and test_allowlist.py unchanged | pass | `r1-verifier/tests-untouched.txt` |
| issue proof, verifier's own drive (proof.py, ports 9352/8873): in 2 of 2 fresh loads (run B submits the search with the Search button) the snapshots read 30, 20, 20, 16, 12, 12, 12 results, page 2 by price lists Dunlin Saddle Mid WP, Esker Ridgeline Mid WP, Alder Summit Pro WP, Gorse Corrie Trek WP, and the last click prints url=.../shop/product.html?id=37; the request log holds no shop/cart.html; each run's actions.jsonl starts with the one open, of the start URL, and every url change comes from a press or click or select; the probe's clicks land in the intended controls' containers in order (search, facets, more, more-sizes, facets, go, sort, pages, results) and every change event is trusted; the facet pane took 5 and 6 wheels with scrollNoWheel 0 | pass | `r1-verifier/proof.txt` |
| issue proof, the data: from products.json alone, product 37 (Esker Ridgeline Mid WP, $118, 4.3) is the only cheapest Hiking boots item with rating >= 4, Waterproof, size 10 and price < 150; the journey's counts are 60, 30, 20, 16, 12; no price ties, no duplicate names | pass | `r1-verifier/data_check.txt` |
| issue proof, probe-wide gates on every shop page: in the branch integration run, B5, A11 and B3 (lines 236, 242, 243) each list all 5 shop loads and pass; the probe-rows check (line 204) passes | pass | `r1-verifier/integration.txt` |
| issue proof, 'the evidence lists every abx error met on the way; each defect gets its own issue': REPORT.md says none was met, but the branch integration run met one (V1: `type` printed ok and left 1150) and REPORT.md does not cite its issue (#412, filed by this verifier) | fail | `r1-verifier/spinner-evidence.txt` |
| focus and frontmost checks of both integration runs (11 lines each) | not-exercised | screen locked for every run: frontmost app com.apple.loginwindow (screen-state.txt, screen-state-main.txt) |

Findings:
- **V1** (blocking) The shop journey check fails at this head: in both runs of the branch integration run, `abx type <Maximum price> 150` printed ok, exit 0, and left 1150 in the field, so the counts after Go read 16 and the URL carries max=1150. The type's click landed on the number field's spin-up arrow (dx 0.263 and 0.222, dy -0.145), which stepped the empty field to 1 before any key; abx then pressed Meta+ArrowRight and typed 150 after it. This is an abx defect of severity class (b) that main has too (abx/ is identical), but this PR's own check trips on it, main's same t_abx.py command exits 0 where the branch exits 1, and the Done-when bullet 'the evidence lists every abx error met on the way; each defect gets its own issue' is unmet because REPORT.md says no error was met. The FAIL is explained by the diff's new check plus that raw trace, so it is not a flake and was not repeated as one. Inferred rate: click_point draws x uniformly over 20-80% of the box; hits on the spinner were seen at dx 0.222, 0.236 and 0.263 and misses at dx 0.18 and 0.208, so about 1 type in 14 lands on the up arrow and about 1 integration run in 7 fails check 258 (guess from 3 spinner hits in about 34 typed values across the coder's and verifier's runs). — integration.txt line 201 (counts [16] after Go, both runs) and line 202 (moves with max=1150); spinner-evidence.txt (click, input with no inputType and change to 1 at the click's timestamp, then Meta+ArrowRight 1 5 0, change 1150; the coder's runs at dx -0.264 and 0.18 show none); repro-number.txt (12 fresh loads: one click at dx 0.236 stepped the field to 0 before the keys); main-vs-branch.txt

### rf1-coder — coder round 2

gate: `{"gate": "pass", "stage": "06-code", "round": 2, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks of the integration run (11 lines)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at caf4b711: 1011 passed, exit 0 | pass | `rf1-coder/unit.txt` |
| integration t_abx.py at caf4b711, lane A2 (CDP 9350, web 8871), screen locked: 259 PASS, 0 FAIL, 11 not exercised, exit 0. Shop lines 202-205 pass: the journey reads 60, 30, 20, 20, 16, 12, 12, 12 and ends on shop/product.html?id=37 in both runs with errors []; both price clicks landed at dx -0.084 with no spin-button step (spinner-evidence.txt); B5, A11 and B3 (lines 237, 243, 244) list all 5 shop loads | pass | `rf1-coder/integration.txt` |
| issue proof, journey with the spin-button step forced (forced_shop.py runs check_shop with the Maximum price type's click on the field's spin-up arrow, dx 0.388, dy -0.238, in both runs; the page records a change to 1 at the click): the r1 head 3a214612 (git archive export) fails check 258 with change 1150, and the fix passes checks 258, 259, 260 and 261 with change 150 | pass | `rf1-coder/forced-shop.txt` |
| issue proof, 'the evidence lists every abx error met on the way; each defect gets its own issue': REPORT.md section 'abx errors met on the way' lists the number-field defect, cites #412 and its raw files | pass | `rf1-coder/../REPORT.md` |
| tests-changed: since tests commit cab03eb7 the branch's own commits change one line of stealth-check/t_abx.py (check_shop's Maximum price type gains --clear, commit caf4b711) and nothing under abx/tests; no merge commits; no file under abx/ and not server.py differs from origin/main 72bf2f98. The changed line needs this round's verifier's ruling in DECISIONS.md | pass | `rf1-coder/tests-changed.txt` |
| focus and frontmost checks of the integration run (11 lines) | not-exercised | screen locked for every run: frontmost app com.apple.loginwindow (screen-state.txt, screen-state-repro.txt, screen-state-forced.txt) |
