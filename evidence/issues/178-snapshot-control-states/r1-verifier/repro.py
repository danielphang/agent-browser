"""Main-vs-branch run of the #178 reproduction through the real abx CLI, both versions against the SAME throwaway
Chrome tab, so any output difference comes from format_snapshot alone.

usage (from the worktree root): uv run --project abx python <this> <main tree> <www dir> <out dir>
- Throwaway Chrome launched by the branch's `abx open` on port 9338, fresh profile and ABX_HOME in a temp dir,
  ABX_PACE=0. Never 9222/9333-9335, never ~/.agent-chrome. Local static server on 127.0.0.1:8793 for <www dir>.
- roles.html: snapshot (branch, main), snapshot --find 2:30 (both), click the closed "More filters" summary with the branch, snapshot (branch, main).
- Every other local page except jsdialog.html (its alert blocks commands): open with the branch, snapshot with both.
- Writes transcript.txt (argv, exit, stdout, stderr of every command) and diff.txt (per page: identical or the diff)."""
import difflib, functools, http.server, os, re, signal, subprocess, sys, tempfile, threading
from pathlib import Path

MAIN, WWW, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
BRANCH = Path.cwd()
PORT, WEB = 9338, 8793
assert PORT not in {9222, 9333, 9334, 9335}
OUT.mkdir(parents=True, exist_ok=True)
tmp = Path(tempfile.mkdtemp(prefix="abx-178-v-"))
env = {k: v for k, v in os.environ.items() if not k.startswith("ABX_")}
env.update(ABX_PORT=str(PORT), ABX_PROFILE=str(tmp / "profile"), ABX_HOME=str(tmp / "home"), ABX_PACE="0",
           ABX_AGENT="v178")
(tmp / "profile").mkdir(); (tmp / "home").mkdir()
log = open(OUT / "transcript.txt", "w")


def abx(tree, *argv):
    cmd = ["uv", "run", "--project", str(tree / "abx"), "abx", *argv]
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=120)
    log.write(f"$ [{'branch' if tree == BRANCH else 'main'}] abx {' '.join(argv)}\nexit={r.returncode}\n{r.stdout}"
              f"{'stderr: ' + r.stderr if r.stderr else ''}\n")
    log.flush()
    return r


h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(WWW))
h.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), h)
threading.Thread(target=srv.serve_forever, daemon=True).start()
diff = open(OUT / "diff.txt", "w")


def compare(label, *extra):
    b, m = abx(BRANCH, "snapshot", *extra), abx(MAIN, "snapshot", *extra)
    d = list(difflib.unified_diff(m.stdout.splitlines(), b.stdout.splitlines(), "main", "branch", n=0, lineterm=""))
    diff.write(f"== {label}: exit main={m.returncode} branch={b.returncode}; {len(m.stdout.splitlines())} -> "
               f"{len(b.stdout.splitlines())} lines" + ("" if d else " (identical)") + "\n")
    diff.writelines(f"   {ln}\n" for ln in d[2:])
    diff.flush()
    return b, m


try:
    abx(BRANCH, "open", f"http://127.0.0.1:{WEB}/roles.html")
    b, m = compare("roles.html before click")
    compare("roles.html snapshot --find '2:30'", "--find", "2:30")
    ref = re.search(r'- DisclosureTriangle "More filters".*\[(e\d+)\]', b.stdout)
    abx(BRANCH, "click", ref.group(1) if ref else "e0")
    compare("roles.html after click on More filters (branch abx click)")
    for p in sorted(WWW.glob("*.html")):
        if p.name in ("roles.html", "jsdialog.html"):
            continue
        abx(BRANCH, "open", f"http://127.0.0.1:{WEB}/{p.name}")
        compare(p.name)
finally:
    srv.shutdown()
    out = subprocess.run(["pgrep", "-f", str(tmp / "profile")], capture_output=True, text=True).stdout.split()
    for pid in out:
        os.kill(int(pid), signal.SIGTERM)
    log.write(f"# killed Chrome pids {out} (matched by throwaway profile path {tmp / 'profile'})\n")
