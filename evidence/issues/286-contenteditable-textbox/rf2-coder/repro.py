"""Coder rf2 (#286, R2V1): the real `abx` CLI on long fields. A textarea (bigtextarea.html) and a role=textbox editor
(bigrolebox.html) holding long text, then the form's buttons; the role-less editors V1 was about (rte-long.html,
long.html), and --find into them.

usage: python3 repro.py <label> <abx project dir> <pages dir> <out dir>
Port 9396, fresh temp profile and ABX_HOME; static server 127.0.0.1:8846. Never 9222/9333-9335, never ~/.agent-chrome.
Every command's argv, exit code, stdout and stderr go to <out>/<label>-transcript.txt; the lines that matter to
<out>/<label>-summary.json."""
import functools, http.server, json, os, subprocess, sys, tempfile, threading, time
from pathlib import Path

label, project, www, out = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
PORT, WEB = 9396, 8846
run = Path(tempfile.mkdtemp(prefix=f"abx-rf2-286-{label}-"))
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(run / "profile"), ABX_HOME=str(run / "home"),
           ABX_PACE="0", ABX_AGENT="rf2-286")
log = open(out / f"{label}-transcript.txt", "w")


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", project, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    log.write(f"$ abx {' '.join(a)}\nexit {p.returncode}\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n\n")
    log.flush()
    return p


h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=www)
h.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), h)
threading.Thread(target=srv.serve_forever, daemon=True).start()
summary = {}
try:
    for page, after in (("bigtextarea.html", ('button "Publish changes"', 'link "Cancel"', 'textbox "Summary"')),
                        ("bigrolebox.html", ('button "Send"',))):
        abx("open", f"http://127.0.0.1:{WEB}/{page}")
        p = abx("snapshot")
        s = p.stdout.splitlines()[1:]
        summary[page] = {"lines": len(s), "chars": len(p.stdout), "truncated": any("truncated" in ln for ln in s),
                         **{f"lists {a}": any(a in ln for ln in s) for a in after}, "head": s[:4]}
    abx("open", f"http://127.0.0.1:{WEB}/long.html")
    summary["long.html snapshot"] = abx("snapshot").stdout.splitlines()[1:]
    for w in ("zebra", "walrus", "heron", "otter"):
        summary[f"long.html --find {w}"] = abx("snapshot", "--find", w).stdout.splitlines()[1:]
    abx("open", f"http://127.0.0.1:{WEB}/rte-long.html")
    summary["rte-long.html snapshot"] = abx("snapshot").stdout.splitlines()[1:]
    summary["rte-long.html --find 'closed on public'"] = abx("snapshot", "--find",
                                                              "closed on public").stdout.splitlines()[1:]
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True)
    srv.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True)
    (out / f"{label}-summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))
