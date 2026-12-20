# #359 Shop journey: find one product through search, facets, price, sort and page 2, and never add to cart

The round 1 coder wrote this report at `21a6c303` (tests commit `cab03eb7`, branched from main at `72bf2f98`).
The rf1 coder updated it after the r1 verifier found that abx's click on the price field can fail the journey check
(finding V1). The fix is at `caf4b711`. The rvf1 coder merged `origin/main` at `2f200b32` into the branch (merge
commit `ea00e946`) and updated the report for the r1 review's findings RV1 and RV2. The gatekeeper (r1-gatekeeper)
rewrote the stale lines the r2 review named (finding RV2-1) and added the tables of the last verifier and reviewer
rounds. `origin/main` has not moved past `2f200b32` since the merge (`r1-gatekeeper/rebased-tests.txt`).

The merge moved the four shop checks from 258 to 261 to 261 to 264, after the three checks main added at 258 to 260.
Files from the rounds before rvf1, and the sentences below that cite them, use the old numbers.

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
- `stealth-check/t_abx.py` gets `check_shop` with four checks (261 to 264). It runs after the wizard checks and
  before the probe-wide checks, so those read the shop pages too.
- `check_shop` types the maximum price with `--clear` (rf1). Without it, the abx defect listed under "abx errors
  met on the way" can leave 1150 in the field and fail the journey check.
- `DECISIONS.md` records why `check_shop` clicks Add to cart once, after its no-request check, why it types the
  maximum price with `--clear`, and how the merge of main moved the shop checks to 261 to 264.
- No file under `abx/` changes against main at `2f200b32`, and `stealth-check/server.py` is unchanged
  (`rvf1-coder/tests-changed.txt`).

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
- **Latest full integration run**, by the rvf1 verifier at `cebdee91` (after the merge of main), lane A2, screen
  locked: 262 PASS, 0 FAIL, 12 not exercised, exit 0 (`rvf1-verifier/integration.txt`). The four shop checks pass
  (lines 199 to 202), and B5, A11 and B3 pass (lines 236, 242 and 243). Each label from 258 to 264 gets one result
  line, under its own check's tag (`rvf1-verifier/labels.txt`). The code at `cebdee91` matches the merge head: later
  commits change only `DECISIONS.md` and `evidence/` (`r1-gatekeeper/spot-check.txt`).
