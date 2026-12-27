"""rvf1-verifier-loop5, #171: run the abx CLI with Run.settle wrapped so each call's return value (the note it printed,
or None) and its time since the start goes to stderr. stdout is abx's own output, unchanged.
Usage: uv run --project <tree> python settle_trace.py <abx args...>"""
import sys
import time

from abx import cli

T0 = time.monotonic()
orig = cli.Run.settle


async def traced(self, *a, **k):
    r = await orig(self, *a, **k)
    print(f"TRACE settle returned {r!r} at {time.monotonic() - T0:.2f}s", file=sys.stderr, flush=True)
    return r

cli.Run.settle = traced
sys.exit(cli.main(sys.argv[1:]))
