"""#456 rvf1 verifier: a full t_abx.py run with a real Chrome, through `uv run`, in its own process group. Once its
Chrome listens on the CDP port, send SIGTERM to the whole group, then again <gap> s later (inside the cleanup).
usage: group_double_term.py <worktree> <harness t_abx.py> <scratch base> <out dir> <cdp port> <web port> <gap s>"""
import os, signal, socket, subprocess, sys, time

wt, harness, base, out = sys.argv[1:5]
cdp, web, gap = int(sys.argv[5]), int(sys.argv[6]), float(sys.argv[7])


def listening(p):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", p)) == 0


ports = [cdp, *range(web, web + 10)]
print("listening before start:", [p for p in ports if listening(p)] or "none", flush=True)
env = dict(os.environ, ABX_IT_BASE=base, ABX_IT_CDP_PORT=str(cdp), ABX_IT_WEB_PORT=str(web))
cmd = ["uv", "run", "--project", "abx", "python", harness, "--out", out]
print("$", " ".join(cmd), f"(cwd {wt}, ABX_IT_CDP_PORT={cdp} ABX_IT_WEB_PORT={web} ABX_IT_BASE={base})", flush=True)
t0 = time.time()
p = subprocess.Popen(cmd, cwd=wt, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                     start_new_session=True)
while not listening(cdp) and time.time() - t0 < 60:
    time.sleep(0.1)
time.sleep(1)
print(f"CDP {cdp} listening {time.time() - t0:.1f} s in: {listening(cdp)}; listening: {[q for q in ports if listening(q)]}",
      flush=True)
pg = os.getpgid(p.pid)
os.killpg(pg, signal.SIGTERM)
print(f"SIGTERM 1 to process group {pg}", flush=True)
time.sleep(gap)
try:
    os.killpg(pg, signal.SIGTERM)
    print(f"SIGTERM 2 to process group {pg}, {gap} s later", flush=True)
except (ProcessLookupError, PermissionError) as e:  # seen on main: EPERM after its harness exited at the first signal
    print(f"SIGTERM 2 not sent ({e!r}): group {pg} already gone after {gap} s", flush=True)
output = p.communicate(timeout=60)[0]
print(f"uv run exit={p.returncode} after {time.time() - t0:.1f} s", flush=True)
time.sleep(2)
print("listening 2 s after exit:", [q for q in ports if listening(q)] or "none")
left = subprocess.run(["pgrep", "-fl", base], capture_output=True, text=True).stdout.strip()
print("processes with the scratch folder after:", left or "none")
print("--out files:", sorted(os.listdir(out)) if os.path.isdir(out) else "none")
print("harness output, last 6 lines:")
print("\n".join("  " + l for l in output.splitlines()[-6:]))
