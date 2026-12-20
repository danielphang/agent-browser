# #359 Shop journey: find one product through search, facets, price, sort and page 2, and never add to cart

**Goal.** An agent finds "the cheapest 4-star waterproof hiking boot under $150 in size 10" on a local shop with abx
and stops on the product page. A new fixture, `stealth-check/www/shop/`, chains the mechanisms that the other pages
test one at a time. `index.html` has a search box, a facet sidebar in its own scroll pane (Size hides 10 to 13 behind
"Show more"), Min and Max price fields with Go, a Sort by dropdown, an "N results" line, result cards drawn from
`products.json` and numbered pages. Every change writes the URL with `pushState` and redraws the cards in place.
`products.json` holds 60 products, and product 37 alone answers the task. `product.html?id=N` has a Size dropdown and
an Add to cart button that sends a GET to `shop/cart.html`, so the server's request log records any add. A new
`stealth-check/t_abx.py` section drives the journey.

**Out of scope.** abx code, `stealth-check/server.py`, real websites. The stale-ref check after a redraw belongs to
its own issue (#355). A defect met on the way gets its own issue and is not fixed here.

**Done when / proof.**
- Red first: the new t_abx.py checks, committed alone, fail with no shop fixture in the tree (`r1-coder/red.txt`).
- In 2 of 2 fresh loads the scripted sequence (search, Waterproof, Show more and size 10, Max price 150 and Go, sort
  by price, page 2, the product's link) ends with `url=` on `shop/product.html?id=37`, and the "N results" line
  after each step shows the count the data gives.
- After those runs the server's request log holds no request for `shop/cart.html`. A click on Add to cart afterwards
  logs one, so the log can see an add.
- In those runs `actions.jsonl` holds one `open`, the start URL. Every row whose url differs from the row before it
  is a click, press or select.
- The full t_abx.py run passes, and its probe-wide checks read the shop pages. Unit suite green.
- The evidence lists every abx error met on the way; each defect gets its own issue.

**Tier.** small: one fixture folder, one t_abx.py section, no abx code, no new CDP method. The coder writes the
failing checks first. The screen was locked at start (`r1-coder/screen-state-start.txt`), so the focus checks of the
integration run will be not-exercised.
