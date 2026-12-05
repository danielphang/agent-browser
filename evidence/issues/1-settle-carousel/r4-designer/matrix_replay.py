#!/usr/bin/env python3
"""Designer (issue #1, loop 3): replay every negative-case page class against Tab.settle on a fake clock, for the abx
package on sys.path (main, the r3 branch, or the design prototype; pick with `uv run --project <abx>`).
Each page is modelled as its visible text (innerText) as a function of time, copied from the page's script; the fake
read answers in the shape that impl's settle expects, so all three see the same text sequence.
usage: uv run --project <abx> python matrix_replay.py <label>"""
import asyncio, random, sys, types, zlib
from abx import page

KIND = "proto" if hasattr(page, "SETTLE_JS") else "r3" if hasattr(page, "TEXT_SIG_JS") else "main"

def answer(href, text, ready):
    h = zlib.crc32(text.encode())
    if KIND == "proto": return [href, len(text), ready, h]
    if KIND == "r3": return [href, f"{len(text)}:{h}", ready]
    return [href, len(text), ready]

def run(text_at, max_s=10.0, nav_s=0.0, ready_at=lambda t: "complete", href_at=lambda t: "http://x/"):
    now = [0.0]
    async def sleep(s): now[0] += s + 0.01  # 10 ms per poll for the CDP round trip
    async def read(expr, default, wait=5.0): return answer(href_at(now[0]), text_at(now[0]), ready_at(now[0]))
    page.asyncio = types.SimpleNamespace(sleep=sleep)
    page.time = types.SimpleNamespace(monotonic=lambda: now[0])
    tab = page.Tab(None, "T", "S"); tab.read = read
    ok = asyncio.run(tab.settle(max_s, nav_s))
    return ok, round(now[0], 2), text_at(now[0])

SLIDES = ['Welcome', 'Twilight rates after 3 pm every day', 'Book a tee time', 'Junior golf camps now open for summer']
slide = lambda t: SLIDES[int(t / 0.25) % 4]
def stream(t):  # 33 words, one per 150 ms, then the marker
    n = min(int(t / 0.15), 33)
    return "Answer:" + "".join(f" w{k}" for k in range(1, n + 1)) + (" STREAM-COMPLETE" if n >= 33 else "")
def refilter(t):  # after the click: old rows 0.4 s, then cleared, a new row per 300 ms
    if t < 0.4: return "Results\nApply filter\n" + "\n".join(f"OLD result {k}" for k in range(12))
    n = min(int((t - 0.4) / 0.3), 12)
    return "Results\nApply filter\n" + "\n".join(("NEWDONE" if k == 11 else "NEW") + f" result {k}" for k in range(n))
def tenths(t):
    d = 2999 - int(t / 0.1); s = d // 10
    return f"Flash deal\nEnds in {s // 60:02d}:{s % 60:02d}.{d % 10}\nStatic text. DEAL-READY"
VIEW = [300 + random.Random(1).randrange(600) for _ in range(1000)]
VIEW = [300 + v % 600 for v in random.Random(1).choices(range(600), k=1000)]
def dots(t):
    if t >= 4: return "Search\nResults\n" + "\n".join(f"RESULT-READY {k}" for k in range(10))
    return "Search\nSearching" + "." * ((int(t / 0.25)) % 4)
def blink(t):
    if t >= 4: return "Search\nResults\n" + "\n".join(f"RESULT-READY {k}" for k in range(10))
    return "Search" + ("\nLoading results" if int(t / 0.3) % 2 == 0 else "")
def carousel_clock(t):
    s = 750 - int(t); return f"Golf\n{slide(t)}\nNext tee time in 00:{s // 60:02d}:{s % 60:02d}"
def carousel_spa(t):  # click at t=0; 8 results in one batch at 2.5 s
    return "Tee times\n" + slide(t + 0.1) + "\nSearch tee times" + ("".join(f"\nTEE-READY {k}" for k in range(8)) if t >= 2.5 else "")
def slow(t):
    n = min(int(t / 0.25), 10)
    return "Slow page\nrunning\n" + "\n".join(f"Row {k} of tee times loading" for k in range(1, n + 1)) + ("\nSlow ready" if n == 10 else "")
B = ['Quote one', 'Second testimonial is longer', 'Third']
MARKUP = ['Welcome', 'Twilight rates after 3 pm', 'Book a tee time']

