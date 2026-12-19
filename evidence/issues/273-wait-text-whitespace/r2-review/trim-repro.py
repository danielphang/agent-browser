"""r2-review: does `wait --text` with a space at the edge of the wanted string (a word boundary) report success when
the page has the words with no whitespace there? Drives the real cmd_wait of the abx project on sys.path through the
same node-backed fake Chrome as abx/tests/test_wait_text.py (each Runtime.evaluate runs in node), on PAGE.
Usage: uv run --project <abx export> python trim-repro.py <label>"""
import asyncio, json, subprocess, sys, tempfile

from abx import cli
from abx.page import Tab

URL = "http://127.0.0.1:8771/spots.html"
PAGE = "Price: $45 · 14 spots\n\nTotal: $450\n\nBook now"


class NodeChrome:
    async def send(self, method, params=None, *, session_id=None, timeout=None):
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 1}
        page = (f"const location = {{href: {json.dumps(URL)}}}, document = {{title: 'Spots', "
                f"body: {{innerText: {json.dumps(PAGE)}}}, createRange: () => ({{}}), querySelectorAll: () => []}};")
        js = f"{page}\nprocess.stdout.write(JSON.stringify({params['expression']}));"
        out = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout
        return {"result": {"value": json.loads(out)}}


def wait(text):
    with tempfile.TemporaryDirectory() as home:
        run = cli.Run(cli.parser().parse_args(["wait", "--text", text, "--timeout", "1"]), {"ABX_HOME": home})
        run.tab = Tab(NodeChrome(), "T", "S")
        try:
            asyncio.run(run.cmd_wait())
        except cli.Fail as e:
            return 1, f"error: {e}"
        return 0, "\n".join(run.lines)


print(f"label: {sys.argv[1]}  abx: {cli.__file__}")
print(f"page innerText: {PAGE!r}")
for t in [" 4 spots", "Total: $45 ", "$45 ", "14 spots", " 14 spots", "Book now"]:
    code, out = wait(t)
    print(f"wait --text {t!r}: exit {code}  {out}")
