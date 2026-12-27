"""#171 verifier r3: `abx back` through the real CLI on local pages, once per abx tree (main, branch).

Usage: python3 repro_r3.py <abx project dir> <label> <out.jsonl>
Harness: ../r1-verifier/repro_v.py's prefix (throwaway Chrome on 9346, ABX_PACE=0, this worktree's
stealth-check/server.py on 8786 serving a copy of stealth-check/www plus the www-extra pages of r1-verifier and
rf1-coder, every GET logged; one JSON line per run, transcript next to OUT). A second server on 8789 serves K.
Each row also records where the tab really is right after back (`abx snapshot` line 2, "url · title"), so a back that
prints the right url= while the tab is elsewhere (or the reverse) shows.
Scenarios (runs):
  F (3)  V1 as shipped: back.html?nostore (2 s, no-store), open backframe.html (cross-site iframe beforeunload 1.5 s).
  D (3)  V1 as r1 found it: bunextfr.html?bu=3000 (cross-site iframe beforeunload 3 s).
  R (2)  NEW: V1 with a fast, cacheable previous page (back.html, no nostore) and bunextfr.html?bu=1500.
  A (3)  the issue's route: back.html?nostore, click "Next page" (sets a cookie), back prints url=S, S fetched twice.
  B (2)  main-frame beforeunload holds 1.5 s (bunext.html?bu=1500), slow no-store S.
  G (2)  "Leave site?" dismissed: Chrome drops the back; back prints url=leaveguard.html.
  H (2)  same document, entry pushed with the same URL (samepush.html).
  I (2)  same document, #hash.
  J (2)  back/forward cache.
  K (2)  previous entry now answers 204: the back never commits; back prints the page it stayed on.
  L (2)  back from an opaque-origin page (data: URL).
  N (2)  NEW: back from Chrome's own error page (connection refused on 127.0.0.1:1).
  M (1)  bound: bunextfr.html?bu=12000 (iframe beforeunload 12 s, past the 10 s wait).
"""
import sys

V = __file__.replace("r3-verifier/repro_r3.py", "r1-verifier/repro_v.py")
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
    snap = t.stdout.strip().splitlines()
    tab = snap[1] if len(snap) > 1 else ""
    emit({"scenario": name, "run": i, "exits": exits, "back_url_line": line,
          "back_prints_want": line.startswith(f"url={want} title=") and b.returncode == 0, "want": want,
          "tab_after_back": tab, "tab_on_want": tab.startswith(f"{want} · "),
          "back_secs": round(secs, 2), "server_gets_of_start": count() if count else gets(start[len(BASE):]),
          "back_stdout": b.stdout, "back_stderr": b.stderr[-300:]})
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
        s = f"{BASE}/back.html?nostore&r3=F{i}"
        run("F: V1 as shipped, backframe.html (iframe beforeunload 1.5 s), slow no-store S", i, s,
            [("open", f"{BASE}/backframe.html")], s)
        s = f"{BASE}/back.html?nostore&r3=D{i}"
        run("D: V1 as r1 found it, bunextfr.html?bu=3000, slow no-store S", i, s,
            [("open", f"{BASE}/bunextfr.html?bu=3000&r3={i}")], s)
        s = f"{BASE}/back.html?nostore&r3=A{i}"
        run("A: issue route, slow no-store S, Next page sets a cookie", i, s, [("click", "link", "Next page")], s)
        if i == 3:
            break
        s = f"{BASE}/back.html?r3=R{i}"
        run("R: V1 with a fast cacheable S, bunextfr.html?bu=1500", i, s,
            [("open", f"{BASE}/bunextfr.html?bu=1500&r3=R{i}")], s)
        s = f"{BASE}/back.html?nostore&r3=B{i}"
        run("B: main-frame beforeunload 1.5 s (bunext.html?bu=1500), slow no-store S", i, s,
            [("open", f"{BASE}/bunext.html?bu=1500&r3={i}")], s)
        run('G: "Leave site?" dismissed, Chrome drops the back', i, f"{BASE}/back.html?r3=G{i}",
            [("open", f"{BASE}/leaveguard.html?r3={i}"), ("click", "button", "Arm")], f"{BASE}/leaveguard.html?r3={i}",
            then=("open", f"{BASE}/back.html?r3=G{i}left", "--dialog", "accept"))
        run("H: same document, entry pushed with the same URL", i, f"{BASE}/back.html?r3=H{i}",
            [("open", f"{BASE}/samepush.html?r3={i}"), ("click", "button", "Add entry")], f"{BASE}/samepush.html?r3={i}")
        s = f"{BASE}/back.html?r3=I{i}"
        run("I: same document, #hash", i, s, [("click", "link", "Same-page link")], s)
        s = f"{BASE}/back.html?r3=J{i}"
        run("J: back/forward cache, fast page", i, s, [("click", "link", "Next page, no cookie")], s)
        k = f"http://127.0.0.1:{KPORT}/k?r3={i}"
        run("K: previous entry now answers 204 (back never commits; tab stays on the page left)", i, k,
            [("click", "link", "Next page")], f"{BASE}/back.html?next",
            count=lambda k=k: K_HITS.count(k[len(f'http://127.0.0.1:{KPORT}'):]))
        s = f"{BASE}/back.html?r3=L{i}"
        run("L: back from an opaque-origin page (data: URL)", i, s,
            [("open", f"data:text/html,<title>Data page</title><p>opaque {i}</p>")], s)
        s = f"{BASE}/back.html?r3=N{i}"
        run("N: back from Chrome's error page (connection refused)", i, s, [("open", f"http://127.0.0.1:1/r3n{i}")], s)
    s = f"{BASE}/back.html?nostore&r3=M1"
    run("M: bound, bunextfr.html?bu=12000 (iframe beforeunload 12 s > 10 s wait), slow no-store S", 1, s,
        [("open", f"{BASE}/bunextfr.html?bu=12000&r3=1")], s)
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    srv.terminate()
    ks.shutdown()
    time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={RUN / 'profile'}"], capture_output=True)
    print(f"run dir: {RUN}")
