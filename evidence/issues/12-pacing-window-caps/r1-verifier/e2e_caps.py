"""Verifier e2e for #12: real abx CLI, throwaway Chrome on 9336, local [::1] server. Two agents in parallel on one
domain under caps {"::1": {"20s": 2, "1m": 3}}; then a malformed caps config. Run from the worktree root:
    uv run --project abx python evidence/issues/12-pacing-window-caps/r1-verifier/e2e_caps.py <scratch-dir> <out-dir>"""
import http.server, json, os, socket, subprocess, sys, threading, time, bisect
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path.cwd(); SCR = Path(sys.argv[1]); OUT = Path(sys.argv[2])
RUN = SCR / time.strftime("e2e-%H%M%S"); HOME, PROFILE = RUN / "home", RUN / "profile"
HOME.mkdir(parents=True); PROFILE.mkdir(parents=True)
PORT, WEB = 9336, 8793
assert PORT not in (9222, 9333, 9334, 9335)
HITS = []

class S(http.server.ThreadingHTTPServer): address_family = socket.AF_INET6
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/favicon.ico": HITS.append((time.time(), self.path))
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
        self.wfile.write(b"<title>ok</title><p>ok</p>")
    def log_message(self, *a): pass

srv = S(("::1", WEB), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
base = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME))
base.pop("ABX_PACE", None)
tx = open(OUT / "e2e-transcript.txt", "w")

def abx(agent, *a):
    env = dict(base, ABX_AGENT=agent)
    t = time.time()
    p = subprocess.run(["uv", "run", "--project", str(ROOT / "abx"), "abx", *a], env=env, capture_output=True, text=True, timeout=600)
    tx.write(f"$ ABX_AGENT={agent} abx {' '.join(a)}   [start +{t - T0:.2f}s]\nexit={p.returncode}\nstdout:\n{p.stdout}stderr:\n{p.stderr}\n"); tx.flush()
    return p

T0 = time.time()
try:
    abx("v1", "open", "http://127.0.0.1:1/x")  # launch Chrome (localhost: unpaced; fails to load, that's fine)
    (HOME / "pacing.json").write_text(json.dumps({"caps": {"::1": {"20s": 2, "1m": 3}}}))
    HITS.clear(); T0 = time.time()
    def agent(name):
        return [abx(name, "open", f"http://[::1]:{WEB}/{name}-{i}") for i in range(3)]
    with ThreadPoolExecutor(2) as ex:
        res = list(ex.map(agent, ["v1", "v2"]))
    hits = sorted(HITS)
    ts = [t for t, _ in hits]
    def mx(w):
        return max(bisect.bisect_left(ts, t + w) - i for i, t in enumerate(ts))
    rows = [json.loads(l) for f in (HOME / "runs").glob("*/actions.jsonl") for l in f.read_text().splitlines()]
    rows = [r for r in rows if "[::1]" in r["args"].get("url", "")]
    summary = {"exits": [p.returncode for ps in res for p in ps],
               "server_hits_rel_s": [(h, round(t - T0, 2)) for t, h in hits],
               "max_hits_in_20s": mx(20), "max_hits_in_60s": mx(60),
               "log_rows": [(r["agent"], r["args"]["url"].rsplit("/", 1)[-1], r["waited_s"], r["cap"]) for r in rows],
               "stderr_cap_lines": [l for ps in res for p in ps for l in p.stderr.splitlines() if "paced:" in l]}
    # malformed config
    (HOME / "pacing.json").write_text(json.dumps({**json.loads((HOME / "pacing.json").read_text()), "caps": {"*": 300}}))
    bad = abx("v1", "open", f"http://[::1]:{WEB}/bad")
    summary["malformed_caps_exit"], summary["malformed_caps_stdout"] = bad.returncode, bad.stdout.strip()
    summary["bad_hit_reached_server"] = any(h == "/bad" for _, h in HITS)
    (OUT / "e2e-summary.json").write_text(json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))
    shutil_src = HOME / "runs"
    for f in shutil_src.glob("*/actions.jsonl"):
        (OUT / "e2e-actions.jsonl").write_text(f.read_text())
finally:
    srv.shutdown()
    subprocess.run(["pkill", "-f", str(PROFILE)])
