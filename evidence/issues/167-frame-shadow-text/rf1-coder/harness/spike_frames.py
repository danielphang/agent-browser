"""#167 rf1 spike: for each kind of iframe on v-oneframe.html, what `snapshot` lists (Run.read_frames over the page's
AX tree) against in-page checks run in the abx isolated world: every iframe/frame element in the document and its open shadow
roots, only those checkVisibility({visibilityProperty: true}) calls rendered, and window.length (child frames).
Usage (from a tree, Chrome on $ABX_PORT already started by `abx open`): uv run --project <tree>/abx python
spike_frames.py <base url> <kind>..."""
import asyncio, json, os, subprocess, sys

from abx import chrome, cli, page
from abx.cdp import CDP

COUNT = """(function count(root, visible) {
  return [...root.querySelectorAll('iframe, frame')].filter(f => !visible || f.checkVisibility({visibilityProperty: true})).length
    + [...root.querySelectorAll('*')].reduce((n, e) => n + (e.shadowRoot ? count(e.shadowRoot, visible) : 0), 0);
})"""


async def one(url):
    run = cli.Run(cli.parser().parse_args(["text"]), dict(os.environ))
    run.state = json.loads(run.state_path.read_text())
    run.cdp = await CDP.connect(chrome.ensure(run.port, run.profile))
    try:
        await run.attach()
        nodes = (await run.tab.send("Accessibility.getFullAXTree"))["nodes"]
        ax = [{"name": page._name(n), "ignored": n.get("ignored", False),
               "reasons": [r["name"] for r in n.get("ignoredReasons", [])]}
              for n in nodes if n.get("role", {}).get("value") == "Iframe"]
        frames, _, _ = await run.read_frames(nodes)
        return {"listed": len(frames), "all": await run.tab.read(f"{COUNT}(document, false)", None),
                "visible": await run.tab.read(f"{COUNT}(document, true)", None),
                "window.length": await run.tab.read("window.length", None), "ax_iframe_nodes": ax}
    finally:
        await run.cdp.close()


base, kinds = sys.argv[1], sys.argv[2:]
for kind in kinds:
    url = f"{base}/v-oneframe.html?kind={kind}"
    subprocess.run([sys.executable, "-c", "import sys; from abx import cli; cli.main(sys.argv[1:])", "open", url], check=True,
                   capture_output=True)
    asyncio.run(asyncio.sleep(1.2))
    print(json.dumps({"kind": kind, **asyncio.run(one(url))}), flush=True)
