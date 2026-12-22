"""Main vs branch on stealth-check/www pages (#353 rf1 coder): in a fresh throwaway Chrome per case, `abx open <page>`,
`abx snapshot`, then (CLICK=1) `abx click` on the Points button and `abx snapshot` again; then ask the page's main world
for 1+1 over raw CDP with a 5 s timeout, to see whether its main thread still answers.

usage: uv run --project <worktree>/abx python mvb.py <www dir> <main abx project> <branch abx project> <page> [<page> …]

Serves <www dir> on 127.0.0.1:8786; CDP port 9345; ABX_PACE=0. Adapted from ../../r1-verifier/repro/run.py."""
import asyncio, functools, http.server, json, os, re, subprocess, sys, tempfile, threading, time, urllib.request
from pathlib import Path

PORT, WEB = 9345, 8786


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def abx(project, env, *a, timeout=90):
    t0 = time.time()
    p = subprocess.run(["uv", "run", "--project", project, "abx", *a], env=env, capture_output=True, text=True,
                       timeout=timeout)
    print(f"$ abx {' '.join(a)}\n[exit {p.returncode}] [{time.time() - t0:.2f}s]")
    for ln in p.stdout.splitlines():
        if "sorted" in ln or not ln.startswith(("-", " ")) or '"Points"' in ln:
            print("  out| " + ln)
    for ln in [x for x in p.stderr.strip().splitlines() if "VIRTUAL_ENV" not in x][-4:]:
        print("  err| " + ln)
    return p.stdout


async def alive():
    from abx.cdp import CDP
    tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/list", timeout=3))
    page = next(t for t in tabs if t["type"] == "page" and f":{WEB}/" in t["url"])
    cdp = await CDP.connect(page["webSocketDebuggerUrl"], timeout=5)
    t0 = time.time()
    try:
        r = await cdp.send("Runtime.evaluate", {"expression": "1+1", "returnByValue": True}, timeout=5)
        return f"page main world answered {r['result'].get('value')} in {time.time() - t0:.2f}s"
    except Exception as e:
        return f"page main world did NOT answer within 5s ({type(e).__name__})"
    finally:
        await cdp.close()


def case(label, project, page):
    base = Path(tempfile.mkdtemp(prefix="abx-rf1-"))
    env = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(base / "profile"), ABX_HOME=str(base / "home"),
               ABX_PACE="0", ABX_AGENT="rf1")
    print(f"\n===== {label}: {page}")
    try:
        abx(project, env, "open", f"http://127.0.0.1:{WEB}/{page}")
        out = abx(project, env, "snapshot")
        if os.environ.get("CLICK") == "1":
            ref = re.search(r'- button "Points".*\[(\w+)\]', out)
            abx(project, env, "click", ref.group(1) if ref else "e0")
            abx(project, env, "snapshot")
        print("liveness:", asyncio.run(alive()))
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)


def main():
    www, mainp, branch, pages = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), functools.partial(Quiet, directory=www))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        for page in pages:
            case("main", mainp, page)
            case("branch", branch, page)
    finally:
        srv.shutdown()


main()
