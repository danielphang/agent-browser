"""#171 verifier r2: `abx back` through the real CLI on local pages, once per abx tree (main, branch).

Usage: python3 repro_r2.py <abx project dir> <label> <out.jsonl>
Harness: ../r1-verifier/repro_v.py's prefix (throwaway Chrome on 9346, ABX_PACE=0, this worktree's
stealth-check/server.py on 8786 serving a copy of stealth-check/www plus the www-extra pages of r1-verifier and
rf1-coder, every GET logged; one JSON line per run, transcript next to OUT). A second server on 8789 serves K.
Scenarios (3 runs each unless noted):
  F  V1 as shipped: back.html?nostore (2 s, no-store), open backframe.html (its cross-site iframe's beforeunload
     holds 1.5 s), back must print url=S, S fetched twice.
  D  V1 as r1 found it, 3 s: bunextfr.html?bu=3000 instead of backframe.html.
  A  the issue's route: back.html?nostore, click "Next page" (sets a cookie), back prints url=S, S fetched twice.
  G  "Leave site?" dismissed: Chrome drops the back; back prints the dialog line and url=leaveguard.html.
  H  same document, entry pushed with the same URL (samepush.html): back prints url=samepush.html.
  I  same document, #hash: back prints url=back.html.
  J  back/forward cache: back.html, "Next page, no cookie", back prints url=back.html.
  K  (fix-wave edge) the previous entry now answers 204: Chrome never commits the back and the tab stays on the page
     being left; back must print that page's url= and not wait out the 10 s bound.
  L  (fix-wave edge) back from an opaque-origin page (data: URL; navigation.currentEntry is null there).
  M  (fix-wave bound, 1 run) bunextfr.html?bu=12000: the iframe's beforeunload holds 12 s, past the 10 s wait.
"""
import sys

V = __file__.replace("r2-verifier/repro_r2.py", "r1-verifier/repro_v.py")
exec(compile(open(V).read().split("www = RUN")[0], V, "exec"))
HERE = pathlib.Path(__file__).resolve().parent
KPORT = 8789
K_HITS = []


class Once200Then204(http.server.BaseHTTPRequestHandler):
    """First GET of a path: a no-store page with a link to a page that sets a cookie. Every later GET: 204."""

    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.send_error(404)
        K_HITS.append(self.path)
        if K_HITS.count(self.path) > 1:
            self.send_response(204)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(f'<!doctype html><title>K first</title><a href="{BASE}/back.html?next">Next page</a>'.encode())

    def log_message(self, *a):
        pass


def run(name, i, start, steps, want, then=(), count=None):
    o, _ = abx("open", start)
    exits = [o.returncode]
    for step in steps:
        if step[0] == "open":
            p, _ = abx("open", step[1])
        else:
            s, _ = abx("snapshot")
            p, _ = abx("click", ref(s.stdout, step[1], step[2]))
        exits.append(p.returncode)
    b, secs = abx("back")
    exits.append(b.returncode)
    line = url_line(b.stdout) or ""
    t, _ = abx("snapshot")
    emit({"scenario": name, "run": i, "exits": exits, "back_url_line": line,
          "back_prints_want": line.startswith(f"url={want} title=") and b.returncode == 0, "want": want,
          "back_secs": round(secs, 2), "server_gets_of_start": count() if count else gets(start[len(BASE):]),
          "snapshot_after_back_head": t.stdout.strip().splitlines()[:1], "back_stdout": b.stdout})
    if then:
        abx(*then)


www = RUN / "www"
shutil.copytree(ROOT / "stealth-check" / "www", www)
for d in (HERE.parent / "r1-verifier" / "www-extra", HERE.parent / "rf1-coder" / "www-extra"):
    for extra in d.glob("*"):
        shutil.copy(extra, www)
srv = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"), str(www), str(POSTLOG), str(WEB),
                        str(HDRLOG)])
ks = http.server.ThreadingHTTPServer(("127.0.0.1", KPORT), Once200Then204)
threading.Thread(target=ks.serve_forever, daemon=True).start()
try:
    time.sleep(1)
    for i in range(1, 4):
        s = f"{BASE}/back.html?nostore&r2=F{i}"
        run("F: V1 as shipped, backframe.html (iframe beforeunload 1.5 s), slow no-store S", i, s,
            [("open", f"{BASE}/backframe.html")], s)
        s = f"{BASE}/back.html?nostore&r2=D{i}"
        run("D: V1 as r1 found it, bunextfr.html?bu=3000, slow no-store S", i, s,
            [("open", f"{BASE}/bunextfr.html?bu=3000&r2={i}")], s)
        s = f"{BASE}/back.html?nostore&r2=A{i}"
        run("A: issue route, slow no-store S, Next page sets a cookie", i, s, [("click", "link", "Next page")], s)
        run('G: "Leave site?" dismissed, Chrome drops the back', i, f"{BASE}/back.html?r2=G{i}",
            [("open", f"{BASE}/leaveguard.html?r2={i}"), ("click", "button", "Arm")], f"{BASE}/leaveguard.html?r2={i}",
            then=("open", f"{BASE}/back.html?r2=G{i}left", "--dialog", "accept"))
        run("H: same document, entry pushed with the same URL", i, f"{BASE}/back.html?r2=H{i}",
            [("open", f"{BASE}/samepush.html?r2={i}"), ("click", "button", "Add entry")], f"{BASE}/samepush.html?r2={i}")
        s = f"{BASE}/back.html?r2=I{i}"
        run("I: same document, #hash", i, s, [("click", "link", "Same-page link")], s)
        s = f"{BASE}/back.html?r2=J{i}"
        run("J: back/forward cache, fast page", i, s, [("click", "link", "Next page, no cookie")], s)
        k = f"http://127.0.0.1:{KPORT}/k?r2={i}"
        run("K: previous entry now answers 204 (back never commits; tab stays on the page left)", i, k,
            [("click", "link", "Next page")], f"{BASE}/back.html?next", count=lambda k=k: K_HITS.count(k[len(f'http://127.0.0.1:{KPORT}'):]))
        s = f"{BASE}/back.html?r2=L{i}"
        run("L: back from an opaque-origin page (data: URL)", i, s,
            [("open", f"data:text/html,<title>Data page</title><p>opaque {i}</p>")], s)
    s = f"{BASE}/back.html?nostore&r2=M1"
    run("M: bound, bunextfr.html?bu=12000 (iframe beforeunload 12 s > 10 s wait), slow no-store S", 1, s,
        [("open", f"{BASE}/bunextfr.html?bu=12000&r2=1")], s)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    ks.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    print(f"run dir: {RUN}")
