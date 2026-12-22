"""Main vs branch: `abx open` then `abx snapshot` (and `abx click` + `abx snapshot`) on local pages, in a fresh
throwaway Chrome per case (#353 r1 verifier).

usage: uv run --project <worktree>/abx python run.py <branch abx project dir> <main abx project dir> <page> [<page> ...]

Serves this folder on 127.0.0.1:8785. Each case: a fresh profile and ABX_HOME in $TMPDIR, ABX_PORT=9345, ABX_PACE=0.
abx launches the Chrome. SNAPS=<n> takes n snapshots per case (default 1); REPEAT=<n> runs each page n times on each side; LATER=<s> asks the page again <s> seconds later. After the snapshots, the harness asks the page's main world for `1+1` over raw CDP with a 5 s
timeout, to see whether the page's main thread still answers. Chrome is killed by its profile path after each case."""
import asyncio, functools, http.server, json, os, subprocess, sys, tempfile, threading, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT, WEB = 9345, 8785


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def serve():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), functools.partial(Quiet, directory=str(HERE)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def abx(project, env, *a, timeout=90):
    t0 = time.time()
    try:
        p = subprocess.run(["uv", "run", "--project", project, "abx", *a], env=env, capture_output=True, text=True,
                           timeout=timeout)
        code, out, err = p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        code, out, err = "TIMEOUT", (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), \
            f"killed after {timeout}s"
    print(f"$ abx {' '.join(a)}\n[exit {code}] [{time.time() - t0:.2f}s]")
    for ln in out.splitlines():
        if "sorted" in ln or not ln.startswith(("-", " ")) or '"Points"' in ln or '"Team"' in ln:
            print("  out| " + ln)
    for ln in [x for x in err.strip().splitlines() if "VIRTUAL_ENV" not in x][-6:]:
        print("  err| " + ln)
    return code, out


async def alive():
    from abx.cdp import CDP
    try:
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
    except Exception as e:
        return f"liveness probe failed: {type(e).__name__}: {e}"


def case(label, project, page):
    base = Path(tempfile.mkdtemp(prefix="abx-v353-"))
    env = dict(os.environ, ABX_PORT=str(PORT), ABX_PROFILE=str(base / "profile"), ABX_HOME=str(base / "home"),
               ABX_PACE="0", ABX_AGENT="v353")
    print(f"\n===== {label}: {page}  (abx project {project})")
    try:
        abx(project, env, "open", f"http://127.0.0.1:{WEB}/{page}")
        for _ in range(int(os.environ.get("SNAPS", "1"))):
            abx(project, env, "snapshot")
        print("liveness:", asyncio.run(alive()))
        if later := int(os.environ.get("LATER", "0")):
            time.sleep(later)
            print(f"liveness {later} s later:", asyncio.run(alive()))
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)
        time.sleep(1)
        subprocess.run(["pkill", "-9", "-f", f"user-data-dir={base / 'profile'}"], capture_output=True)


def main():
    branch, mainp, pages = sys.argv[1], sys.argv[2], sys.argv[3:]
    srv = serve()
    try:
        for page in pages:
            for _ in range(int(os.environ.get("REPEAT", "1"))):
                case("main", mainp, page)
                case("branch", branch, page)
    finally:
        srv.shutdown()


main()
