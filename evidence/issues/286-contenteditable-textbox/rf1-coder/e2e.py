"""Coder rf1 (#286): V1, V2 and --find end to end with the real `abx` CLI, on main and on the branch, against local
pages only, in a throwaway Chrome.

usage: python3 e2e.py <label> <abx project dir> <www dir> <out dir>
Port 9392, fresh temp profile and ABX_HOME; static server 127.0.0.1:8842. Never 9222/9333-9335, never ~/.agent-chrome.
Every command's argv, exit code, stdout and stderr go to <out>/<label>-transcript.txt; the lines that matter to
<out>/<label>-summary.json."""
import functools, http.server, json, os, subprocess, sys, tempfile, threading, time
from pathlib import Path

label, project, www, out = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
PORT, WEB = 9392, 8842
BASE = f"http://127.0.0.1:{WEB}"
run = Path(tempfile.mkdtemp(prefix=f"abx-rf1-286-{label}-"))
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(run / "profile"), ABX_HOME=str(run / "home"),
           ABX_PACE="0", ABX_AGENT="rf1-286")
log = open(out / f"{label}-transcript.txt", "w")
summary = {}


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", project, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    log.write(f"$ abx {' '.join(a)}\nexit {p.returncode}\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n\n")
    log.flush()
    return p


def body(p):
    """The outline lines after `ok` and the `<url> · <title>` header."""
    return [ln for ln in p.stdout.splitlines()[2:]]


h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=www)
h.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), h)
threading.Thread(target=srv.serve_forever, daemon=True).start()
try:
    abx("open", BASE + "/fields.html")
    summary["fields --find 'has text'"] = body(abx("snapshot", "--find", "has text"))
    summary["fields --find 'san jose'"] = body(abx("snapshot", "--find", "san jose"))

    abx("open", BASE + "/rte-long.html")
    summary["rte-long snapshot"] = body(abx("snapshot"))
    summary["rte-long --find 'closed on public'"] = body(abx("snapshot", "--find", "closed on public"))

    abx("open", BASE + "/long.html")
    summary["long snapshot"] = body(abx("snapshot"))
    for w in ("zebra", "walrus", "heron"):
        summary[f"long --find {w}"] = body(abx("snapshot", "--find", w))

    abx("open", BASE + "/edges.html")
    summary["edges --find zebra"] = body(abx("snapshot", "--find", "zebra"))

    abx("open", BASE + "/nested.html")
    s = body(abx("snapshot"))
    summary["nested snapshot"] = s
    first = s[0].rsplit("[", 1)[1].rstrip("]") if s else None
    if first:
        t = abx("type", first, " Q")
        summary[f"nested type {first} ' Q'"] = [t.returncode, (t.stdout + t.stderr).strip().splitlines()[:1]]
        summary["nested snapshot after type"] = body(abx("snapshot"))[:3]
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True)
    srv.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True)
    (out / f"{label}-summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    print(json.dumps(summary, indent=1, ensure_ascii=False))
