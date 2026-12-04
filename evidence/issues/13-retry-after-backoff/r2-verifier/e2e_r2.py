"""Verifier r2 for #13: paths the r1/r2 scripts do not cover. Drives the real abx CLI against a throwaway Chrome
(port 9361, scratch profile) and a local [::1] server (domain "::1", so pacing applies). Never touches 9222.

ABX_ROOT selects which checkout's abx runs (default: this worktree) so a scenario can be compared with main.
N1 click -> 429 that the server answers only after 3 s     N2 click -> connection refused / empty-body 404
N3 click target=_blank -> EMPTY-body 429 in a new tab        N4 form POST (press Enter) -> EMPTY-body 429
N5 open -> 302 -> 429 (same domain)                          N6 back onto a 429 page (coder nit C2)
N7 open empty-body 404 (exit 0, HTTP 404) / open refused port (still exit 1)
"""
import http.server, json, os, socket, subprocess, sys, threading, time
from contextlib import suppress
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("ABX_ROOT", HERE.parents[3]))
SCR = Path(os.environ["VSCRATCH"]); SCR.mkdir(parents=True, exist_ok=True)
PROFILE = SCR / "profile"
PORT, WEB = 9361, 8797
assert PORT not in (9222, 9333, 9334, 9335)
BASE = f"http://[::1]:{WEB}"
HITS = []
OUT = (HERE / os.environ.get("OUTNAME", "e2e-r2.txt")).open("w")
ONLY = os.environ.get("ONLY", "")


def log(*a):
    print(*a, file=OUT, flush=True); print(*a, flush=True)


class Srv(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


OK = (b"<title>ok</title><p>fine</p><a href='/slow429'>slow link</a> <a href='http://[::1]:9/refused'>dead link</a> "
      b"<a href='/empty404'>nf link</a> <a href='/empty429?from=blank' target='_blank'>blank empty</a> "
      b"<a href='/busy?from=n6'>busy link</a>"
      b"<form method=post action='/empty429?from=post'><input name=q aria-label=query></form>")


class H(http.server.BaseHTTPRequestHandler):
    def reply(self):
        if self.path == "/favicon.ico":
            self.send_response(404); self.end_headers(); return
        HITS.append((round(time.time(), 3), self.command, self.path))
        p = self.path.split("?")[0]
        if p == "/r302":
            self.send_response(302); self.send_header("Location", "/busy?from=302"); self.send_header("Content-Length", "0")
            self.end_headers(); return
        if p == "/slow429":
            time.sleep(3)
        code, body = {"/ok": (200, OK), "/busy": (429, b"<title>Too Many Requests</title><p>slow down</p>"),
                      "/slow429": (429, b"<title>Too Many Requests</title><p>slow</p>"),
                      "/empty429": (429, b""), "/empty404": (404, b"")}.get(p, (404, b"<title>nf</title>"))
        self.send_response(code)
        if code == 429:
            self.send_header("Retry-After", "120")
        self.send_header("Content-Type", "text/html"); self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)

    do_GET = reply

    def do_POST(self):
        self.rfile.read(int(self.headers.get("content-length", 0))); self.reply()

    def log_message(self, *a):
        pass


def env_for(home):
    e = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(home), ABX_AGENT="v2")
    e.pop("ABX_PACE", None)
    return e


def abx(home, *a, timeout=90):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=env_for(home),
                       capture_output=True, text=True, timeout=timeout, cwd=ROOT)
    log(f"\n$ ABX_HOME={home.name} abx {' '.join(a)}   [{time.time() - t0:.1f}s]")
    log(f"exit={p.returncode}\n--- stdout\n{p.stdout.rstrip()}\n--- stderr\n{p.stderr.rstrip()}")
    return p


def state(home):
    with suppress(OSError, ValueError):
        return json.loads((home / "pacing.json").read_text())
    return {}


