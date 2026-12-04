"""Verifier r3 for #13: proof of the issue end to end plus paths the r1/r2/r3 scripts do not cover, on the round-3 code.
Drives the real abx CLI against a throwaway Chrome (port 9362, scratch profile) and local [::1] servers (domain "::1",
so pacing applies). Never touches 9222 or ~/.agent-chrome.

P1 proof: open -> 429 (Retry-After: 120) -> backoff printed; next open on the domain waits (announced), server sees
   nothing until the wait is over (checked for 8 s, then killed)
V1 click -> connection refused on a normal port: 'load failed: ERR_CONNECTION_REFUSED', no backoff
V2 429 (n=1) -> load failure -> 429 again: streak must be n=2 (load failure must not reset it)
V3 click target=_blank -> refused port: new tab adopted, 'load failed'
V4 press Enter in a form whose action is a refused port: 'load failed'
V5 click -> unresolvable host (.invalid, RFC 6761): 'load failed: ERR_NAME_NOT_RESOLVED'
V6 open -> 302 to ANOTHER ORIGIN (other port) -> 429: status still read through a cross-origin redirect
V7 open of a refused URL still exits 1 'navigation failed' (not swallowed by the new code)
V8 back onto a history entry that had failed to load (chrome-error page): what does the act print?
V9 non-navigating acts (type, scroll) on a 429 page after the wait: must NOT count the same 429 again
"""
import http.server, json, os, socket, subprocess, sys, threading, time
from contextlib import suppress
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("ABX_ROOT", HERE.parents[3]))
SCR = Path(os.environ["VSCRATCH"]); SCR.mkdir(parents=True, exist_ok=True)
PROFILE = SCR / "profile"
PORT, WEB, WEB2 = 9362, 8799, 8800
assert PORT not in (9222, 9333, 9334, 9335)
BASE, BASE2 = f"http://[::1]:{WEB}", f"http://[::1]:{WEB2}"
DEAD = "http://[::1]:59997/dead"  # nothing listens there: ERR_CONNECTION_REFUSED (not an unsafe port)
HITS = []
OUT = (HERE / os.environ.get("OUTNAME", "e2e-r3.txt")).open("w")
ONLY = os.environ.get("ONLY", "")


def log(*a):
    print(*a, file=OUT, flush=True); print(*a, flush=True)


class Srv(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


LINKS = (f"<a href='{DEAD}'>dead link</a> <a href='{DEAD}?b' target='_blank'>blank dead</a> "
         f"<a href='http://abx-verifier-nohost.invalid/x'>nohost link</a> "
         f"<form method=post action='{DEAD}?post'><input name=q aria-label=query></form>").encode()
OK = b"<title>ok</title><p>fine</p>" + LINKS
BUSY = b"<title>Too Many Requests</title><p>slow down</p>" + LINKS


class H(http.server.BaseHTTPRequestHandler):
    def reply(self):
        if self.path == "/favicon.ico":
            self.send_response(404); self.end_headers(); return
        port = self.server.server_address[1]
        HITS.append((round(time.time(), 3), port, self.command, self.path))
        p = self.path.split("?")[0]
        if p == "/xr302":
            self.send_response(302); self.send_header("Location", BASE2 + "/busy?from=xr"); self.send_header("Content-Length", "0")
            self.end_headers(); return
        code, body = {"/ok": (200, OK), "/busy": (429, BUSY)}.get(p, (404, b"<title>nf</title>"))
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
    e = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(home), ABX_AGENT="v3")
    e.pop("ABX_PACE", None)
    return e


def abx(home, *a, timeout=90):
    t0 = time.time()
    argv = ["uv", "run", "--project", str(ROOT / "abx"), "abx", *a]
    try:
        p = subprocess.run(argv, env=env_for(home), capture_output=True, text=True, timeout=timeout, cwd=ROOT)
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        code = "TIMEOUT(killed)"
        out = e.stdout.decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
        err = e.stderr.decode() if isinstance(e.stderr, bytes) else (e.stderr or "")
    log(f"\n$ ABX_HOME={home.name} abx {' '.join(a)}   [{time.time() - t0:.1f}s]")
    log(f"exit={code}\n--- stdout\n{out.rstrip()}\n--- stderr\n{err.rstrip()}")
    return out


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
    r = ref_of(abx(h, "snapshot"), name); log(f"ref for {name!r}: {r}"); release(h)
    return abx(h, "click", r) if r else None