- **The coder's run after the merge**, at `ea00e946`: 261 PASS, 1 FAIL, 12 not exercised, exit 1
  (`rvf1-coder/integration.txt`). The shop checks pass. The one FAIL is the wait-tab check (#34): the server logged
  no request for `/waitpopup.html?popup=1`. Run 3 more times in the same lane, the wait-tab check passes 3 of 3, so
  that FAIL is a flake by the workflow's rule (`rvf1-coder/flake34-repeats.txt`).
- **Earlier full runs.** The r2 verifier ran the integration 4 times at `183fcb43`, and the shop checks passed in all
  4. The wait-tab check (#34) failed in 2 of the 4, and main fails it at the same rate in the same lane
  (`r2-verifier/fail-tally.txt`, open issue #149).
- **Unit suite** after the gatekeeper's `git merge origin/main` (already up to date at `2f200b32`): 1027 passed,
  exit 0 (`r1-gatekeeper/rebased-tests.txt`). The rvf1 coder, the rvf1 verifier and the r2 reviewer each got 1027 passed
  (`rvf1-coder/rebased-tests.txt`, `rvf1-verifier/unit-tests.txt`, `r2-review/unit.txt`).
- **Test changes.** The tests commit adds lines only. The rf1 fix changes one line of `t_abx.py`, the `--clear` on
  the price `type` (`caf4b711`), and the r2 verifier ruled it accepted in `DECISIONS.md`. The merge of main changes
  four more lines, the indices in the shop checks' `check` calls (`ea00e946`), and the rvf1 verifier ruled them
  accepted in `DECISIONS.md`. Nothing under `abx/tests` changes, and against main the branch adds 91 lines to
  `t_abx.py` and removes none. The gatekeeper found no other changed test line (`r1-gatekeeper/tests-changed.txt`).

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

- The 12 not-exercised checks of the integration run (focus, frontmost and prerender): the screen was locked for
  every run (`rvf1-verifier/screen-state.txt`). The diff touches no abx launch or focus code.
- A main-vs-branch regression run at the final head. The rvf1 verifier did not run one: against `origin/main` the
  branch changes no file under `abx/` and not `server.py`, and only adds lines to `t_abx.py`. The last one compared
  main `b9638e64` with the branch at `183fcb43` and found no difference outside the shop checks
  (`r2-verifier/main-vs-branch.txt`).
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
- `check_shop` types the maximum price with `--clear`, so the number-field defect (#412) cannot fail the journey
  check. The issue keeps abx code out of scope. The r2 verifier ruled the changed line accepted (`DECISIONS.md`).
- The merge of main keeps main's three new checks at 258 to 260 and moves the shop checks to 261 to 264
  (`DECISIONS.md`). The two branches collided because each appended checks to the same list position. Open issue
  #374 asks t_abx.py to look checks up by name. The rvf1 verifier ruled the four changed index lines accepted.
- The gatekeeper fixed the r2 review's should-fix (RV2-1, stale report text) in this report and the PR body itself,
  without a coder round: the finding names only the report and the PR text, and the gatekeeper writes both.

## Deferred

No follow-up issue: the verify loop did not reach its cap, and no `should-fix` finding stays open. Three nits stay:

- The label of the shop journey check says `type` 150 without `--clear` (RV2-N1). Dropping `--clear` once the
  number-field fix (#412) lands makes the label right again, as `DECISIONS.md` plans.
- The journey check compares exits to `[0] * 19`, where `[0] * r["n"]` would spare the count (RV2-N2). Changing it
  is a test-line change; it is not filed.
- The stale ruling text in this report and the PR body (RVF1-N1) is fixed with RV2-1.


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

### r2-verifier — verifier round 2

gate: `{"gate": "pass", "stage": "06-verify", "round": 2, "role": "verifier", "failed_checks": [], "not_exercised": ["focus and frontmost checks of every integration run (11 lines each)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 183fcb43: 1011 passed, exit 0 | pass | `r2-verifier/unit.txt` |
| V1 fixed: coder's forced_shop.py (type's click forced onto the Maximum price spin-up arrow, probe dx 0.388 dy -0.238 in both runs) at 183fcb43 on ports 9353/8874: the page records change 1 at the click, then 150; counts 60,30,20,20,16,12,12,12 and url shop/product.html?id=37 in both runs; checks 258-261 PASS, exit 0. Negative control, same forced click on the r1 head 3a214612 (no --clear): change 1 then 1150, counts stay 16, check 258 FAIL, exit 1 (forced-shop-r1head.txt) | pass | `r2-verifier/forced-shop-head.txt` |
| V1 Done-when bullet 'the evidence lists every abx error met on the way; each defect gets its own issue': REPORT.md section 'abx errors met on the way' lists the number-field defect with #412 (open, its body asks for its own t_abx.py check); the cited rf1-coder lines (integration.txt 202-205, 233-244; spinner-evidence.txt dx -0.084 in both runs) say what REPORT.md claims | pass | `r2-verifier/../REPORT.md` |
| integration t_abx.py at 183fcb43, lane A2 (9350/8871), screen locked: shop checks 258-261 PASS in all 4 runs (counts [60],[30],[20],[20],[16],[12],[12],[12], url .../shop/product.html?id=37, errors []); B5, A11 and B3 (lines 237, 243, 244) list all 5 shop loads. Run 1 and repeat 3 exit 1 with one FAIL each, the #34 wait-tab check (no popup=1 request reached the server); repeats 1 and 2 give 259 PASS, 0 FAIL. Main fails the #34 check at the same rate in the same lane (finding R2-N1), so no check main passes is lost to this diff (raw runs: integration.txt, integration-rerun1..3.txt) | pass | `r2-verifier/fail-tally.txt` |
| main-vs-branch regression: the same t_abx.py command on origin/main b9638e64 (git archive export, same lane): 256 PASS, 0 FAIL, 11 not exercised, exit 0. By check name against each branch run, the only differences are the branch's 4 new shop checks (PASS), main's #312 hiddendate check (not on the branch, which predates b9638e64), and in 2 of 4 branch runs the #34 wait-tab check (R2-N1). Same reproduction of #34 with the preceding page check (main 72bf2f98: wizard then wait-popup; branch: shop then wait-popup), alternating, 5 each: main fails 2 of 5, branch 1 of 5; alone it fails 0 of 5 on each (integration-main.txt, main-vs-reruns.txt, flake34-prev-ab.txt, flake34-ab.txt) | pass | `r2-verifier/main-vs-branch.txt` |
| tests-changed since tests commit cab03eb7: one changed line of stealth-check/t_abx.py (caf4b711, --clear on check_shop's Maximum price type), nothing under abx/tests, no merge commits, no abx/ or server.py change against merge base 72bf2f98. Ruled accepted by this verifier in DECISIONS.md | pass | `r2-verifier/tests-changed.txt` |
| focus and frontmost checks of every integration run (11 lines each) | not-exercised | screen locked for every run: frontmost app com.apple.loginwindow (screen-state.txt, screen-state-main.txt, screen-state-rerun1..3.txt) |

### r1-review — code-reviewer round 1

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 1, "role": "code-reviewer", "failed_checks": [], "not_exercised": [], "blocking": 0, "should_fix": 2, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at f09b9931: 1011 passed, exit 0 | pass | `r1-review/unit.txt` |
| tests-changed since tests commit cab03eb7: no merge commits; the branch's own commits change one test line (caf4b711, --clear on check_shop's Maximum price type), ruled accepted in DECISIONS.md by the r2 verifier; no abx/ or server.py change against merge base 72bf2f98; nothing outside evidence/ changed after caf4b711 except that DECISIONS.md ruling | pass | `r1-review/tests-changed.txt` |
| issue proof, the data: from products.json alone (reviewer's own script), product 37 ($118, 4.3) is the cheapest Hiking boots item with rating >= 4, Waterproof, size 10, price < 150, next is 25 at $129; the journey's filters give 60, 30, 20, 16, 12; page 2 by price is 18, 37, 25, 43; no price ties, no $150 item, no 4-star item on page 1 | pass | `r1-review/answer-check.txt` |

Findings:
- **RV1** (should-fix) The merge rule needs origin/main merged into the branch, and that merge conflicts in stealth-check/t_abx.py and DECISIONS.md. Main b9638e64 appended the #312 hidden-date check as ALL_CHECKS[258] and uses it at main's t_abx.py:1727. A resolution that keeps both ALL_CHECKS additions but leaves check_shop's indices at 258-261 reports the shop journey under the #312 label, gives #312's check two results and never reports the last shop label. The shop calls must move to 259-262. Those four changed test lines come from a conflict resolution, so the test-change rule needs a verifier's ruling on them in DECISIONS.md. — merge-main.txt (git merge-tree: CONFLICT in DECISIONS.md and stealth-check/t_abx.py; ALL_CHECKS[258] at origin/main:1727 and at HEAD:2060); also noted in r2-verifier/verdict.json summary
- **RV2** (should-fix) REPORT.md and the PR body still say the --clear test line needs or awaits a verifier's ruling, but DECISIONS.md holds the r2 verifier's ruling (accepted, commit f09b9931). REPORT.md line 3 calls 72bf2f98 origin/main, which is now b9638e64. REPORT.md has no r2-verifier section, so its checks table omits the r2 runs (4 full runs at 183fcb43, two with the #34 FAIL that main shares, R2-N1). A reader of the report would think the test change is still unruled. — REPORT.md lines 3, 58-60, 96 (quoted: 'That line needs a verifier's ruling.'); DECISIONS.md 'Ruling: the #359 rf1 coder's changed line' (git diff origin/main...HEAD -- DECISIONS.md); gh pr view 410 body: 'which awaits a verifier's ruling'

### rvf1-coder — coder round 3

gate: `{"gate": "pass", "stage": "06-code", "round": 3, "role": "coder", "failed_checks": [], "not_exercised": ["focus and frontmost checks, and the prerender check, of the integration run (12 lines: 7, 222, 226, 279, 289-296)"], "blocking": 0, "should_fix": 0, "nit": 0, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite after `git merge origin/main` (2f200b32), at merge commit ea00e946, macOS: 1027 passed, exit 0 | pass | `rvf1-coder/rebased-tests.txt` |
| integration t_abx.py at ea00e946, lane A2 (CDP 9350, web 8871), screen locked: 261 PASS, 1 FAIL, 12 not exercised, exit 1. The FAIL (line 206) is the #34 wait-tab check: the server logged no GET for /waitpopup.html?popup=1 (it/headers.jsonl), the same shape as R2-N1. The shop check and then the wait-tab check, repeated 3 times on the same lane at ea00e946, pass 3 of 3 (flake34-repeats.txt), so it is a flake by the workflow's rule; commented on #340 | pass | `rvf1-coder/integration.txt` |
| issue proof at ea00e946: shop checks 261 to 264 PASS (integration.txt lines 202-205): in 2 of 2 fresh loads every command exits 0, the counts read 60, 30, 20, 20, 16, 12, 12, 12 and the last click prints url=http://127.0.0.1:8871/shop/product.html?id=37; no request for shop/cart.html before the one Add to cart click; one open per run in actions.jsonl and every url change from a click, press or select; B5, A11 and B3 (lines 239, 245, 246) each list shop/index.html twice, shop/product.html twice and shop/cart.html once | pass | `rvf1-coder/integration.txt` |
| RV1 renumbering at ea00e946: each ALL_CHECKS label from 258 to 264 gets exactly one result line, under its own check's tag (258 #312, 259 and 260 #336, 261 to 264 #359 shop journey); 265 labels, none never reported, no `not reported` FAIL; label 70 reports twice, as it does on main (#336 r2-verifier run) | pass | `rvf1-coder/labels.txt` |
| tests-changed since tests commit cab03eb7: the branch's own commits change one test line (caf4b711, --clear; ruled accepted by the r2 verifier in DECISIONS.md); the merge commit ea00e946's remerge diff resolves the ALL_CHECKS conflict with main's three labels first, unchanged, and changes 4 lines of check_shop (ALL_CHECKS[258..261] to [261..264]), which need this round's verifier's ruling (recorded in DECISIONS.md); nothing under abx/tests changes; against origin/main the branch adds 91 lines to t_abx.py and removes none, and abx/ and server.py match main | pass | `rvf1-coder/tests-changed.txt` |
| focus and frontmost checks, and the prerender check, of the integration run (12 lines: 7, 222, 226, 279, 289-296) | not-exercised | screen locked for every run: frontmost app com.apple.loginwindow (screen-state.txt; flake34-repeats.txt headers) |

### rvf1-verifier — verifier round 3

gate: `{"gate": "pass", "stage": "06-verify", "round": 3, "role": "verifier", "failed_checks": [], "not_exercised": ["main-vs-branch regression run", "focus, frontmost and prerender lines of the integration run (12 lines: 4, 219, 223, 276, 286-293)"], "blocking": 0, "should_fix": 0, "nit": 1, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at cebdee91 (origin/main 2f200b32 merged), macOS: 1027 passed, exit 0 | pass | `rvf1-verifier/unit-tests.txt` |
| integration t_abx.py at cebdee91, lane A2 (CDP 9350, web 8871), screen locked: 262 PASS, 0 FAIL, 12 not exercised, exit 0 | pass | `rvf1-verifier/integration.txt` |
| issue proof at cebdee91: the four shop checks 261 to 264 PASS (integration.txt lines 199-202); B5, A11 and B3 PASS (lines 236, 242, 243) | pass | `rvf1-verifier/integration.txt` |
| RV1: each ALL_CHECKS label from 258 to 264 gets exactly one result line under its own check's tag (258 #312, 259-260 #336, 261-264 #359 shop journey); 265 labels, none unreported, no `not reported` FAIL (label 70 reports twice, as on main) | pass | `rvf1-verifier/labels.txt` |
| tests-untouched: branch's own commits since cab03eb7 change one test line (caf4b711, ruled by r2); merge ea00e946 remerge diff changes 4 index lines of check_shop and keeps every ALL_CHECKS label text; nothing under abx/tests; against origin/main 2f200b32 abx/ and server.py are identical and t_abx.py gains 91 lines, removes 0. The 4 index lines are ruled accepted in DECISIONS.md by this verifier | pass | `rvf1-verifier/tests-changed.txt` |
| main-vs-branch regression run | not-exercised | not run this round: the branch's diff against origin/main 2f200b32 changes no file under abx/ and not server.py, and only adds lines to t_abx.py (tests-changed.txt), so main's checks run the same code on both; the branch run has 0 FAIL. r2-verifier/main-vs-branch.txt holds the last main run (b9638e64) |
| focus, frontmost and prerender lines of the integration run (12 lines: 4, 219, 223, 276, 286-293) | not-exercised | screen locked: frontmost app com.apple.loginwindow (screen-state.txt) |

### r2-review — code-reviewer round 2

gate: `{"gate": "pass-with-fixes", "stage": "07-review", "round": 2, "role": "code-reviewer", "failed_checks": [], "not_exercised": ["integration run at this head"], "blocking": 0, "should_fix": 1, "nit": 2, "rejected_deviations": 0}`

| check | result | evidence file |
|---|---|---|
| full unit suite at 2b7fe72b (origin/main 2f200b32 merged), macOS: 1027 passed, exit 0 | pass | `r2-review/unit.txt` |
| tests-untouched at 2b7fe72b: origin/main has not moved (2f200b32); the branch's own commits since tests commit cab03eb7 change t_abx.py only in caf4b711 (--clear, ruled accepted by the r2 verifier in DECISIONS.md); the merge ea00e946's four index lines are ruled accepted by the rvf1 verifier in DECISIONS.md; against main t_abx.py gains 91 lines and loses 0, abx/ and server.py are unchanged, so no CDP method is added; cebdee91..HEAD changes only DECISIONS.md outside evidence/ | pass | `r2-review/tests-changed.txt` |
| issue proof, the data: the shop fixture is unchanged since 21a6c303, and the r1 reviewer's script on products.json at HEAD gives answer 37 ($118, 4.3), next 25 at $129, counts 60 30 20 16 12, page 2 by price 18 37 25 43, no 4-star item on page 1 | pass | `r2-review/fixture-unchanged.txt` |
| issue proof, journey and probe-wide gates: read, not re-run. The last full run, at cebdee91 (code identical to HEAD apart from DECISIONS.md), passes checks 261-264 with counts [60],[30],[20],[20],[16],[12],[12],[12], url .../shop/product.html?id=37 in 2 of 2 runs, cart log empty before the one Add to cart click, one open and 7 url changes by press/click/select per run, 5 shop loads; B5, A11 and B3 pass; 262 PASS, 0 FAIL, 12 not exercised, exit 0 | pass | `r2-review/../rvf1-verifier/integration.txt` |
| integration run at this head | not-exercised | not run by the reviewer: HEAD 2b7fe72b differs from cebdee91 only in DECISIONS.md and evidence/ (tests-changed.txt), and the rvf1 verifier's run at cebdee91 is cited above |

Findings:
- **RV2-1** (should-fix) REPORT.md and the PR body still say the merge commit's four changed index lines in check_shop need or await a verifier's ruling. The rvf1 verifier ruled them accepted in DECISIONS.md (commit 2b7fe72b). Both also give the coder's run at ea00e946 (261 PASS, 1 FAIL) as the latest full run, while the rvf1 verifier's run at cebdee91 gives 262 PASS, 0 FAIL, and REPORT.md has no rvf1-verifier table. A gatekeeper or user who reads the report would take the test change as unruled, which the test-change rule counts as blocking. The r1 review raised the same staleness for the --clear line (RV2), and the rvf1 verifier noted this case as nit RVF1-N1. — pr-body.txt lines 15 ('those four changed index lines await a verifier's ruling'), 25 and 30 ('the merge's four index lines (`ea00e946`) await a verifier's ruling'); REPORT.md line 72 ('Those four lines need a verifier's ruling.'); DECISIONS.md 'Ruling: the #359 merge commit's four changed lines' (git diff cebdee91 2b7fe72b -- DECISIONS.md, tests-changed.txt); ../rvf1-verifier/integration.txt summary line