def rows(home):
    return [json.loads(l) for f in (home / "runs").glob("*/actions.jsonl") for l in f.read_text().splitlines()]


def show(home, tag):
    st, r = state(home), rows(home)
    nxt = {k: round(v - time.time(), 1) for k, v in st.get("next", {}).items()}
    log(f"[{tag}] backoff={st.get('backoff')} next-now={nxt} last row status={r[-1].get('status') if r else None}"
        f" url={r[-1].get('url') if r else None!r} domain={r[-1].get('domain') if r else None!r}")


def release(home):
    st = state(home)
    for k in st.get("next", {}):
        st["next"][k] = time.time() - 1
    (home / "pacing.json").write_text(json.dumps(st))


def ref_of(snap, name):
    for line in snap.splitlines():
        if name in line and "[e" in line:
            return "e" + line.split("[e", 1)[1].split("]", 1)[0]
    return None


def fresh(tag):
    h = SCR / f"h{tag}-{int(time.time())}"; h.mkdir(); return h


def click_named(h, name):
    r = ref_of(abx(h, "snapshot").stdout, name); log(f"ref for {name!r}: {r}"); release(h)
    return abx(h, "click", r) if r else None


def run(tag):
    return not ONLY or tag in ONLY.split(",")


def main():
    log(f"abx under test: {ROOT}  git: {subprocess.run(['git','-C',str(ROOT),'log','--oneline','-1'],capture_output=True,text=True).stdout.strip()}")
    srv = Srv(("::1", WEB), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        if run("N1"):
            log("\n=== N1 click -> 429 answered after 3 s ===")
            h = fresh("N1"); abx(h, "open", BASE + "/ok?n=1"); click_named(h, "slow link"); show(h, "N1 after click")
            abx(h, "text"); show(h, "N1 later")
        if run("N2"):
            log("\n=== N2 click -> connection refused; click -> empty-body 404 ===")
            h = fresh("N2"); abx(h, "open", BASE + "/ok?n=2"); click_named(h, "dead link"); show(h, "N2 refused")
            abx(h, "text")
            release(h); abx(h, "open", BASE + "/ok?n=2b"); click_named(h, "nf link"); show(h, "N2 404")
        if run("N3"):
            log("\n=== N3 click target=_blank -> empty-body 429 in new tab ===")
            h = fresh("N3"); abx(h, "open", BASE + "/ok?n=3"); click_named(h, "blank empty"); show(h, "N3")
        if run("N4"):
            log("\n=== N4 form POST via Enter -> empty-body 429 ===")
            h = fresh("N4"); abx(h, "open", BASE + "/ok?n=4")
            r = ref_of(abx(h, "snapshot").stdout, "query"); log(f"ref for query: {r}"); release(h)
            abx(h, "type", r, "abc"); release(h); abx(h, "press", "Enter"); show(h, "N4")
        if run("N5"):
            log("\n=== N5 open -> 302 -> 429 ===")
            h = fresh("N5"); abx(h, "open", BASE + "/r302"); show(h, "N5")
        if run("N6"):
            log("\n=== N6 back onto a 429 page ===")
            h = fresh("N6"); abx(h, "open", BASE + "/ok?n=6"); click_named(h, "busy link"); show(h, "N6 429")
            release(h); abx(h, "open", BASE + "/ok?n=6b"); show(h, "N6 200 (streak reset)")
            release(h); n = len(HITS); abx(h, "back"); show(h, "N6 after back")
            log(f"server hits during back: {HITS[n:]}")
        if run("N7"):
            log("\n=== N7 open empty-body 404; open refused port ===")
            h = fresh("N7"); abx(h, "open", BASE + "/empty404"); show(h, "N7 404")
            release(h); abx(h, "open", "http://[::1]:9/refused"); show(h, "N7 refused")
    finally:
        srv.shutdown()
        subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True); time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        log("\n=== all server hits ===\n" + "\n".join(map(str, HITS)))


if __name__ == "__main__":
    main()
