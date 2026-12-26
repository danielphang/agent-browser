"""Verifier r2 (#286): a role=textbox contenteditable holding a long reply (Gmail-compose shape), then a Send button.
Same harness as e2e.py (port 9394, web 8844, throwaway profile). usage: python3 e2e_rolebox.py <label> <abx project> <www> <out>"""
import functools, http.server, json, os, subprocess, sys, tempfile, threading, time
from pathlib import Path
label, project, www, out = sys.argv[1], sys.argv[2], sys.argv[3], Path(sys.argv[4])
PORT, WEB = 9398, 8848
run = Path(tempfile.mkdtemp(prefix=f"abx-r3v-286b-{label}-"))
ENV = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(run / "profile"), ABX_HOME=str(run / "home"), ABX_PACE="0",
           ABX_AGENT="r3v-286b")
log = open(out / f"{label}-rolebox-transcript.txt", "w")
def abx(*a):
    p = subprocess.run(["uv", "run", "--project", project, "abx", *a], env=ENV, capture_output=True, text=True, timeout=120)
    log.write(f"$ abx {' '.join(a)}\nexit {p.returncode}\n--- stdout\n{p.stdout}--- stderr\n{p.stderr}\n\n"); log.flush()
    return p
h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=www); h.log_message = lambda *a: None
srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), h); threading.Thread(target=srv.serve_forever, daemon=True).start()
summary = {}
try:
    abx("open", f"http://127.0.0.1:{WEB}/bigrolebox.html")
    p = abx("snapshot"); s = p.stdout.splitlines()[2:]
    summary = {"lines": len(s), "chars": len(p.stdout), "lists Send": any('button "Send"' in ln for ln in s),
               "first 3": s[:3], "last 2": s[-2:]}
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True); srv.shutdown(); time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={run / 'profile'}"], capture_output=True)
    (out / f"{label}-rolebox-summary.json").write_text(json.dumps(summary, indent=1)); print(json.dumps(summary, indent=1))
