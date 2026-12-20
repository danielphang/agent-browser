# #359 Shop journey: find one product through search, facets, price, sort and page 2, and never add to cart

The round 1 coder wrote this report at `21a6c303` (tests commit `cab03eb7`, base `72bf2f98`, which is `origin/main`).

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
- `DECISIONS.md` records why `check_shop` clicks Add to cart once, after its no-request check.
- No file under `abx/` changes (`r1-coder/abx-vs-main.txt`), and `stealth-check/server.py` is unchanged.

## Proof

- **Red.** The tests commit (`cab03eb7`) adds 91 lines to `t_abx.py` and removes none. Run alone at that commit with
  no shop fixture in the tree, all four checks fail (`r1-coder/red.txt`).
- **The journey.** In 2 of 2 fresh loads, `type` hiking boots into Search, `press Enter`, `click` Waterproof, Show
  more and 10 in the facet pane, `type` 150 into Maximum price, `click` Go, `select` Sort by Price: low to high,
  `click` Page 2, then `click` Esker Ridgeline Mid WP. All 19 commands exit 0, the snapshots between them read 60,
  30, 20, 20, 16, 12, 12 and 12 results, and the last click prints
  `url=http://127.0.0.1:8871/shop/product.html?id=37` (`r1-coder/integration.txt` line 200).
- **No add to cart.** After both runs the server's request log holds no request for `shop/cart.html`. One click on
  Add to cart afterwards logs `/shop/cart.html?product=37&size=10`, so the log records an add (line 201).
- **One open.** In each run `actions.jsonl` holds 19 rows, and the first is the one `open`, of the start URL. Each
  of the 7 url changes comes from a press (Enter), a select (Sort by) or a click (Waterproof, 10, Go, Page 2, the
  product) (line 202).
- **Probe-wide gates on every shop page.** The shop's 5 page loads post probe rows (line 203). A1, B1, C1, B2, B5,
  C7/C11, C2, C10, A4, A11 and B3 pass, and B5, A11 and B3 list all 5 shop loads (lines 231 to 242).
- **The data.** Filters written in Python, apart from the page's script, give 60, 30, 20, 16 and 12 results, page 2
  sorted by price holds products 18, 37, 25 and 43, and product 37 alone answers the task; the next 4-star boot is
  product 25 at $129 (`r1-coder/answer.txt`).
- **Each check fails when its behaviour breaks.** At `21a6c303`, a page that ignores Maximum price fails only 258.
  A page that ignores Sort by fails 258, 259 and 261, since page 2 then lacks product 37. A product page that sends a
  GET for `cart.html` on load fails only 259. A search box that writes the URL on each key fails only 260. A
  product page without the probe fails only 261 (`r1-coder/mutation.txt`).
- **Full integration run** at `21a6c303`, lane A2, screen locked: 259 PASS, 0 FAIL, 11 not exercised, exit 0
  (`r1-coder/integration.txt`, raw output in `r1-coder/it/`).
- **Unit suite** at `21a6c303`: 1011 passed (`r1-coder/unit.txt`).
- **Tests untouched.** `git diff cab03eb7 -- abx/tests stealth-check/t_abx.py` is empty
  (`r1-coder/tests-untouched.txt`).

## abx errors met on the way

None. Every command of the journey exited 0 in the integration run (check 258 lists `errors: []` for both runs) and
in the trial before the tests commit (41 commands, `r1-coder/trial.txt`). The trial's transcript has no stderr line
and no `settle:` line. No defect issue is filed.

## Unproven or not exercised

- The 11 focus and frontmost checks of the integration run: the screen was locked (`r1-coder/screen-state.txt`).
- A page-level wheel on the shop page. The test Chrome's viewport is 1200 x 1459 CSS px and the shop page fits in it:
  `scrollY` stays 0, and only the facet pane gets wheels (`r1-coder/shrink.txt`). A draft of `index.html` kept the
  result list at the height of a full page, so that page 2's four cards could not shrink a scrolled page.
  `shrink.txt` shows no scroll without a wheel with that height or without it, so the committed page drops it.
  `shrink.py` and `trial.txt` ran against that draft.
- A click on a ref from before a redraw. The journey takes a new snapshot after each change. Open issue #355 covers
  the old-ref case.

## Decisions made without you

- `check_shop` clicks Add to cart once after its no-request check, which shows that the request log records an add
  (`DECISIONS.md`).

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
