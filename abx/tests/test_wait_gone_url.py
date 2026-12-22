"""#348: `wait --gone TEXT` waits until neither the page nor a listed frame has TEXT; `wait --url TEXT` waits until the
tab's url has TEXT, a history.pushState change included. Exactly one of --text, --gone and --url; anything else is a
usage error (exit 2). The fake Chrome runs each expression abx sends in node, on a page with no frame and no shadow
root that shows `before` until `at` seconds after it is made and `after` from then on; the real-Chrome proof is
stealth-check/t_abx.py on spinner.html."""
import asyncio
import json
import subprocess
import time

import pytest

from abx import cli
from abx.page import Tab

URL = "http://127.0.0.1:8771/spinner.html"
SORTED = URL + "?sort=price"
SEARCHING = "Flights from SFO\nSearching…\nSort by price"
RESULTS = "Flights from SFO\n3 flights\nSort by price"


class ChangingChrome:
    """The abx world of a page whose (url, text) is `before` until `at` seconds after this is made, then `after`."""

    def __init__(self, before, after=None, at=0.0):
        self.before, self.after, self.change = before, after or before, time.monotonic() + at

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 1}
        assert method == "Runtime.evaluate", method
        url, text = self.before if time.monotonic() < self.change else self.after
        page = (f"const location = {{href: {json.dumps(url)}}}, document = {{title: 'Flights', "
                f"body: {{innerText: {json.dumps(text)}}}, createRange: () => ({{}}), querySelectorAll: () => []}};")
        js = f"{page}\nprocess.stdout.write(JSON.stringify({params['expression']}));"
        out = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout
        return {"result": {"value": json.loads(out)}}


def wait(tmp_path, chrome, *argv):
    """`abx wait <argv>` on `chrome`'s page: (exit code, output, seconds it took)."""
    run = cli.Run(cli.parser().parse_args(["wait", *argv]), {"ABX_HOME": str(tmp_path)})
    run.tab = Tab(chrome, "T", "S")
    start = time.monotonic()
    try:
        asyncio.run(run.cmd_wait())
    except cli.Fail as e:
        return e.code, f"error: {e}", time.monotonic() - start
    return 0, "\n".join(run.lines), time.monotonic() - start


def test_wait_gone_returns_once_the_text_has_left_the_page(tmp_path):
    chrome = ChangingChrome((URL, SEARCHING), (URL, RESULTS), at=1.0)
    code, out, secs = wait(tmp_path, chrome, "--gone", "Searching…", "--timeout", "5")
    assert (code, out) == (0, f"url={URL} title=Flights")
    assert 1.0 <= secs < 3


def test_wait_gone_returns_at_once_when_the_text_is_not_on_the_page(tmp_path):
    code, out, secs = wait(tmp_path, ChangingChrome((URL, RESULTS)), "--gone", "Searching…", "--timeout", "5")
    assert (code, out) == (0, f"url={URL} title=Flights")
    assert secs < 1


def test_wait_gone_times_out_naming_the_text_still_on_the_page(tmp_path):
    code, out, _ = wait(tmp_path, ChangingChrome((URL, SEARCHING)), "--gone", "Searching…", "--timeout", "1")
    assert (code, out) == (1, 'error: timeout: "Searching…" still on the page after 1 s')


def test_wait_gone_matches_whitespace_as_wait_text_does(tmp_path):
    page = (URL, "Flights from SFO\nSearching for\tflights…")
    code, out, _ = wait(tmp_path, ChangingChrome(page), "--gone", "Searching for flights…", "--timeout", "1")
    assert (code, out) == (1, 'error: timeout: "Searching for flights…" still on the page after 1 s')


def test_wait_url_returns_once_a_pushstate_puts_the_text_in_the_url(tmp_path):
    chrome = ChangingChrome((URL, RESULTS), (SORTED, RESULTS), at=1.0)
    code, out, secs = wait(tmp_path, chrome, "--url", "sort=price", "--timeout", "5")
    assert (code, out) == (0, f"url={SORTED} title=Flights")
    assert 1.0 <= secs < 3


def test_wait_url_times_out_naming_the_url_the_tab_still_has(tmp_path):
    code, out, _ = wait(tmp_path, ChangingChrome((URL, RESULTS)), "--url", "sort=price", "--timeout", "1")
    assert (code, out) == (1, f'error: timeout: "sort=price" not in the url {URL} after 1 s')


def test_wait_url_reads_the_url_and_not_the_page_text(tmp_path):
    page = (URL, "Flights from SFO\nShare this search: spinner.html?sort=price")
    code, out, _ = wait(tmp_path, ChangingChrome(page), "--url", "sort=price", "--timeout", "1")
    assert (code, out) == (1, f'error: timeout: "sort=price" not in the url {URL} after 1 s')


@pytest.mark.parametrize("argv", [[], ["--text", "a", "--gone", "b"], ["--text", "a", "--url", "b"],
                                  ["--gone", "a", "--url", "b"], ["--text", "a", "--gone", "b", "--url", "c"],
                                  ["--timeout", "3"]])
def test_wait_needs_exactly_one_of_text_gone_and_url(argv):
    with pytest.raises(SystemExit) as e:
        cli.main(["wait", *argv])
    assert e.value.code == 2


@pytest.mark.parametrize("argv, args", [
    (["--text", "3 flights"], {"text": "3 flights", "timeout": 15.0}),
    (["--gone", "Searching…"], {"gone": "Searching…", "timeout": 15.0}),
    (["--url", "sort=price", "--timeout", "5"], {"url": "sort=price", "timeout": 5.0})])
def test_the_action_log_row_of_a_wait_names_only_the_option_given(tmp_path, argv, args):
    """In the action log, args.url is the url `open` was given; a wait's row has no null text, gone or url, which a
    reader of args.url took for a string (evidence/issues/348-wait-gone-url/r1-coder/integration-crash.txt)."""
    run = cli.Run(cli.parser().parse_args(["wait", *argv]), {"ABX_HOME": str(tmp_path)})
    cli.log_row(run, "ok", 0.0)
    (row,) = [json.loads(ln) for ln in next(tmp_path.glob("runs/*/actions.jsonl")).read_text().splitlines()]
    assert row["args"] == args
