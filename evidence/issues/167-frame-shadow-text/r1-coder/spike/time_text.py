"""#167 cost: wall time of `abx text` (whole command, uv start included), main's code vs the branch, alternating, on the
page the agent's tab shows. Usage: time_text.py <main project dir> <branch project dir> <runs>"""
import statistics, subprocess, sys, time

main, branch, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
t = {"main": [], "branch": []}
for _ in range(n):
    for name, proj in (("main", main), ("branch", branch)):
        t0 = time.monotonic()
        p = subprocess.run(["uv", "run", "--project", proj, "abx", "text"], capture_output=True, text=True)
        t[name].append(time.monotonic() - t0)
        assert p.returncode == 0, p.stdout + p.stderr
        t[name + "_chars"] = len(p.stdout)
for name in ("main", "branch"):
    print(f"{name:6} median {statistics.median(t[name]):.3f}s  min {min(t[name]):.3f}s  max {max(t[name]):.3f}s  "
          f"output {t[name + '_chars']} chars  runs {n}")
