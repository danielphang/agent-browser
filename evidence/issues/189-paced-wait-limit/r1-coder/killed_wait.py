"""#189 killed-wait reproduction on a fake clock. The user cap is {"*": {"1h": 1}} (the SKILL.md shape), one act has
run, and the agent tries its next act on the site every 600 s: its tool kills a command at 600 s (Claude Code's
foreground cap), and when abx refuses at once it does other work for 600 s. The Pacer gets the CLI's default limit
when the code under test has one (pace.MAX_WAIT_S), else none, as cli.Run would build it.

Usage: python killed_wait.py <dir holding the abx package>   (main's abx/ or the branch's abx/)"""
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from abx import pace  # noqa: E402

TIMEOUT, T0 = 600.0, 1_800_000_000.0


class Killed(Exception):
    pass


class Clock:
    def __init__(self):
        self.t, self.asked = T0, []

    def clock(self):
        return self.t

    def sleep(self, s):
        self.asked.append(s)
        if s > TIMEOUT:
            self.t += TIMEOUT
            raise Killed
        self.t += s


def main():
    print(f"pace.py: {Path(pace.__file__).resolve()}")
    limit = getattr(pace, "MAX_WAIT_S", None)
    print(f"limit (pace.MAX_WAIT_S): {limit}")
    c = Clock()
    path = Path(tempfile.mkdtemp()) / "pacing.json"
    p = pace.Pacer(path, clock=c.clock, sleep=c.sleep, rng=random.Random(0), env={},
                   **({"max_wait": limit} if limit else {}))
    with p._state() as st:
        st["caps"] = {"*": {"1h": 1}}
    p.before("example.com")
    p.after("act", "example.com")
    print("t=+0s first act ran")
    for attempt in range(1, 9):
        start = c.t
        try:
            waited = p.before("example.com")
            p.after("act", "example.com")
            outcome = f"ACTED after waiting {waited:.0f}s"
        except Killed:
            outcome = f"killed at +600s while waiting {c.asked[-1]:.0f}s"
        except getattr(pace, "TooLong", Killed) as e:
            outcome = f"refused at once: {e}"
            c.t += TIMEOUT
        hist = [round(x - T0) for x in p._state().__enter__()["hist"]["example.com"]]
        print(f"attempt {attempt} t=+{start - T0:.0f}s: {outcome}; hist={hist}")
        if outcome.startswith("ACTED"):
            break
    else:
        print("never acted in 8 attempts")


main()