ROWS = [  # (row, page, act, text_at, kwargs, marker that must be in the text at settle time or None)
    ("1", "carousel.html", "open", lambda t: f"Carousel page\n{slide(t)}\nCarousel button", dict(max_s=20), None),
    ("1", "carousel.html", "click", lambda t: f"Carousel page\n{slide(t)}\nCarousel button", dict(nav_s=1.5), None),
    ("2", "carousel-markup.html", "open", lambda t: f"Carousel markup\n{MARKUP[int(t / 0.25) % 3]}\nCarousel button", dict(max_s=20), None),
    ("2", "carousel-clone.html", "open", lambda t: "Carousel clone\n" + "\n".join((['Slide one', 'Slide two is longer', 'Slide 3'] * 2)[int(t / 0.25) % 3:][:3]), dict(max_s=20), None),
    ("2", "two-carousels.html", "open", lambda t: f"Golf\n{slide(t)}\n{B[int(t / 0.4) % 3]}\nTwo button", dict(max_s=20), None),
    ("3", "stream.html", "open", lambda t: "Answer\n" + stream(t), dict(max_s=20), "STREAM-COMPLETE"),
    ("4", "stream-carousel.html", "open", lambda t: f"Answer\n{slide(t)}\n" + stream(t), dict(max_s=20), "STREAM-COMPLETE"),
    ("5", "refilter.html", "click", refilter, dict(nav_s=1.5), "NEWDONE"),
    ("6", "hidden-nodes.html", "open", lambda t: "Hidden nodes\nStatic visible text. NODES-PAGE", dict(max_s=20), "NODES-PAGE"),
    ("6", "hidden-burst.html", "open", lambda t: "Hidden burst\nStatic visible text. BURST-PAGE", dict(max_s=20), "BURST-PAGE"),
    ("7", "clock-tenths.html", "open", tenths, dict(max_s=20), "DEAL-READY"),
    ("7", "viewers.html", "open", lambda t: f"Hotel room\n{VIEW[int(t / 0.5)]} people are looking at this room\nStatic text. ROOM-READY", dict(max_s=20), "ROOM-READY"),
    ("7", "clock-sec.html", "open", lambda t: f"Spring sale\nOffer ends in {8025 - int(t):06d}\nSALE-READY", dict(max_s=20), "SALE-READY"),
    ("8", "dots.html", "open", dots, dict(max_s=20), "RESULT-READY 9"),
    ("8", "blink-loading.html", "open", blink, dict(max_s=20), "RESULT-READY 9"),
    ("8", "carousel-spa.html", "click", carousel_spa, dict(nav_s=1.5), "TEE-READY 7"),
    ("9", "carousel-clock.html", "open", carousel_clock, dict(max_s=20), None),
    ("-", "slow.html", "open", slow, dict(max_s=20), "Slow ready"),
    ("-", "static page", "open", lambda t: "Static page text", dict(max_s=20), None),
]
label = sys.argv[1] if len(sys.argv) > 1 else KIND
print(f"# impl={label} ({KIND})")
for row, name, act, f, kw, marker in ROWS:
    ok, secs, text = run(f, **kw)
    m = "" if marker is None else f"  {marker} {'present' if marker in text else 'ABSENT'}"
    print(f"row {row:>2}  {name:<22} {act:<5}  {("settled+HINT" if ok == "cycling" else "settled") if ok else "TIMEOUT"} at {secs:5.2f} s{m}")

# Differential: random poll sequences mixing carousels, streams, tickers and repeats; does this impl ever settle
# LATER than main's rule would on the same sequence? (main's rule recomputed here, as in origin/main Tab.settle)
def main_rule_time(seq, max_s=10.0):
    prev, same, t = None, 0, 0.0
    for text in seq:
        t = round(t + 0.31, 2)
        if t >= max_s + 0.31: break
        cur = len(text); same = same + 1 if cur == prev else 0; prev = cur
        if same >= 2: return True, t
    return False, None
rng = random.Random(7); later = earlier = equal = 0; worst = None; hint_mismatch = 0
alphabet = ["aa", "bbb", "c", "dddd", "aa ", "x"]
for trial in range(5000):
    pool = [rng.choice(alphabet) * rng.randint(1, 3) for _ in range(rng.randint(1, 5))]
    seq = []
    for i in range(40):
        r = rng.random()
        seq.append(rng.choice(pool) if r < 0.6 else "".join(rng.choice("abc") for _ in range(rng.randint(1, 6))))
    m_ok, m_t = main_rule_time(seq)
    i_ok, i_t, _ = run(lambda t, s=seq: s[min(int(round(t / 0.31)) - 1, len(s) - 1)], max_s=10.0)
    differs = i_ok and (not m_ok or i_t < m_t - 1e-6)
    hint_mismatch += KIND == "proto" and i_ok and ((i_ok == "cycling") != differs)
    if m_ok and (not i_ok or i_t > m_t + 1e-6): later += 1; worst = worst or (seq[:12], m_t, i_t)
    elif i_ok and (not m_ok or i_t < m_t - 1e-6): earlier += 1
    else: equal += 1
print(f"differential vs main's rule, 5000 random sequences: later={later} earlier={earlier} same={equal}"
      + (f"  first later example: {worst}" if worst else "")
      + (f"\n'cycling' returned exactly when settling earlier than main's rule: mismatches={hint_mismatch}" if KIND == "proto" else ""))
