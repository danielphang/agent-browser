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


# ---- issue #1 loop 3: the negative-case matrix of evidence/issues/1-settle-carousel/design.md ------------------------
# The fake page now answers in the design's poll shape [href, visible-text length, readyState, 32-bit text hash] (the
# tests above put an element count in the 4th field; it acts as the hash). Each page below is its visible text as a
# function of time, copied from the page's script (r4-designer/matrix_replay.py). `main_rule` is origin/main c7fe6a6's
# Tab.settle on the same fake clock, so "same as main" and "earlier than main" are asserted, not described.
import random
import zlib

from abx import cli


def poll(text, href="http://x/", ready="complete"):
    return [href, len(text), ready, zlib.crc32(text.encode())]


def text_settle(monkeypatch, text_at, **kw):
    """Run Tab.settle on a page given as its visible text over time; return (result, seconds, text at the end)."""
    ok, secs = run_settle(monkeypatch, lambda t: poll(text_at(t)), **kw)
    return ok, secs, text_at(secs)


def main_rule(state, max_s=10.0, nav_s=0.0):
    """origin/main's settle: [href, text length, readyState] equal on 2 polls in a row on a complete document."""
    prev, same, first, now = None, 0, None, 0.0
    while now < max_s:
        now += 0.3
        cur = state(now)
        if cur is None:
            prev, same = None, 0
            continue
        cur = cur[:3]
        same, prev, first = (same + 1 if cur == prev else 0), cur, first or cur[0]
        if same >= 2 and cur[2] == "complete" and (cur[0] != first or now >= nav_s):
            return True, now
    return False, now


def main_on_text(text_at, **kw):
    return main_rule(lambda t: poll(text_at(t)), **kw)


SLIDES = ["Welcome", "Twilight rates after 3 pm every day", "Book a tee time", "Junior golf camps now open for summer"]


def slide(t):
    return SLIDES[int(t / 0.25) % 4]


def stream_words(t, stall=None):
    """33 words, one per 150 ms, then the marker. stall=(at, until): no new word in that window (a server pause)."""
    if stall and t >= stall[0]:
        t = stall[0] if t < stall[1] else stall[0] + t - stall[1]
    n = min(int(t / 0.15), 33)
    return "Answer:" + "".join(f" w{k}" for k in range(1, n + 1)) + (" STREAM-COMPLETE" if n >= 33 else "")


def carousel_page(t):
    return f"Carousel page\n{slide(t)}\nCarousel button"


def results(t, loading):
    return "Search\nResults\n" + "\n".join(f"RESULT-READY {k}" for k in range(10)) if t >= 4 else loading


MARKUP = ["Welcome", "Twilight rates after 3 pm", "Book a tee time"]
QUOTES = ["Quote one", "Second testimonial is longer", "Third"]
CLONE = ["Slide one", "Slide two is longer", "Slide 3"] * 2
VIEW = [300 + v % 600 for v in random.Random(1).choices(range(600), k=1000)]

