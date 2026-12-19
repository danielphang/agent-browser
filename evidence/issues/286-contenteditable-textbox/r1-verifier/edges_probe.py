"""Verifier r1 (#286): capture the AX tree of local edge-case pages (pages/*.html) from a throwaway headless Chrome,
then render each with main's format_snapshot and the branch's, default and --all, and print both plus a diff.

usage (worktree root): uv run --project abx python <this> <main page.py> <branch page.py> <out dir> page.html...
Headless Chrome on port 9387, fresh temp profile; static server on 127.0.0.1:8837 over pages/. Never 9222/9333-9335."""
import asyncio, difflib, functools, http.server, importlib.util, json, subprocess, sys, tempfile, threading, time
import urllib.request
from pathlib import Path

from abx.cdp import CDP

PORT, WEB = 9387, 8837
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
HERE = Path(__file__).parent


def load(path, name):
    spec = importlib.util.spec_from_file_location(f"abx.{name}", path)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "abx"
    spec.loader.exec_module(mod)
    return mod


async def capture(cdp, page):
    t = (await cdp.send("Target.createTarget", {"url": "about:blank"}))["targetId"]
    sid = await cdp.attach(t)
    await cdp.send("Page.navigate", {"url": f"http://127.0.0.1:{WEB}/{page}"}, session_id=sid)
    await asyncio.sleep(1.5)
    nodes = (await cdp.send("Accessibility.getFullAXTree", {}, session_id=sid))["nodes"]
    frames = []
    for n in nodes:
        if n.get("role", {}).get("value") == "Iframe" and "backendDOMNodeId" in n:
            fid = (await cdp.send("DOM.describeNode", {"backendNodeId": n["backendDOMNodeId"]},
                                  session_id=sid))["node"]["frameId"]
            sub = (await cdp.send("Accessibility.getFullAXTree", {"frameId": fid}, session_id=sid))["nodes"]
            frames.append({"owner": n["backendDOMNodeId"], "nodes": sub})
    return {"page": nodes, "frames": frames}


async def main(main_py, branch_py, out, pages):
    out = Path(out)
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(HERE / "pages"))
    h.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", WEB), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    prof = tempfile.mkdtemp(prefix="abx-ver286-")
    p = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={PORT}", f"--user-data-dir={prof}",
                          "--no-first-run", "--no-default-browser-check", "about:blank"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                ws = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1))
                break
            except OSError:
                time.sleep(0.1)
        print("browser:", ws.get("Browser"))
        cdp = await CDP.connect(ws["webSocketDebuggerUrl"])
        caps = {pg: await capture(cdp, pg) for pg in pages}
        await cdp.close()
    finally:
        p.terminate()
        srv.shutdown()
    m, b = load(main_py, "page_main"), load(branch_py, "page_branch")
    for pg, cap in caps.items():
        (out / f"ax_{pg}.json").write_text(json.dumps(cap, indent=1))
        frames = {(0, f["owner"]): (k, f["nodes"]) for k, f in enumerate(cap["frames"], 1)}
        print(f"\n######## {pg}: {len(cap['page'])} nodes, frames {[len(f['nodes']) for f in cap['frames']]}")
        for n in cap["page"] + [x for f in cap["frames"] for x in f["nodes"]]:
            props = {q["name"]: q["value"].get("value") for q in n.get("properties", [])}
            if "editable" in props and "focusable" in props:
                print("  editable+focusable:", n["role"]["value"], repr(n.get("name", {}).get("value")),
                      "value=", repr(n.get("value", {}).get("value")), "backend=", n.get("backendDOMNodeId"),
                      "ignored=", n.get("ignored"))
        for all_nodes in (False, True):
            a, c = (mod.format_snapshot(cap["page"], "u", "t", all_nodes=all_nodes, max_chars=10**7,
                                        frames=frames).splitlines() for mod in (m, b))
            print(f"\n=== {pg} all={all_nodes}: main {len(a)} lines, branch {len(c)} lines")
            print("--- main"); print("\n".join(a[1:]))
            print("--- branch"); print("\n".join(c[1:]))
            print("--- diff main -> branch")
            print("\n".join(list(difflib.unified_diff(a, c, "main", "branch", lineterm="", n=0))[2:]) or "(identical)")


asyncio.run(main(*sys.argv[1:4], sys.argv[4:]))
