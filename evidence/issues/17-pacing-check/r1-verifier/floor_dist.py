import random, statistics, math
from abx import pace
rng = random.Random(17)
for kind in ("act", "open"):
    for mult in (1.0, 2.0, 4.0):
        xs = [pace.sample_gap(kind, mult, rng) for _ in range(200_000)]
        raw_lt = sum(x == pace.FLOOR_S * mult for x in xs) / len(xs)
        print(f"kind={kind} mult={mult} min={min(xs):.4f} (floor*mult={pace.FLOOR_S*mult}) median={statistics.median(xs):.3f} "
              f"cv={statistics.pstdev(xs)/statistics.mean(xs):.3f} share_at_floor={raw_lt:.4%} "
              f"analytic_P(LN<1)={0.5*(1+math.erf(math.log(1/(5.0 if kind=='open' else 2.5))/0.4/math.sqrt(2))):.4%}")