PAGES = {  # name: (visible text at t, settle kwargs, marker that must be on the page when it settles, or None)
    "carousel open": (carousel_page, dict(max_s=20), None),
    "carousel click": (carousel_page, dict(nav_s=1.5), None),
    "carousel-markup": (lambda t: f"Carousel markup\n{MARKUP[int(t / 0.25) % 3]}\nCarousel button", dict(max_s=20), None),
    "carousel-clone": (lambda t: "Carousel clone\n" + "\n".join(CLONE[int(t / 0.25) % 3:][:3]), dict(max_s=20), None),
    "two-carousels": (lambda t: f"Golf\n{slide(t)}\n{QUOTES[int(t / 0.4) % 3]}\nTwo button", dict(max_s=20), None),
    "stream": (lambda t: "Answer\n" + stream_words(t), dict(max_s=20), "STREAM-COMPLETE"),
    "stream-carousel": (lambda t: f"Answer\n{slide(t)}\n" + stream_words(t), dict(max_s=20), "STREAM-COMPLETE"),
    "stream-carousel-stall": (lambda t: f"Answer\n{slide(t)}\n" + stream_words(t, stall=(1.5, 3.0)), dict(max_s=20),
                              "STREAM-COMPLETE"),
    "refilter": (lambda t: "Results\nApply filter\n" + ("\n".join(f"OLD result {k}" for k in range(12)) if t < 0.4 else
                 "\n".join(("NEWDONE" if k == 11 else "NEW") + f" result {k}" for k in range(min(int((t - 0.4) / 0.3), 12)))),
                 dict(nav_s=1.5), "NEWDONE"),
    "hidden-nodes": (lambda t: "Hidden nodes\nStatic visible text. NODES-PAGE", dict(max_s=20), "NODES-PAGE"),
    "clock-tenths": (lambda t: (lambda d: f"Flash deal\nEnds in {d // 600:02d}:{d // 10 % 60:02d}.{d % 10}\nDEAL-READY")(
                     2999 - int(t / 0.1)), dict(max_s=20), "DEAL-READY"),
    "viewers": (lambda t: f"Hotel room\n{VIEW[int(t / 0.5)]} people are looking at this room\nROOM-READY", dict(max_s=20),
                "ROOM-READY"),
    "clock-sec": (lambda t: f"Spring sale\nOffer ends in {8025 - int(t):06d}\nSALE-READY", dict(max_s=20), "SALE-READY"),
    "dots": (lambda t: results(t, "Search\nSearching" + "." * (int(t / 0.25) % 4)), dict(max_s=20), "RESULT-READY 9"),
    "blink-loading": (lambda t: results(t, "Search" + ("\nLoading results" if int(t / 0.3) % 2 == 0 else "")),
                      dict(max_s=20), "RESULT-READY 9"),
    "carousel-spa": (lambda t: "Tee times\n" + slide(t + 0.1) + "\nSearch tee times"
                     + ("".join(f"\nTEE-READY {k}" for k in range(8)) if t >= 2.5 else ""), dict(nav_s=1.5), "TEE-READY 7"),
    "carousel-clock": (lambda t: (lambda s: f"Golf\n{slide(t)}\nNext tee time in 00:{s // 60:02d}:{s % 60:02d}")(
                       750 - int(t)), dict(max_s=20), None),
    "slow": (lambda t: "Slow page\nrunning\n" + "\n".join(f"Row {k} of tee times loading" for k in range(1, min(int(t / 0.25), 10) + 1))
             + ("\nSlow ready" if int(t / 0.25) >= 10 else ""), dict(max_s=20), "Slow ready"),
    "static": (lambda t: "Static page text", dict(max_s=20), None),
}


def settle_page(monkeypatch, name):
    text_at, kw, marker = PAGES[name]
    ok, secs, text = text_settle(monkeypatch, text_at, **kw)
    return ok, secs, (marker is None or marker in text), main_on_text(text_at, **kw)


# rows 3, 5, 6, 7, slow, static: main's rule decides, so the result and the time are exactly main's, and never "cycling"
SAME_AS_MAIN = ["stream", "refilter", "hidden-nodes", "clock-tenths", "viewers", "clock-sec", "slow", "static",
                "carousel-clone"]


def test_rows_main_settles_are_identical_to_main(monkeypatch):
    for name in SAME_AS_MAIN:
        ok, secs, marker, ref = settle_page(monkeypatch, name)
        assert ok is True and marker and (ok, secs) == ref, (name, ok, secs, marker, ref)


def test_same_length_tickers_settle_within_1s_without_cycling(monkeypatch):
    """V3-1 (row 7): a tenths countdown and a viewer counter keep their length; main settles them at ~0.9 s."""
    for name in ("clock-tenths", "viewers", "clock-sec"):
        ok, secs, _, _ = settle_page(monkeypatch, name)
        assert ok is True and secs <= 1.0, (name, ok, secs)


def test_carousel_rows_settle_early_and_say_cycling(monkeypatch):
    """Rows 1-2: the issue's target. Main times out on every one of these."""
    limits = {"carousel open": 2.0, "carousel click": 2.5, "carousel-markup": 2.0, "two-carousels": 5.0}
    for name, limit in limits.items():
        ok, secs, _, ref = settle_page(monkeypatch, name)
        assert ok == "cycling" and secs <= limit and ref[0] is False, (name, ok, secs, ref)


def test_stream_on_carousel_page_settles_complete_and_says_cycling(monkeypatch):
    """Row 4 (R2-1): the stream holds settle until it ends; then the carousel repeats and settle says so."""
    ok, secs, marker, ref = settle_page(monkeypatch, "stream-carousel")
    assert ok == "cycling" and marker and secs < ref[1], (ok, secs, marker, ref)


