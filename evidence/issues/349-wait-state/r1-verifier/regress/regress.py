"""Verifier r1 (#349): the existing wait modes (--text, --url, --gone, a --text timeout) on waitstate.html, main abx vs
branch abx, 3 fresh loads each. usage: regress.py <scratch dir> <branch abx project> <main abx project>"""
import os, subprocess, sys, time
S, B, M = sys.argv[1:4]
for side, proj, home in (("branch", B, f"{S}/home"), ("main", M, f"{S}/home-main")):
    env = dict(os.environ, ABX_PORT="9345", ABX_PROFILE=f"{S}/profile", ABX_HOME=home, ABX_PACE="0", ABX_AGENT="v349")
    for i in range(1, 4):
        for a in (["open", f"http://127.0.0.1:8790/waitstate.html?tag=r{side}{i}"], ["wait", "--text", "continue enabled"],
                  ["wait", "--url", "waitstate"], ["wait", "--gone", "zzz absent"],
                  ["wait", "--text", "never there", "--timeout", "2"]):
            t0 = time.time()
            p = subprocess.run(["uv", "run", "--project", proj, "abx", *a], env=env, capture_output=True, text=True)
            line = (p.stdout or p.stderr).strip().splitlines()
            print(f"{side}\t{' '.join(a)}\t[exit {p.returncode}]\t{time.time() - t0:.2f}s\t{line[0] if line else ''}",
                  flush=True)
