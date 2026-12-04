"""Tab.settle on a fake clock (issue #1): rotating text alone must not keep a page unsettled; growing pages must.

The fake page answers settle's poll with [href, innerText length, readyState, element count] as a function of the fake
time, so these tests run in milliseconds and pin the decision rule, not the timing of a real browser.
"""
import asyncio
import types

from abx import page


def run_settle(monkeypatch, state, **kw):
    """Run Tab.settle against `state(t) -> [href, text_len, ready_state, n_elements]`; return (settled, seconds)."""
    now = [0.0]

    async def sleep(s):
        now[0] += s

    async def read(expr, default, wait=5.0):
        return state(now[0])

    monkeypatch.setattr(page, "asyncio", types.SimpleNamespace(sleep=sleep))
    monkeypatch.setattr(page, "time", types.SimpleNamespace(monotonic=lambda: now[0]))
    tab = page.Tab(None, "T", "S")
    tab.read = read
    ok = asyncio.run(tab.settle(**kw))
    return ok, now[0]


def carousel(t, href="http://x/"):
    """Text swaps every 250 ms (slides of different length); no element is added or removed."""
    return [href, 1000 + 37 * (int(t / 0.25) % 3), "complete", 400]


def test_carousel_page_settles_within_2s(monkeypatch):
    ok, secs = run_settle(monkeypatch, carousel)
    assert ok and secs <= 2.0, (ok, secs)


def test_carousel_page_settles_within_2s_on_open(monkeypatch):
    ok, secs = run_settle(monkeypatch, carousel, max_s=20)
    assert ok and secs <= 2.0, (ok, secs)


def test_carousel_click_still_waits_nav_s(monkeypatch):
    ok, secs = run_settle(monkeypatch, carousel, nav_s=1.5)
    assert ok and 1.5 <= secs <= 2.5, (ok, secs)


def test_static_page_settles_as_fast_as_before(monkeypatch):
    ok, secs = run_settle(monkeypatch, lambda t: ["http://x/", 500, "complete", 120])
    assert ok and secs <= 1.0, (ok, secs)


def test_progressive_render_waits_until_growth_stops(monkeypatch):
    """slow.html / SPA results: a row added every 250 ms for 2.5 s; settling earlier would snapshot a half page."""
    def growing(t):
        rows = min(int(t / 0.25), 10)
        return ["http://x/", 200 + 30 * rows, "complete", 50 + rows]
    ok, secs = run_settle(monkeypatch, growing)
    assert ok and secs >= 2.5, (ok, secs)


def test_progressive_render_with_carousel_waits_until_growth_stops(monkeypatch):
    """Results still arriving on a page that also has a carousel: the carousel must not hide the growth."""
    def growing(t):
        rows = min(int(t / 0.25), 10)
        return ["http://x/", carousel(t)[1] + 30 * rows, "complete", 400 + rows]
    ok, secs = run_settle(monkeypatch, growing)
    assert ok and secs >= 2.5, (ok, secs)


def test_carousel_on_loading_document_does_not_settle(monkeypatch):
    ok, secs = run_settle(monkeypatch, lambda t: carousel(t)[:2] + ["interactive", 400], max_s=3)
    assert not ok and secs >= 3, (ok, secs)


def test_url_change_restarts_the_wait(monkeypatch):
    ok, secs = run_settle(monkeypatch, lambda t: carousel(t, "http://x/" if t < 0.8 else "http://x/next"))
    assert ok and secs >= 1.4, (ok, secs)


def test_streamed_text_in_one_element_waits_until_it_stops(monkeypatch):
    """V1: an answer streamed into one existing element (element count fixed) for 5 s must not settle mid-stream."""
    def stream(t):
        return ["http://x/", 100 + 3 * min(int(t / 0.15), 33), "complete", 40]
    ok, secs = run_settle(monkeypatch, stream)
    assert ok and secs >= 5.0, (ok, secs)


def test_carousel_swapping_markup_settles_within_2s(monkeypatch):
    """V2: slides with 0, 1 or 2 child elements: element count goes up and down forever but never past its high."""
    def markup(t):
        k = int(t / 0.25) % 3
        return ["http://x/", 1000 + 37 * k, "complete", 400 + k]
    ok, secs = run_settle(monkeypatch, markup)
    assert ok and secs <= 2.0, (ok, secs)


def test_hidden_nodes_added_forever_settle_on_static_text(monkeypatch):
    """R2-3: visible text never changes but an invisible element is appended every 200 ms (pixels, tag scripts)."""
    ok, secs = run_settle(monkeypatch, lambda t: ["http://x/", 45, "complete", 10 + int(t / 0.2)], max_s=20)
    assert ok and secs <= 1.5, (ok, secs)


def test_stream_on_a_carousel_page_waits_until_the_stream_stops(monkeypatch):
    """R2-1: slides swing the text length by 30 chars while an answer grows by 4 chars every 300 ms until 4.8 s."""
    def state(t):
        return ["http://x/", 20 + (37, 7)[int(t / 3) % 2] + 4 * min(int(t / 0.3), 16), "complete", 9]
    ok, secs = run_settle(monkeypatch, state, max_s=20)
    assert ok and secs >= 4.8, (ok, secs)


def test_same_href_rerender_waits_for_the_new_rows(monkeypatch):
    """R2-2: an SPA keeps 12 old rows for 0.4 s, clears them, then renders 12 new rows one per 300 ms (until 4.0 s)."""
    def state(t):
        rows = min(int((t - 0.4) / 0.3) + 1, 12)
        return ["http://x/", 178 if t < 0.4 else 20 + 13 * rows, "complete", 21 if t < 0.4 else 9 + rows]
    ok, secs = run_settle(monkeypatch, state, nav_s=1.5)
    assert ok and secs >= 4.0, (ok, secs)
