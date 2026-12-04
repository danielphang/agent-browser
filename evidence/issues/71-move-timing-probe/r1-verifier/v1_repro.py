"""V1 repro: a straight, constant-speed, fixed-tick driver passes the gate once its log spans two moves with a pause."""
import sys
sys.path.insert(0, "/Users/dphang/dev/agent-browser-wt/issue-71/stealth-check")
import movestats
def straight(t0, a, b, n, dt):
    return [[t0 + i * dt, a[0] + (b[0]-a[0]) * i / n, a[1] + (b[1]-a[1]) * i / n] for i in range(n + 1)]
seg2 = straight(0, (600, 300), (100, 300), 20, 12.0)          # the approach to the click alone
print("approach alone:", movestats.path_problems(movestats.path_stats(seg2)))
two = straight(0, (100, 100), (600, 300), 20, 12.0) + straight(12.0*20 + 3000, (600, 300), (100, 300), 20, 12.0)[1:]
s = movestats.path_stats(two)
print("two straight fixed-tick segments + 3 s pause:", s)
print("problems:", movestats.path_problems(s))
# Second segment of a different length (Playwright steps=20 for both moves): step lengths differ between segments.
two = straight(0, (100, 700), (1100, 300), 20, 12.0) + straight(12.0*20 + 3000, (1100, 300), (600, 300), 20, 12.0)[1:]
s = movestats.path_stats(two)
print("two straight fixed-tick segments of different length + 3 s pause:", s)
print("problems:", movestats.path_problems(s))
