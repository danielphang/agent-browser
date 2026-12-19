"""#283 repro: `abx type <Date ref> "01/15/2028" --clear` on stealth-check/www/dates.html, N fresh loads.
usage: repro.py <worktree> <runs>   (throwaway Chrome on 9346, local server on 8791)"""
import os, re, subprocess, sys, tempfile, time
from pathlib import Path

WT, N = Path(sys.argv[1]), int(sys.argv[2])
RUN = Path(tempfile.mkdtemp(prefix="abx283-"))
ENV = dict(os.environ, ABX_PORT="9346", ABX_PROFILE=str(RUN / "profile"), ABX_HOME=str(RUN / "home"), ABX_PACE="0",
           ABX_AGENT="r283")
srv = subprocess.Popen([sys.executable, str(WT / "stealth-check/server.py"), str(WT / "stealth-check/www"),
                        str(RUN / "log.jsonl"), "8791"])


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", str(WT / "abx"), "abx", *a], env=ENV, capture_output=True,
                       text=True, cwd=WT)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}]\n{p.stdout}{p.stderr}", flush=True)
    return p


def line(out, role, name):
    return next((l.strip() for l in out.splitlines() if l.strip().startswith(f'- {role} "{name}"')), None)


try:
    time.sleep(0.5)
    print("git:", subprocess.run(["git", "-C", str(WT), "log", "--oneline", "-1"], capture_output=True,
                                 text=True).stdout)
    results = []
    for want in ["09:30 PM", "11:45 AM", "03:20 PM", "10:10 PM", "06:55 AM"][:N]:
        abx("open", "http://127.0.0.1:8791/dates.html")
        s = abx("snapshot", "--all")
        ref = re.search(r"\[(e\d+)\]", line(s.stdout, "InputTime", "Tee time") or "")
        t = abx("type", ref[1] if ref else "e0", want, "--clear")
        a = abx("snapshot", "--all")
        results.append((want, t.returncode, t.stdout.strip(), line(a.stdout, "InputTime", "Tee time"),
                        [line(a.stdout, "spinbutton", f"{k} {k}") for k in ("Hours", "Minutes", "AM/PM")]))
    print("RESULTS")
    for r in results:
        print(r)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"])
    srv.terminate()
