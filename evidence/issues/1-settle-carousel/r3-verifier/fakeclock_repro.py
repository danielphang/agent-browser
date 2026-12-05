#!/usr/bin/env python3
"""Verifier r3 (#1): replay same-length, never-repeating text (a tenths countdown, a random counter) against
Tab.settle on a fake clock, for the abx package on sys.path (pick branch or base with --project).
The fake page returns [href, text-signature, readyState] where the signature is what TEXT_SIG_JS would give
(branch) or the text length (base): both impls see the same text sequence.
usage: uv run --project <abx project> python <this> <label>"""
import asyncio, random, sys, types, zlib
from abx import page

def sig(text):
    return f"{len(text)}:{zlib.crc32(text.encode())}" if hasattr(page, "TEXT_SIG_JS") else len(text)

def run(text_at, max_s=20.0):
    now = [0.0]
    async def sleep(s): now[0] += s + 0.01  # 10 ms per poll for the CDP round trip
    async def read(expr, default, wait=5.0): return ["http://x/", sig(text_at(now[0])), "complete"]
    page.asyncio = types.SimpleNamespace(sleep=sleep)
    page.time = types.SimpleNamespace(monotonic=lambda: now[0])
    tab = page.Tab(None, "T", "S"); tab.read = read
    return asyncio.run(tab.settle(max_s)), round(now[0], 2)

rng = random.Random(1)
vals = [300 + rng.randrange(600) for _ in range(1000)]
cases = {
    "tenths countdown 04:59.9 (100 ms)": lambda t: f"Ends in {2999 - int(t / 0.1):05d}",
    "random 3-digit counter every 500 ms": lambda t: f"{vals[int(t / 0.5)]} people are looking",
    "HH:MM:SS countdown every 1 s": lambda t: f"Offer ends in {8025 - int(t):06d}",
    "static text": lambda t: "Static",
}
for name, f in cases.items():
    print(sys.argv[1], name, "-> settled=%s at %.2f s" % run(f))
