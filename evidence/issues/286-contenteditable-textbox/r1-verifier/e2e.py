"""Verifier r1 (#286): the issue's reproduction end to end with the real `abx` CLI, on main and on the branch, against
local pages only (the branch's stealth-check/www plus this folder's pages/), in a throwaway Chrome.

usage: python3 e2e.py <label> <abx project dir> <www dir> <out dir>
Port 9388, fresh temp profile and ABX_HOME; static server 127.0.0.1:8838. Never 9222/9333-9335, never ~/.agent-chrome.
Every command's argv, exit code, stdout and stderr go to <out>/<label>-transcript.txt."""
import functools, http.server, json, os, re, subprocess, sys, tempfile, threading, time
from pathlib import Path

label, project, www, out = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
PORT, WEB = 9388, 8838
BASE = f"http://127.0.0.1:{WEB}"
run = Path(tempfile.mkdtemp(prefix=f"abx-ver286-{label}-"))
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(run / "profile"), ABX_HOME=str(run / "home"),
           ABX_PACE="0", ABX_AGENT="ver286")
log = open(out / f"{label}-transcript.txt", "w")
summary = {}


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", project, "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120)
    log.write(f"$ abx {' '.join(a)}\nexit {p.returncode}\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n\n")
    log.flush()
    return p


TB = re.compile(r'^\s*- textbox "([^"]*)"(?: = "(.*?)")?(?: \([a-z, ]+\))? \[((?:f\d+)?e\d+)\]$')
ST = re.compile(r'^\s*- StaticText "has text" \[((?:f\d+)?e\d+)\]$')


def textboxes(text):
    return [(m[1], m[2] or "", m[3]) for m in map(TB.match, text.splitlines()) if m]


h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=www)
h.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), h)
threading.Thread(target=srv.serve_forever, daemon=True).start()
try:
    # 1. The issue's reproduction on fields.html: which editor lines the default snapshot has, then type into each.
    abx("open", BASE + "/fields.html")
    s = abx("snapshot").stdout
    old = {(n, r) for n, _, r in textboxes(s)}
    editors = [t for t in textboxes(s) if t[0] in ("", "Rich Text Area")]
    summary["fields_editor_lines_before"] = editors
    st = [m[1] for m in map(ST.match, s.splitlines()) if m]
    summary["fields_statictext_has_text_refs"] = st
    typed = []
    for (name, val, ref), text in zip(editors, (" hello", "hello", "hello")):
        p = abx("type", ref, text)
        typed.append([ref, p.returncode, (p.stdout + p.stderr).strip().splitlines()[:1]])
    if not editors and st:  # main: the only handle on the bare div is its text's ref
        p = abx("type", st[0], " hello")
        typed.append([st[0], p.returncode, (p.stdout + p.stderr).strip().splitlines()[:1]])
    summary["fields_type"] = typed
    s2 = abx("snapshot").stdout
    summary["fields_editor_lines_after"] = [t for t in textboxes(s2) if t[0] in ("", "Rich Text Area")]
    t = abx("text").stdout
    summary["fields_text_has_hello"] = t.count("hello")
    # 2. --clear on the bare div.
    if editors:
        p = abx("type", "--clear", editors[0][2], "new words")
        summary["fields_clear"] = [p.returncode, (p.stdout + p.stderr).strip().splitlines()[:1]]
        summary["fields_after_clear"] = [t for t in textboxes(abx("snapshot").stdout) if t[0] in ("", "Rich Text Area")]

    # 3. Edge cases (branch: each textbox line on edges.html; type into it and read back).
    abx("open", BASE + "/edges.html")
    s = abx("snapshot").stdout
    abx("snapshot", "--all")
    abx("snapshot", "--find", "zebra")
    edge = textboxes(s)
    summary["edges_textbox_lines"] = edge
    res = []
    for name, val, ref in edge:
        p = abx("type", ref, "Q")
        res.append([name, val, ref, p.returncode, (p.stdout + p.stderr).strip().splitlines()[:1]])
    summary["edges_type_Q"] = res
    summary["edges_after"] = textboxes(abx("snapshot").stdout)
    abx("text")

    # 4. A page whose <body> is contenteditable: what the agent can read and type.
    abx("open", BASE + "/bodyce.html")
    s = abx("snapshot").stdout
    summary["bodyce_snapshot"] = s.splitlines()
    abx("snapshot", "--find", "walrus")
    summary["bodyce_text_has_walrus"] = "walrus" in abx("text").stdout
    bt = textboxes(s)
    if bt:
        p = abx("type", bt[0][2], " Q")
        summary["bodyce_type"] = [bt[0][2], p.returncode, (p.stdout + p.stderr).strip().splitlines()[:1]]
        summary["bodyce_after"] = abx("snapshot").stdout.splitlines()

    # 5. designMode iframe.
    abx("open", BASE + "/designmode.html")
    s = abx("snapshot").stdout
    summary["designmode_snapshot"] = s.splitlines()
    bt = textboxes(s)
    if bt:
        p = abx("type", bt[0][2], " Q")
        summary["designmode_type"] = [bt[0][2], p.returncode, (p.stdout + p.stderr).strip().splitlines()[:1]]
        summary["designmode_after"] = abx("snapshot").stdout.splitlines()
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True)
    srv.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True)
    (out / f"{label}-summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))
    print(json.dumps(summary, indent=1, ensure_ascii=False))
