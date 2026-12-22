"""Prints the CDP calls `abx wait --text` sends to the fake Chrome of abx/tests/test_frames.py, for the abx package of
the root this runs under. Usage: uv run --project <root>/abx python <this> <root>."""
import asyncio
import sys
from pathlib import Path

root = Path(sys.argv[1])
sys.path.insert(0, str(root / "abx" / "tests"))
import test_frames as tf  # noqa: E402
from abx import cli  # noqa: E402

print("abx from", cli.__file__)
for argv in (["wait", "--text", "Top button"], ["wait", "--text", "cross frame text", "--timeout", "3"],
             ["wait", "--text", "nowhere", "--timeout", "0.5"]):
    fake = tf.FakeChrome()
    fake.texts = dict(tf.TEXTS)
    run = tf.run_with(Path(sys.argv[2]), argv, fake)
    try:
        asyncio.run(run.cmd_wait())
        code = 0
    except cli.Fail as e:
        code = f"1 {e}"
    calls = [(s, m, p.get("expression", "")[:40] if m == "Runtime.evaluate" else p.get("frameId", ""))
             for s, m, p in fake.sent]
    print(" ".join(argv), "->", code, f"({len(calls)} calls)")
    for c in calls[:40]:
        print("   ", c)
