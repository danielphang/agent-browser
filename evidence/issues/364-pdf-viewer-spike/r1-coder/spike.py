"""#364 spike: what abx, and allowlisted CDP calls on the sessions abx attaches to, read of a PDF in Chrome's viewer.

Run from the worktree root (local pages, throwaway Chrome and profile; never 9222 or a real profile):

    uv run --project abx python evidence/issues/364-pdf-viewer-spike/r1-coder/spike.py <out dir>

SPIKE_CDP_PORT [9351] and SPIKE_WEB_PORT [8872] pick the ports; the scratch folder is $TMPDIR/abx-spike-364/run-<time>.
Writes to <out dir>: transcript.txt (every abx command: argv, exit code, stdout, stderr), chrome-version.txt, and per
leg (same-tab, new-tab): <leg>.png, <leg>-raw.txt (what the raw reads found), <leg>-targets.json, <leg>-<frame>-ax.json,
<leg>-<frame>-dom.json. The raw reads attach only to the targets abx attaches to: the agent's tab, and the frames
`abx snapshot` lists (here the viewer's extension frame). They send only methods on the allowlist in
abx/tests/test_allowlist.py (checked at the end). A frame abx does not attach to today is reported, never attached.
"""
import asyncio
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from abx.cdp import CDP, CDPError
from abx.page import FRAMES_SEEN_JS, TEXT_JS

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "stealth-check"))
from make_pdf import PAGES  # noqa: E402

OUT = Path(sys.argv[1]).resolve()
CDP_PORT = int(os.environ.get("SPIKE_CDP_PORT", "9351"))
WEB_PORT = int(os.environ.get("SPIKE_WEB_PORT", "8872"))
assert 9350 <= CDP_PORT <= 9359 and 8871 <= WEB_PORT <= 8899, "lane A2 ports only"
BASE = f"http://127.0.0.1:{WEB_PORT}"
RUN = Path(tempfile.gettempdir()) / "abx-spike-364" / time.strftime("run-%Y%m%d-%H%M%S")
PROFILE, HOME = RUN / "profile", RUN / "home"
(PROFILE / "Default").mkdir(parents=True)
HOME.mkdir()
(PROFILE / "Default" / "Preferences").write_text(json.dumps(
    {"download": {"default_directory": str(RUN / "downloads"), "prompt_for_download": False}}))
ENV = dict(os.environ, ABX_PORT=str(CDP_PORT), ABX_PROFILE=str(PROFILE), ABX_HOME=str(HOME), ABX_PACE="0",
           ABX_AGENT="spike")
DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))
SENTENCES = {"page 1": PAGES[0], "page 2": PAGES[1], "page 2 word": "kiwis"}
SENT_METHODS = []
ABX_FRAME_ROLES = ("Iframe", "IframePresentational")
OWNER_ROLES = ABX_FRAME_ROLES + ("EmbeddedObject", "PluginObject")


