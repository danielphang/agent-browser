"""Verifier r2 (#349): regress.py showed one branch `wait --text "continue enabled"` of 5.07 s against 4.13 to 4.18 s
on main. Is that the wait or the page? Measures, on fresh loads of waitstate.html with main and branch alternating, the
wait's end against the page's own logged change (`continue enabled at <ms>`), and its start against the page's load.
usage: text-latency.py <scratch dir> <branch abx project> <main abx project> <rounds>"""
import json, os, re, subprocess, sys, time
S, B, M, N = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
for i in range(N):
    for side, proj, home in ((("branch", B, f"{S}/home"), ("main", M, f"{S}/home-main")) if i % 2 == 0 else
                             (("main", M, f"{S}/home-main"), ("branch", B, f"{S}/home"))):
        env = dict(os.environ, ABX_PORT="9345", ABX_PROFILE=f"{S}/profile", ABX_HOME=home, ABX_PACE="0", ABX_AGENT="v349")

        def abx(*a):
            t0 = time.time()
            p = subprocess.run(["uv", "run", "--project", proj, "abx", *a], env=env, capture_output=True, text=True)
            return p, t0, time.time()
        o, _, _ = abx("open", f"http://127.0.0.1:8790/waitstate.html?tag=lat{side}{i}")
        w, t0, t1 = abx("wait", "--text", "continue enabled")
        txt, _, _ = abx("text")
        m = re.search(r"continue enabled at (\d+)", txt.stdout)
        at = int(m[1]) if m else None
        print(json.dumps({"round": i, "side": side, "open": o.returncode, "wait": w.returncode,
                          "wait_s": round(t1 - t0, 2), "start_ms_before_change": at and round(at - t0 * 1000),
                          "end_ms_after_change": at and round(t1 * 1000 - at)}), flush=True)
