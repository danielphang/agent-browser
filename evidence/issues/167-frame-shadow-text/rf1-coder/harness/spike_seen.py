"""#167 rf1 spike: what page.FRAMES_SEEN_JS returns on real Chrome, sampled every ~30 ms after `abx open`, printing each
change with its time since the open returned. Pages: frames.html?late=1500 (a same-origin and a cross-site iframe,
then a late cross-site one: the late one should read "1" while it is the initial about:blank and "0" once its
cross-site page commits), v-shadowframe.html (a cross-site iframe in an open shadow root), v-oneframe.html kinds.
Usage (from a tree with the fix): uv run --project <tree>/abx python spike_seen.py <base url> <path>..."""
import asyncio, json, os, subprocess, sys, time

from abx import chrome, cli, page
from abx.cdp import CDP


async def sample(secs):
    run = cli.Run(cli.parser().parse_args(["text"]), dict(os.environ))
    run.state = json.loads(run.state_path.read_text())
    run.cdp = await CDP.connect(chrome.ensure(run.port, run.profile))
    try:
        await run.attach()
        t0, last, out = time.monotonic(), object(), []
        while time.monotonic() - t0 < secs:
            v = await run.tab.read(page.FRAMES_SEEN_JS, None, 0)
            if v != last:
                out.append((round(time.monotonic() - t0, 3), v))
                last = v
            await asyncio.sleep(0.03)
        return out
    finally:
        await run.cdp.close()


base = sys.argv[1]
for path in sys.argv[2:]:
    subprocess.run([sys.executable, "-c", "import sys; from abx import cli; cli.main(sys.argv[1:])", "open",
                    f"{base}/{path}"], check=True, capture_output=True)
    print(json.dumps({"page": path, "changes [s since open returned, FRAMES_SEEN_JS]": asyncio.run(sample(3))}),
          flush=True)
