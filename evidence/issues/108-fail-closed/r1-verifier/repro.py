#!/usr/bin/env python3
"""#108 verifier reproduction: real `abx` commands against local pages on a throwaway Chrome (port 9347).

usage: python3 repro.py <abx project dir> <out dir>
- 127.0.0.1:8793 serves fixture/ (click.html); [::1]:8794 answers /429 with 429, anything else 200 (domain "::1"
  is paced, unlike 127.0.0.1/localhost). Every hit on [::1] is logged with a timestamp.
- Part A (Tab.call fail-closed): click refs of text nodes inside opacity:0 / opacity:0.05 containers, a visible text
  node, an opacity:0 button and a visible button; page title records what was really clicked.
- Part B (Pacer.after keeps a 429 hold): open [::1]/429 (hold), then click a link on 127.0.0.1 that lands on [::1];
  read pacing.json; then `abx open [::1]/ok` with a 10 s limit: does the early retry reach the server?
Never touches 9222/9333/9334/9335 or any real profile.
"""
import http.server, json, os, re, signal, socket, subprocess, sys, threading, time
from pathlib import Path

PROJ, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
HERE = Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)
RUN = OUT / "run"
PROFILE, HOME = RUN / "profile", RUN / "home"
for d in (PROFILE, HOME):
    d.mkdir(parents=True, exist_ok=True)
CDP_PORT = 9347
assert CDP_PORT not in (9222, 9333, 9334, 9335)
ENV = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_AGENT="v108")
ENV.pop("ABX_PACE", None)
ENV.pop("ABX_PROFILE_NAME", None)
T = open(OUT / "transcript.txt", "w")
HITS = []


def log(*a):
    print(*a, flush=True)
    print(*a, file=T, flush=True)


class Fix(http.server.SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=str(HERE / "fixture"), **k)
    def log_message(s, *a): pass


class V6(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        HITS.append((round(time.time(), 3), s.path))
        code = 429 if s.path.startswith("/429") else 200
        body = f"<html><head><title>v6 {code} {s.path}</title></head><body><p>v6 {code}</p></body></html>".encode()
        s.send_response(code); s.send_header("content-type", "text/html"); s.send_header("content-length", str(len(body)))
        s.end_headers(); s.wfile.write(body)
    def log_message(s, *a): pass


class V6Server(http.server.ThreadingHTTPServer):
    address_family = socket.AF_INET6


for srv in (http.server.ThreadingHTTPServer(("127.0.0.1", 8793), Fix), V6Server(("::1", 8794), V6)):
    threading.Thread(target=srv.serve_forever, daemon=True).start()


def abx(*argv, limit=120):
    cmd = ["uv", "run", "--project", str(PROJ), "abx", *argv]
    p = subprocess.Popen(cmd, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        out, err = p.communicate(timeout=limit)
        code = p.returncode
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, err = p.communicate()
        code = f"KILLED after {limit}s"
    log(f"$ abx {' '.join(argv)}\n  exit={code}\n  stdout:\n" + "".join(f"    {l}\n" for l in out.splitlines())
        + "  stderr:\n" + "".join(f"    {l}\n" for l in err.splitlines()))
    return code, out, err


def ref(snap, label):
    m = re.search(rf'- (\S+) "{re.escape(label)}" \[e(\d+)\]', snap)
    return (m.group(1), m.group(2)) if m else (None, None)


def page_title():
    _, out, _ = abx("snapshot")
    return out.splitlines()[1] if len(out.splitlines()) > 1 else out


def pacing():
    st = json.loads((HOME / "pacing.json").read_text())
    now = time.time()
    return {d: round(t - now, 1) for d, t in st.get("next", {}).items()}, st.get("backoff", {})


res = {"project": str(PROJ)}
try:
    log(f"abx project: {PROJ}")
    # ---- Part A ------------------------------------------------------------------------------------------------
    abx("open", "http://127.0.0.1:8793/click.html")
    _, snap, _ = abx("snapshot")
    for label in ("Ghost text paragraph", "Faint text span", "Visible text paragraph", "Ghost button", "Visible button"):
        role, r = ref(snap, label)
        if not r:
            res[label] = {"ref": None}
            log(f"## {label}: no ref in snapshot")
            continue
        abx("open", "http://127.0.0.1:8793/click.html")  # fresh title (a reload: new node ids)
        _, snap2, _ = abx("snapshot")
        role, r = ref(snap2, label)
        code, out, err = abx("click", f"e{r}")
        after = page_title()
        res[label] = {"role": role, "ref": r, "exit": code, "line1": out.splitlines()[0] if out else "",
                      "page_after": after, "clicked": "clicked" in after}
        log(f"## RESULT {label} ({role} e{r}): exit={code} line1={res[label]['line1']!r} page_after={after!r}")
    # ---- Part B ------------------------------------------------------------------------------------------------
    abx("open", "http://[::1]:8794/429")
    res["after_429"] = pacing()
    log(f"## pacing after 429 (seconds from now): {res['after_429']}")
    abx("open", "http://127.0.0.1:8793/click.html")
    _, snap, _ = abx("snapshot")
    _, r = ref(snap, "Go to v6 site")
    abx("click", f"e{r}")
    res["after_cross_site_click"] = pacing()
    log(f"## pacing after click on 127.0.0.1 that landed on ::1: {res['after_cross_site_click']}")
    n0 = len(HITS)
    t0 = time.time()
    code, out, err = abx("open", "http://[::1]:8794/ok", limit=15)
    res["retry"] = {"exit": code, "stderr": err.strip(), "elapsed": round(time.time() - t0, 1),
                    "server_hits_during": HITS[n0:]}
    log(f"## RESULT retry open on ::1 within 15 s: {res['retry']}")
finally:
    res["all_v6_hits"] = HITS
    (OUT / "result.json").write_text(json.dumps(res, indent=1))
    subprocess.run(["pkill", "-f", "--", f"user-data-dir={PROFILE}"])
    T.close()
