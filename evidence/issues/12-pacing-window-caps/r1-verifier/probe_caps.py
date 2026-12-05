"""Verifier probes for #12 against abx.pace at HEAD (fake clock; no browser). Run:
   cd abx && uv run python ../evidence/issues/12-pacing-window-caps/r1-verifier/probe_caps.py <tmpdir>"""
import json, random, sys, time, bisect
from pathlib import Path
from abx import pace

tmp = Path(sys.argv[1]); tmp.mkdir(parents=True, exist_ok=True)

class FT:
    def __init__(s): s.t = 1_800_000_000.0
    def clock(s): return s.t
    def sleep(s, x): assert x >= 0; s.t += x

def max_in_window(times, w):
    times = sorted(times); best = 0
    for i, t in enumerate(times):
        j = bisect.bisect_left(times, t + w)  # slots in [t, t+w)
        best = max(best, j - i)
    return best

def fresh(name, caps=None):
    p = tmp / name
    if p.exists(): p.unlink()
    if caps is not None: p.write_text(json.dumps({"caps": caps}))
    return p

# 1. long single-agent run with defaults: 2500 acts on one domain; no window ever exceeded; time taken
ft = FT(); path = fresh("long.json")
pc = pace.Pacer(path, clock=ft.clock, sleep=ft.sleep, rng=random.Random(1), env={})
slots, capwaits = [], {}
import io, contextlib
with contextlib.redirect_stderr(io.StringIO()):
    for i in range(2500):
        pc.before("example.com"); slots.append(ft.t)
        if pc.cap: capwaits[pc.cap] = capwaits.get(pc.cap, 0) + 1
        pc.after("act", "example.com", "example.com")
res = {k: max_in_window(slots, pace.window_s(k)) for k in pace.DEFAULT_CAPS}
print("1 long default run: acts=2500 span_h=%.2f max_per_window=%s caps=%s cap_waits=%s file_bytes=%d" % (
    (slots[-1] - slots[0]) / 3600, res, pace.DEFAULT_CAPS, capwaits, path.stat().st_size))
print("  violations:", {k: (res[k], c) for k, c in pace.DEFAULT_CAPS.items() if res[k] > c} or "none")

# 2. random caps, two agents (two Pacer objects, one file) interleaved, random gaps between agents' calls
viol = 0
for trial in range(200):
    r = random.Random(trial)
    caps = {"*": {"10s": r.randint(1, 4), "1m": r.randint(2, 8), "10m": None, "1h": None, "24h": None}}
    ft = FT(); path = fresh("multi.json", caps)
    ps = [pace.Pacer(path, clock=ft.clock, sleep=ft.sleep, rng=random.Random(trial * 10 + k), env={}) for k in (0, 1)]
    actual = []
    with contextlib.redirect_stderr(io.StringIO()):
        for i in range(60):
            p = r.choice(ps)
            # emulate agent B reserving while A is asleep: reserve slot without advancing clock first
            p.before("x.com"); actual.append(ft.t); p.after("act", "x.com", "x.com")
            ft.t += r.random() * 3
    for k, c in caps["*"].items():
        if c and max_in_window(actual, pace.window_s(k)) > c: viol += 1
print("2 random caps x200 trials, two Pacers on one file: window violations =", viol)

# 3. landed-domain: open a.com that redirects to b.com, b.com capped 2/30s; landings are recorded but not capped
ft = FT(); path = fresh("landed.json", {"b.com": {"30s": 2}})
p = pace.Pacer(path, clock=ft.clock, sleep=ft.sleep, rng=random.Random(3), env={})
landings = []
with contextlib.redirect_stderr(io.StringIO()):
    for i in range(4):
        p.before("a.com"); p.after("open", "a.com", "b.com"); landings.append(ft.t)
print("3 open a.com -> lands b.com x4 under b.com cap 2/30s: b.com loads at +%s s; max in 30s window = %d (cap 2)" % (
    [round(t - landings[0], 1) for t in landings], max_in_window(landings, 30)))
with contextlib.redirect_stderr(io.StringIO()) as e:
    w = p.before("b.com")
print("  next act on b.com then waits %.1fs cap=%s" % (w, p.cap))

# 4. malformed caps shapes -> what error does an act get?
for bad in ({"*": 300}, [], {"*": {"1d": 5}}, {"a.com": {"1m": "5"}}, "x"):
    ft = FT(); path = fresh("bad.json"); path.write_text(json.dumps({"caps": bad}))
    p = pace.Pacer(path, clock=ft.clock, sleep=ft.sleep, rng=random.Random(0), env={})
    try:
        p.before("a.com"); out = "no error"
    except Exception as ex:
        out = f"{type(ex).__name__}: {ex}"
    print("4 caps=%s -> %s; file intact=%s" % (json.dumps(bad), out, json.loads(path.read_text()).get("caps") == bad))

# 5. stale-domain history: a domain visited once is never pruned unless visited again
ft = FT(); path = fresh("stale.json")
p = pace.Pacer(path, clock=ft.clock, sleep=ft.sleep, rng=random.Random(0), env={})
with contextlib.redirect_stderr(io.StringIO()):
    p.before("once.com"); p.after("act", "once.com")
    ft.t += 30 * 86400
    p.before("other.com"); p.after("act", "other.com")
print("5 hist after 30 days:", {d: len(v) for d, v in json.loads(path.read_text())["hist"].items()})

# 6. timing of before() with a full 24h history (2000 slots)
t = time.perf_counter()
p = pace.Pacer(tmp / "long.json", clock=lambda: slots[-1] + 1, sleep=lambda s: None, rng=random.Random(0), env={})
with contextlib.redirect_stderr(io.StringIO()):
    for _ in range(20): p.before("example.com")
print("6 before() with full history: %.1f ms per call" % ((time.perf_counter() - t) / 20 * 1000))