def run(tag):
    return not ONLY or tag in ONLY.split(",")


def main():
    log(f"abx under test: {ROOT}  git: {subprocess.run(['git','-C',str(ROOT),'log','--oneline','-1'],capture_output=True,text=True).stdout.strip()}")
    srvs = [Srv(("::1", WEB), H), Srv(("::1", WEB2), H)]
    for s in srvs:
        threading.Thread(target=s.serve_forever, daemon=True).start()
    try:
        if run("P1"):
            log("\n=== P1 proof: open -> 429; next open on the domain waits, nothing reaches the server early ===")
            h = fresh("P1"); abx(h, "open", BASE + "/busy?p=1"); show(h, "P1 after 429")
            n = len(HITS); abx(h, "open", BASE + "/ok?p=1b", timeout=8); show(h, "P1 after killed 2nd open")
            log(f"server hits during the 8 s second open: {HITS[n:]}")
        if run("V1"):
            log("\n=== V1 click -> connection refused (normal port) ===")
            h = fresh("V1"); abx(h, "open", BASE + "/ok?v=1"); click_named(h, "dead link"); show(h, "V1")
        if run("V2"):
            log("\n=== V2 429 -> load failure -> 429: streak must reach n=2 ===")
            h = fresh("V2"); abx(h, "open", BASE + "/busy?v=2a"); show(h, "V2 first 429")
            release(h); click_named(h, "dead link"); show(h, "V2 after load failure")
            release(h); abx(h, "open", BASE + "/busy?v=2b"); show(h, "V2 second 429")
        if run("V3"):
            log("\n=== V3 click target=_blank -> refused ===")
            h = fresh("V3"); abx(h, "open", BASE + "/ok?v=3"); click_named(h, "blank dead"); show(h, "V3")
        if run("V4"):
            log("\n=== V4 form POST via Enter -> refused ===")
            h = fresh("V4"); abx(h, "open", BASE + "/ok?v=4")
            r = ref_of(abx(h, "snapshot"), "query"); log(f"ref for query: {r}"); release(h)
            abx(h, "type", r, "abc"); release(h); abx(h, "press", "Enter"); show(h, "V4")
        if run("V5"):
            log("\n=== V5 click -> unresolvable .invalid host ===")
            h = fresh("V5"); abx(h, "open", BASE + "/ok?v=5"); click_named(h, "nohost link"); show(h, "V5")
        if run("V6"):
            log("\n=== V6 open -> 302 to another origin (port) -> 429 ===")
            h = fresh("V6"); abx(h, "open", BASE + "/xr302"); show(h, "V6")
        if run("V7"):
            log("\n=== V7 open refused URL ===")
            h = fresh("V7"); abx(h, "open", DEAD + "?v7"); show(h, "V7")
        if run("V8"):
            log("\n=== V8 back onto a failed-load history entry ===")
            h = fresh("V8"); abx(h, "open", BASE + "/ok?v=8"); click_named(h, "dead link"); show(h, "V8 failed")
            release(h); abx(h, "open", BASE + "/ok?v=8b"); release(h); abx(h, "back"); show(h, "V8 after back")
        if run("V9"):
            log("\n=== V9 non-navigating acts on a 429 page must not re-count it ===")
            h = fresh("V9"); abx(h, "open", BASE + "/busy?v=9"); show(h, "V9 429")
            r = ref_of(abx(h, "snapshot"), "query"); release(h); abx(h, "type", r, "x"); show(h, "V9 after type")
            release(h); abx(h, "scroll", "down"); show(h, "V9 after scroll")
    finally:
        for s in srvs:
            s.shutdown()
        subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"], capture_output=True); time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={PROFILE}"], capture_output=True)
        log("\n=== all server hits ===\n" + "\n".join(map(str, HITS)))


if __name__ == "__main__":
    main()
