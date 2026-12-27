"""#171 review r2: a same-document back on an opaque-origin page, through the real CLI, once per abx tree.

Usage: python3 repro_opaque.py <abx project dir> <label> <out.jsonl>
Harness: ../r1-verifier/repro_v.py's prefix (throwaway Chrome on 9346, ABX_PACE=0, stealth-check/server.py on 8786
serving a copy of stealth-check/www). A second server on 8790 serves /sb, a page with a same-page link, sent with
`Content-Security-Policy: sandbox allow-scripts` (an opaque-origin document over http, as user-content hosts send).
Scenarios (2 runs each): the agent clicks a same-page (#below) link, then runs `abx back`; it must print the url=
without the fragment.
  I  control: back.html (normal origin): navigation.currentEntry.key changes.
  O  a data: URL page (opaque origin; currentEntry is null, timeOrigin does not change on a same-document back).
  P  http page with CSP sandbox (opaque origin).
"""
import sys

V = __file__.replace("r2-review/repro_opaque.py", "r1-verifier/repro_v.py")
exec(compile(open(V).read().split("www = RUN")[0], V, "exec"))
SBPORT = 8790
PAGE = (b'<!doctype html><title>Sandboxed</title><p><a href="#below">Same-page link</a></p>'
        b'<p id=below style="margin-top:1200px">Below</p>')


class Sandboxed(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Security-Policy", "sandbox allow-scripts")
        self.end_headers()
        self.wfile.write(PAGE)

    def log_message(self, *a):
        pass


def run(name, i, start):
    o, _ = abx("open", start)
    s, _ = abx("snapshot")
    c, _ = abx("click", ref(s.stdout, "link", "Same-page link"))
    b, secs = abx("back")
    line = url_line(b.stdout) or ""
    emit({"scenario": name, "run": i, "exits": [o.returncode, c.returncode, b.returncode],
          "went_to": url_line(c.stdout),
          "back_url_line": line, "back_prints_want": line.startswith(f"url={start} title=") and b.returncode == 0,
          "want": start, "back_secs": round(secs, 2), "back_stdout": b.stdout, "back_stderr": b.stderr[-300:]})


www = RUN / "www"
shutil.copytree(ROOT / "stealth-check" / "www", www)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(www), str(POSTLOG), str(WEB),
                        str(HDRLOG)])
sb = http.server.ThreadingHTTPServer(("127.0.0.1", SBPORT), Sandboxed)
threading.Thread(target=sb.serve_forever, daemon=True).start()
try:
    time.sleep(1)
    for i in range(1, 3):
        run("I: control, back.html #hash (normal origin)", i, f"{BASE}/back.html?rv2=I{i}")
        run("O: data: URL page #hash (opaque origin)", i,
            f'data:text/html,<title>Data hash {i}</title><p><a href="%23below">Same-page link</a></p>'
            f'<p id=below style="margin-top:1200px">Below</p>')
        run("P: http page with CSP sandbox allow-scripts #hash (opaque origin)", i, f"http://127.0.0.1:{SBPORT}/sb?rv2=P{i}")
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    sb.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    print(f"run dir: {RUN}")
