"""Verifier experiment (#14): does the gating B8 check actually discriminate?
Throwaway Chrome on CDP port 9336 (scratch profile), probe server on 8781 with header log.
Leg 1: `abx open` (launch) and `abx open` cross-origin (127.0.0.1 -> localhost), `abx back`.
Leg 2: raw Page.navigate variants (mutations of what abx sends) -> do headers change?
Run from worktree root: uv run --project abx python <this> <outdir>"""
import asyncio, json, os, subprocess, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, "abx")
from abx.cdp import CDP
OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
SCR = Path(os.environ["SCRATCH"]) / time.strftime("navvar-%H%M%S"); (SCR / "profile").mkdir(parents=True); (SCR / "home").mkdir()
HDR = OUT / "headers.jsonl"; HDR.write_text("")
PORT, WEB = 9336, 8781
assert PORT not in (9222, 9333, 9334, 9335)
B = f"http://127.0.0.1:{WEB}"
srv = subprocess.Popen([sys.executable, "stealth-check/server.py", "stealth-check/www", str(SCR / "probe.jsonl"), str(WEB), str(HDR)])
env = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(SCR / "profile"), ABX_HOME=str(SCR / "home"), ABX_PACE="0", ABX_AGENT="nv")
log = open(OUT / "transcript.txt", "w")
def abx(*a):
    r = subprocess.run(["uv", "run", "--project", "abx", "abx", *a], env=env, capture_output=True, text=True, timeout=120)
    log.write(f"$ abx {' '.join(a)}\n[exit {r.returncode}]\n{r.stdout}{r.stderr}\n"); log.flush(); return r
def first(path):
    for l in HDR.read_text().splitlines():
        r = json.loads(l)
        if r["path"] == path: return r["headers"]
def prof(h):
    d = {k.lower(): v for k, v in h or []}
    return {k: d.get(k) for k in ("sec-fetch-site", "sec-fetch-mode", "sec-fetch-dest", "sec-fetch-user", "upgrade-insecure-requests", "referer")}
async def raw(variants):
    ver = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version"))
    c = await CDP.connect(ver["webSocketDebuggerUrl"])
    tl = await c.send("Target.getTargets")
    tid = next(t["targetId"] for t in tl["targetInfos"] if t["type"] == "page")
    sid = await c.attach(tid)
    for name, params in variants:
        r = await c.send("Page.navigate", params, session_id=sid, timeout=30)
        log.write(f"RAW Page.navigate {name} {json.dumps(params)} -> {json.dumps(r)}\n"); log.flush()
        await asyncio.sleep(1.5)
    await c.close()
try:
    for _ in range(50):
        try: urllib.request.urlopen(B + "/page2.html?tag=ping"); break
        except Exception: time.sleep(0.1)
    abx("open", B + "/page2.html?tag=abx-launch")
    abx("open", B + "/page2.html?tag=abx-second")
    abx("open", f"http://localhost:{WEB}/page2.html?tag=abx-crossorigin")
    abx("back")
    variants = [
        ("typed (what abx sends)", {"url": B + "/page2.html?tag=v-typed", "transitionType": "typed"}),
        ("no transitionType", {"url": B + "/page2.html?tag=v-none"}),
        ("transitionType=link", {"url": B + "/page2.html?tag=v-link", "transitionType": "link"}),
        ("address_bar", {"url": B + "/page2.html?tag=v-addressbar", "transitionType": "address_bar"}),
        ("typed + referrer", {"url": B + "/page2.html?tag=v-referrer", "transitionType": "typed", "referrer": B + "/index.html"}),
    ]
    asyncio.run(raw(variants))
    time.sleep(1)
    typed = {"sec-fetch-site": "none", "sec-fetch-mode": "navigate", "sec-fetch-dest": "document", "sec-fetch-user": "?1", "upgrade-insecure-requests": "1", "referer": None}
    rows = {}
    for tag in ["abx-launch", "abx-second", "abx-crossorigin", "v-typed", "v-none", "v-link", "v-addressbar", "v-referrer"]:
        h = first(f"/page2.html?tag={tag}")
        rows[tag] = {"profile": prof(h) if h else None, "equals_typed_profile": bool(h) and prof(h) == typed}
    allp2 = [json.loads(l)["path"] for l in HDR.read_text().splitlines()]
    rows["_document_GETs_in_order"] = [p for p in allp2 if p.startswith("/page2") or p.startswith("/index")]
    (OUT / "results.json").write_text(json.dumps(rows, indent=1))
    print(json.dumps(rows, indent=1))
finally:
    subprocess.run(["pkill", "-f", f"user-data-dir={SCR / 'profile'}"]); time.sleep(1)
    subprocess.run(["pkill", "-9", "-f", f"user-data-dir={SCR / 'profile'}"])
    srv.terminate()
