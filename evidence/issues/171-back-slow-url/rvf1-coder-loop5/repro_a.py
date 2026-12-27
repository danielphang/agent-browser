"""Row A only (the issue's route: slow no-store S, click "Next page", back), N runs on one abx tree.
Runs r3-verifier/repro_r3.py's harness (Chrome on 9346, server on 8786, K server on 8789) up to its scenario loop.
Usage: python3 repro_a.py <abx project dir> <label> <out.jsonl> [N=5]"""
import pathlib
import sys

P = pathlib.Path(__file__).resolve().parents[1] / "r3-verifier" / "repro_r3.py"
g = {"__file__": str(P), "__name__": "repro_a"}
exec(compile(P.read_text().split("try:\n    time.sleep(1)")[0], str(P), "exec"), g)
N = int(sys.argv[4]) if len(sys.argv) > 4 else 5
try:
    g["time"].sleep(1)
    for i in range(1, N + 1):
        s = f"{g['BASE']}/back.html?nostore&ra={i}"
        g["run"]("A: issue route, slow no-store S, Next page sets a cookie", i, s, [("click", "link", "Next page")], s)
finally:
    g["subprocess"].run(["pkill", "-f", f"user-data-dir={g['RUN'] / 'profile'}"], capture_output=True)
    g["srv"].terminate()
    g["ks"].shutdown()
    g["time"].sleep(1)
    g["subprocess"].run(["pkill", "-9", "-f", f"user-data-dir={g['RUN'] / 'profile'}"], capture_output=True)
    print(f"run dir: {g['RUN']}")