def allowlist():
    spec = importlib.util.spec_from_file_location("allow", ROOT / "abx" / "tests" / "test_allowlist.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.ALLOW


def abx(*a):
    p = subprocess.run(["uv", "run", "--project", "abx", "abx", *a], env=ENV, capture_output=True, text=True,
                       timeout=120, cwd=ROOT)
    with (OUT / "transcript.txt").open("a") as f:
        f.write(f"$ abx {' '.join(repr(x) if ' ' in x else x for x in a)}\n[exit {p.returncode}]\n--- stdout\n"
                f"{p.stdout}--- stderr\n{p.stderr}\n")
    return p.stdout


def found(text):
    return {k: s in text for k, s in SENTENCES.items()}


async def read_frame(leg, label, sid, frame_id, send, targets, lines):
    """On one frame's session: the AX tree now and 3 s later, the DOM (depth -1, pierce), the text abx's TEXT_JS reads
    in an isolated world, FRAMES_SEEN_JS; then each frame owner: its element, frame id, the target that lists it, and
    the AX tree this session gives for that frame id. An out-of-process frame whose owner `abx snapshot` lists (role
    Iframe, cli.py read_frames) is attached and read the same way, as abx does; any other is reported, never attached."""
    nodes = (await send("Accessibility.getFullAXTree", sid=sid))["nodes"]
    await asyncio.sleep(3)
    later = (await send("Accessibility.getFullAXTree", sid=sid))["nodes"]
    (OUT / f"{leg}-{label}-ax.json").write_text(json.dumps({"first": nodes, "after 3 s": later}, indent=1))
    for name, ns in (("first", nodes), ("after 3 s", later)):
        roles = [n.get("role", {}).get("value") for n in ns]
        lines.append(f"{label} AX tree ({name}): {len(ns)} nodes, sentences {found(json.dumps(ns))}, roles {roles}")
    root = next(n for n in later if "backendDOMNodeId" in n)
    dom = await send("DOM.describeNode", {"backendNodeId": root["backendDOMNodeId"], "depth": -1, "pierce": True},
                     sid=sid)
    (OUT / f"{leg}-{label}-dom.json").write_text(json.dumps(dom, indent=1))
    elements = re.findall(r'"localName": "([^"]+)"', json.dumps(dom))
    lines.append(f"{label} DOM (depth -1, pierce): sentences {found(json.dumps(dom))}, elements {elements}")
    world = await send("Page.createIsolatedWorld", {"frameId": frame_id, "worldName": "spike"}, sid)
    ctx = world["executionContextId"]
    for js_name, js in (("TEXT_JS", TEXT_JS), ("FRAMES_SEEN_JS", FRAMES_SEEN_JS)):
        r = await send("Runtime.evaluate", {"expression": js, "contextId": ctx, "returnByValue": True}, sid)
        value = r["result"].get("value")
        lines.append(f"{label} {js_name} (isolated world): {json.dumps(value)[:300]}, sentences {found(str(value))}")
    ids = {t["targetId"]: t for t in targets}
    for n in later:
        role = n.get("role", {}).get("value")
        if role not in OWNER_ROLES or n.get("ignored") or "backendDOMNodeId" not in n:
            continue
        node = (await send("DOM.describeNode", {"backendNodeId": n["backendDOMNodeId"]}, sid=sid))["node"]
        fid, t = node.get("frameId"), ids.get(node.get("frameId"))
        listed = f"type={t['type']} url={t['url']}" if t else "no"
        lines.append(f"{label} frame owner: role={role} <{node['localName']}> attributes={node.get('attributes')} "
                     f"frameId={fid}; Target.getTargets lists it: {listed}")
        try:
            sub = (await send("Accessibility.getFullAXTree", {"frameId": fid}, sid=sid))["nodes"]
            lines.append(f"  {label} session AX tree for frameId {fid}: {len(sub)} nodes, sentences "
                         f"{found(json.dumps(sub))}")
        except CDPError as e:
            lines.append(f"  {label} session AX tree for frameId {fid}: error {e} (code {e.code})")
        if t and role in ABX_FRAME_ROLES:
            child = (await send("Target.attachToTarget", {"targetId": fid, "flatten": True}))["sessionId"]
            lines.append(f"  attached to {fid} (abx snapshot attaches to it too)")
            await read_frame(leg, "viewer", child, fid, send, targets, lines)
        elif t:
            lines.append(f"  not attached: abx attaches to no frame whose owner has role {role}; reading this frame "
                         f"needs that new attach, where the spike stops (#364)")


async def raw_reads(leg):
    """The target list, the agent tab's frame tree, then read_frame on the tab."""
    ws = json.load(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/version", timeout=2))["webSocketDebuggerUrl"]
    cdp = await CDP.connect(ws)
    lines = []

    async def send(method, params=None, sid=None):
        SENT_METHODS.append(method)
        return await cdp.send(method, params, session_id=sid)

    targets = (await send("Target.getTargets"))["targetInfos"]
    (OUT / f"{leg}-targets.json").write_text(json.dumps(targets, indent=1))
    tid = json.loads((HOME / "agents" / "spike.json").read_text())["targetId"]
    lines.append(f"agent tab: {tid}")
    lines += [f"target: type={t['type']} url={t['url']} id={t['targetId']} opener={t.get('openerId')} "
              f"parentFrame={t.get('parentFrameId')}" for t in targets]
    sid = (await send("Target.attachToTarget", {"targetId": tid, "flatten": True}))["sessionId"]
    lines.append(f"tab Page.getFrameTree: {json.dumps(await send('Page.getFrameTree', sid=sid))}")
    await read_frame(leg, "tab", sid, tid, send, targets, lines)
    await cdp.close()
    (OUT / f"{leg}-raw.txt").write_text("\n".join(lines) + "\n")


def leg(name, ref):
    abx("click", ref)
    abx("screenshot", str(OUT / f"{name}.png"))
    abx("snapshot")
    abx("snapshot", "--all")
    abx("text")
    abx("wait", "--text", PAGES[1], "--timeout", "10")
    abx("wait", "--text", PAGES[0], "--timeout", "5")
    abx("tabs")
    asyncio.run(raw_reads(name))


def ref(snapshot, name):
    return re.search(rf'- link "{re.escape(name)}" \[(e\d+)\]', snapshot).group(1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    server = subprocess.Popen([sys.executable, str(ROOT / "stealth-check" / "server.py"),
                               str(ROOT / "stealth-check" / "www"), str(RUN / "posts.log"), str(WEB_PORT)])
    try:
        time.sleep(0.5)
        abx("open", f"{BASE}/pdflink.html")
        version = json.load(DIRECT.open(f"http://127.0.0.1:{CDP_PORT}/json/version", timeout=2))
        (OUT / "chrome-version.txt").write_text(json.dumps(version, indent=1) + "\n")
        leg("same-tab", ref(abx("snapshot"), "Open the PDF here"))
        abx("back")
        leg("new-tab", ref(abx("snapshot"), "Open the PDF in a new tab"))
    finally:
        subprocess.run(["pkill", "-f", f"user-data-dir={PROFILE}"])
        server.terminate()
    off = sorted(set(SENT_METHODS) - allowlist())
    print(f"raw reads sent: {sorted(set(SENT_METHODS))}; off the allowlist: {off or 'none'}")
    print(f"scratch: {RUN}")


main()
