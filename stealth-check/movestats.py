"""Pointer-path statistics for the probe's per-click move log (issue #71; TELLS C9 timing, C2 `beh.pointer.linear`).

Input: the moves between the previous mouseup and a mousedown, as [t_ms, x, y] (probe.js `clicks[i].path`). A command
may move the pointer more than once before it clicks (e.g. into a scroll area, wheel, then to the target); only the
approach to the click, the moves after the last pause over GAP_MS, is judged, so the pause neither inflates the
interval sd nor turns two straight moves into one bowed chord.

Playwright `mouse.move(x, y, steps=n)` sends n evenly spaced moves on a straight line with no delay between them: a
burst (intervals ~0-2 ms), constant step length, no bow. abx (`human.mouse_path`) sends 8-16 ms jittered intervals
along an eased, bowed Bezier. Pure; ms and CSS px.
"""
import math
import statistics

MIN_MOVES = 10              # TELLS C2: 10-40 moves before a click
MEDIAN_MS = (6.0, 25.0)     # abx schedules 8-16 ms; a burst is ~1 ms, a slow fixed tick is >= 30 ms
MIN_SD_MS = 1.0             # `sample_interval_sd_ms`: a fixed tick has sd ~0; abx's U(8, 16) has ~2.3
BURST_MS, MAX_BURST = 4.0, 0.2  # fraction of intervals under 4 ms; abx only catches up after a stalled send
MIN_CHORD_PX = 40           # shorter moves are too short to judge their shape
MIN_BOW = 0.01              # max distance from the start-end chord / chord; abx's Bezier bows >= 0.026
MIN_STEP_CV = 0.2           # sd / mean of step lengths: eased velocity (abx ~0.5) vs constant speed (0)
GAP_MS = 100.0              # a pause this long ends a movement; abx's in-move gaps were <= 28 ms (r1-verifier/path-audit.txt)


def approach(pts):
    """The moves after the last pause longer than GAP_MS: the movement that ends at the click."""
    cut = max((i for i in range(1, len(pts)) if pts[i][0] - pts[i - 1][0] > GAP_MS), default=0)
    return pts[cut:]


def path_stats(pts):
    pts = approach(pts)
    ts = [p[0] for p in pts]
    xy = [(p[1], p[2]) for p in pts]
    dts = [b - a for a, b in zip(ts, ts[1:])]
    steps = [math.dist(a, b) for a, b in zip(xy, xy[1:])]
    chord = math.dist(xy[0], xy[-1]) if xy else 0.0
    bow = 0.0
    if chord > 0:
        (ax, ay), (bx, by) = xy[0], xy[-1]
        bow = max(abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) for x, y in xy) / chord / chord
    mean_step = statistics.mean(steps) if steps else 0.0
    return {"n": len(pts),
            "med_ms": statistics.median(dts) if dts else None,
            "sd_ms": statistics.pstdev(dts) if dts else None,
            "burst": sum(d < BURST_MS for d in dts) / len(dts) if dts else None,
            "chord": chord, "bow": bow,
            "step_cv": statistics.pstdev(steps) / mean_step if mean_step else 0.0}


def timing_problems(s):
    if s["n"] < MIN_MOVES:
        return [f"too few moves: {s['n']} < {MIN_MOVES}"]
    out = []
    if s["burst"] > MAX_BURST:
        out.append(f"burst: {s['burst']:.0%} of intervals < {BURST_MS} ms")
    if not MEDIAN_MS[0] <= s["med_ms"] <= MEDIAN_MS[1]:
        out.append(f"median interval {s['med_ms']:.1f} ms outside {MEDIAN_MS}")
    if s["sd_ms"] < MIN_SD_MS:
        out.append(f"constant interval: sd {s['sd_ms']:.2f} ms < {MIN_SD_MS}")
    return out


def shape_problems(s):
    if s["n"] < MIN_MOVES or s["chord"] < MIN_CHORD_PX:
        return []
    out = []
    if s["bow"] < MIN_BOW:
        out.append(f"straight: bow {s['bow']:.4f} < {MIN_BOW}")
    if s["step_cv"] < MIN_STEP_CV:
        out.append(f"constant speed: step cv {s['step_cv']:.3f} < {MIN_STEP_CV}")
    return out


def path_problems(s):
    return timing_problems(s) + shape_problems(s)
