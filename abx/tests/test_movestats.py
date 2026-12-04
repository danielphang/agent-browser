"""stealth-check/movestats.py: the gate t_abx.py applies to the probe's per-click move log (issue #71).
TELLS C9 (move timing: burst, constant interval) and C2 `beh.pointer.linear` (straight line, constant speed).
abx's own paths must pass; the shapes a naive driver sends must not."""
import math
import random
import sys
from pathlib import Path

import pytest

from abx import human

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "stealth-check"))
import movestats  # noqa: E402

CASES = [((100, 100), (700, 500), 120), ((640, 400), (660, 410), 40), ((50, 600), (1200, 80), 20),
         ((300, 300), (300, 700), 300), ((400, 300), (400, 300), 50)]


def abx_path(start, end, width, seed):
    """What the probe logs for an abx move: [t, x, y] with t from the path schedule (ms)."""
    return [[t, x, y] for x, y, t in human.mouse_path(start, end, width, random.Random(seed))]


def playwright_steps(start, end, steps, dt):
    """Playwright `mouse.move(x, y, steps=n)`: n evenly spaced points on the straight line, `dt` ms apart."""
    (x0, y0), (x1, y1) = start, end
    return [[i * dt, x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps] for i in range(steps + 1)]


@pytest.mark.parametrize("start,end,width", CASES)
def test_abx_paths_pass(start, end, width):
    for seed in range(60):
        s = movestats.path_stats(abx_path(start, end, width, seed))
        assert movestats.path_problems(s) == [], (seed, s)


def test_abx_path_with_dispatch_latency_passes():
    """Real timestamps carry dispatch latency on top of the schedule: each send starts at its scheduled time or when
    the previous one returned, takes 0.3-3 ms, and now and then stalls 25 ms (abx then sends the overdue moves at once,
    page.py move_to)."""
    rng = random.Random(7)
    for seed in range(60):
        p = abx_path((120, 650), (980, 200), 60, seed)
        done = 0.0
        for q in p[1:]:
            q[0] = done = max(q[0], done) + rng.uniform(0.3, 3.0) + (25 if rng.random() < 0.03 else 0)
        assert movestats.path_problems(movestats.path_stats(p)) == [], seed


def test_stats_fields():
    s = movestats.path_stats(playwright_steps((100, 100), (500, 400), 20, 1.0))
    assert s["n"] == 21
    assert s["med_ms"] == pytest.approx(1.0)
    assert s["sd_ms"] == pytest.approx(0.0, abs=1e-9)
    assert s["burst"] == pytest.approx(1.0)
    assert s["chord"] == pytest.approx(500.0)
    assert s["bow"] == pytest.approx(0.0, abs=1e-9)
    assert s["step_cv"] == pytest.approx(0.0, abs=1e-9)


def test_playwright_burst_fails_timing_and_shape():
    probs = movestats.path_problems(movestats.path_stats(playwright_steps((100, 100), (700, 450), 20, 0.5)))
    assert any(p.startswith("burst") for p in probs), probs
    assert any(p.startswith("straight") for p in probs), probs
    assert any(p.startswith("constant speed") for p in probs), probs


def test_straight_line_with_human_timing_fails_shape_only():
    rng = random.Random(3)
    p = playwright_steps((100, 600), (900, 200), 40, 12)
    for i, q in enumerate(p):
        q[0] += rng.uniform(-4, 4) if i else 0
    p.sort()
    probs = movestats.path_problems(movestats.path_stats(p))
    assert any(x.startswith("straight") for x in probs), probs
    assert not any(x.startswith(("burst", "median interval", "constant interval")) for x in probs), probs


def test_constant_interval_fails():
    """A fixed-tick loop (setInterval-like, sd < 1 ms) is the `sample_interval_sd_ms` signal."""
    p = [[i * 16.0, x, y] for i, (x, y, _) in enumerate(human.mouse_path((100, 100), (800, 500), 50, random.Random(1)))]
    probs = movestats.path_problems(movestats.path_stats(p))
    assert any(x.startswith("constant interval") for x in probs), probs


def test_slow_and_fast_medians_fail():
    for dt in (2.0, 40.0):
        p = abx_path((100, 100), (800, 500), 50, 1)
        p = [[i * dt + (0.5 * (i % 3)), x, y] for i, (_, x, y) in enumerate(p)]
        probs = movestats.path_problems(movestats.path_stats(p))
        assert any(x.startswith("median interval") for x in probs), (dt, probs)


def test_short_path_judged_on_timing_only():
    p = playwright_steps((400, 300), (420, 310), 12, 12)
    for i, q in enumerate(p):
        q[0] += (i % 4) * 1.5
    assert movestats.path_problems(movestats.path_stats(p)) == []


def test_too_few_moves_is_a_problem():
    assert movestats.path_problems(movestats.path_stats([[0, 1, 1], [10, 50, 50]])) != []
    assert movestats.path_problems(movestats.path_stats([])) != []


def test_bow_measures_distance_from_chord():
    p = [[0, 0, 0], [10, 50, 10], [20, 100, 0]]
    assert movestats.path_stats(p)["bow"] == pytest.approx(0.1)
    assert math.isfinite(movestats.path_stats([[0, 5, 5], [10, 5, 5], [20, 5, 5]])["bow"])


def test_only_the_approach_after_the_last_pause_is_judged():
    """Two straight fixed-tick moves of different lengths 3 s apart (move, wheel, move, click): judged as one path the
    pause gave sd ~470 ms and the chord of both moves a bow of 0.49, so nothing was flagged (r1-verifier V1)."""
    first = playwright_steps((100, 700), (1100, 300), 20, 12.0)
    last = [[t + 3240.0, x, y] for t, x, y in playwright_steps((1100, 300), (600, 300), 20, 12.0)][1:]
    s = movestats.path_stats(first + last)
    probs = movestats.path_problems(s)
    for flag in ("constant interval", "straight", "constant speed"):
        assert any(p.startswith(flag) for p in probs), (flag, s, probs)
    assert s["n"] == 20


def test_abx_click_after_an_earlier_move_and_pause_passes():
    for seed in range(30):
        first = abx_path((50, 50), (640, 400), 640, seed)
        last = [[t + first[-1][0] + 2500.0, x, y] for t, x, y in abx_path((640, 400), (200, 650), 40, seed + 100)][1:]
        assert movestats.path_problems(movestats.path_stats(first + last)) == [], seed