def test_stalled_stream_on_carousel_page_is_flagged_never_true(monkeypatch):
    """Row 4b (design review A1): a 1.5 s pause mid-stream lets the carousel repeat; settle may stop on the partial
    answer, but only as the recorded trade-off, i.e. with "cycling", never as a plain True."""
    ok, secs, marker, ref = settle_page(monkeypatch, "stream-carousel-stall")
    assert ok == "cycling", (ok, secs, marker, ref)


def test_loading_animation_rows_say_cycling(monkeypatch):
    """Row 8 (8a dots, 8b blink, 8c carousel plus a late batch): indistinguishable from the carousel before the results
    arrive, so settle stops early; it must say "cycling" so the agent knows to `abx wait --text`."""
    for name in ("dots", "blink-loading", "carousel-spa"):
        ok, secs, _, ref = settle_page(monkeypatch, name)
        assert ok == "cycling" and (not ref[0] or secs < ref[1]), (name, ok, secs, ref)


def test_carousel_with_ticking_clock_times_out_like_main(monkeypatch):
    """Row 9 (V3-3, out of scope): no full text repeats and the length swings, so neither rule fires; same as main."""
    ok, secs, _, ref = settle_page(monkeypatch, "carousel-clock")
    assert ok is False and (ok, secs) == ref, (ok, secs, ref)


def random_sequence(rng):
    """40 polls mixing repeats, a carousel pool, new text, same-length tickers, navigation gaps, loading and URL moves."""
    href, pool, seq = "http://x/", [[rng.randint(1, 9), rng.randint(0, 3)] for _ in range(rng.randint(1, 5))], []
    for _ in range(40):
        r, last = rng.random(), next((p for p in reversed(seq) if p), None)
        if r < 0.3 and last:
            cur = list(last)
        elif r < 0.6:
            length, h = rng.choice(pool)
            cur = [href, length, "complete", h]
        elif r < 0.8:
            cur = [href, rng.randint(1, 9), "complete", rng.randint(10, 10 ** 6)]
        elif r < 0.9 and last:
            cur = [last[0], last[1], last[2], rng.randint(10, 10 ** 6)]
        elif r < 0.93:
            cur = None
        elif r < 0.97:
            cur = [href, rng.randint(1, 9), "interactive", rng.randint(0, 3)]
        else:
            href = rng.choice(["http://x/", "http://x/next"])
            cur = [href, rng.randint(1, 9), "complete", rng.randint(0, 3)]
        seq.append(cur)
    return seq


def test_never_later_than_main_and_cycling_exactly_when_earlier(monkeypatch):
    """Design Properties 1 and 2 on 2000 seeded random poll sequences: settle never ends later than main's rule, and it
    returns "cycling" exactly when it ends earlier (so a plain True means main would have stopped on that same poll)."""
    rng = random.Random(1)
    for i in range(2000):
        seq = random_sequence(rng)
        state = lambda t, s=seq: s[min(int(round(t / 0.3)) - 1, len(s) - 1)]  # noqa: E731
        kw = dict(max_s=rng.choice([3.0, 10.0]), nav_s=rng.choice([0.0, 1.5]))
        ok, secs = run_settle(monkeypatch, state, **kw)
        ref_ok, ref_secs = main_rule(state, **kw)
        earlier = bool(ok) and (not ref_ok or secs < ref_secs - 1e-9)
        assert not (ref_ok and (not ok or secs > ref_secs + 1e-9)), ("later than main", i, seq, kw, ok, secs, ref_secs)
        assert (ok == "cycling") == earlier, ("cycling mismatch", i, seq, kw, ok, secs, ref_ok, ref_secs)
        assert ok is not True or (ref_ok, ref_secs) == (True, secs), ("True but not main's poll", i, ok, secs, ref_secs)


class SettleTab:
    def __init__(self, result):
        self.result = result

    async def settle(self, max_s=10.0, nav_s=0.0):
        return self.result


def cli_settle_lines(tmp_path, result):
    run = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": str(tmp_path)})
    run.tab = SettleTab(result)
    asyncio.run(run.settle())
    return run.lines


CYCLING = 'settle: cycling text (carousel or loading animation); if content is missing, abx wait --text "<expected>"'


def test_cli_prints_cycling_line_and_never_timeout_with_it(tmp_path):
    assert cli_settle_lines(tmp_path, "cycling") == [CYCLING]


def test_cli_timeout_and_true_unchanged(tmp_path):
    assert cli_settle_lines(tmp_path, False) == ["settle: timeout"]
    assert cli_settle_lines(tmp_path, True) == []
