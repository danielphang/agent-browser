"""V456-1 reproduction: run stealth-check/t_abx.py --only '' and report whether it refuses or starts a run.
Usage: python only_empty.py <scratch base> <cdp port> <web port>. Sends SIGTERM if Chrome comes up on the CDP port."""
import os
import signal
import socket
import subprocess
import sys
import time

WT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
base, cdp, web = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])


def listening(port):
    for family, host in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
        with socket.socket(family) as s:
            s.settimeout(0.3)
            if s.connect_ex((host, port)) == 0:
                return True
    return False


head = subprocess.run(["git", "-C", WT, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
dirty = subprocess.run(["git", "-C", WT, "diff", "--stat", "HEAD", "--", "stealth-check/t_abx.py"],
                       capture_output=True, text=True).stdout.strip()
print(f"# tree {head}{' + uncommitted t_abx.py change: ' + dirty if dirty else ''}")
print(f"# ABX_IT_BASE={base} ABX_IT_CDP_PORT={cdp} ABX_IT_WEB_PORT={web} "
      f"uv run --project abx python stealth-check/t_abx.py --only ''")
env = dict(os.environ, ABX_IT_BASE=base, ABX_IT_CDP_PORT=str(cdp), ABX_IT_WEB_PORT=str(web))
t0 = time.time()
p = subprocess.Popen(["uv", "run", "--project", "abx", "python", "stealth-check/t_abx.py", "--only", ""], cwd=WT,
                     env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
while p.poll() is None and time.time() - t0 < 30:
    if listening(cdp):
        print(f"CDP port {cdp} listening {time.time() - t0:.1f} s in: the run started Chrome; SIGTERM to uv run")
        p.send_signal(signal.SIGTERM)
        break
    time.sleep(0.1)
else:
    if p.poll() is None:
        print("still running after 30 s with nothing on the CDP port; SIGTERM to uv run")
        p.send_signal(signal.SIGTERM)
rc = p.wait(timeout=60)
print(f"exit={rc} after {time.time() - t0:.1f} s")
print("# harness output:")
for line in p.stdout.read().splitlines():
    print(f"  {line}")
time.sleep(2)
ports = [cdp, *range(web, web + 10)]
print(f"# 2 s after exit, listening on {cdp} or {web}-{web + 9}: {[q for q in ports if listening(q)] or 'none'}")
chromes = subprocess.run(["pgrep", "-f", f"user-data-dir={base}"], capture_output=True, text=True).stdout.split()
print(f"# processes with user-data-dir={base}: {len(chromes)}")
