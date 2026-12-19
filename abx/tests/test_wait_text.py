"""#273: `wait --text` counts any run of whitespace as one space, so a string copied from `snapshot` (names printed with
one space between words) or from `text` (U+00A0 and tabs printed raw) is found. The fake Chrome runs each expression
abx sends in node, on a page whose visible text is PAGE; the real-Chrome proof is stealth-check/t_abx.py on
spaces.html."""
import asyncio
import json
import subprocess

import pytest

from abx import cli
from abx.page import Tab

URL = "http://127.0.0.1:8771/spaces.html"
# document.body.innerText of stealth-check/www/spaces.html in Chrome: evidence/issues/273-wait-text-whitespace/
# r1-coder/repro-main.txt, `text repr:`
PAGE = "Tee times\nMonday\n\nPrice: $45 · 4 spots\n\nBook\nnow\n7:05 AM\t$45"


class NodeChrome:
    """The abx world of a page with PAGE as its text, no frame and no shadow root."""

    async def send(self, method, params=None, *, session_id=None, timeout=None):
        if method == "Page.createIsolatedWorld":
            return {"executionContextId": 1}
        assert method == "Runtime.evaluate", method
        page = (f"const location = {{href: {json.dumps(URL)}}}, document = {{title: 'Spaces', "
                f"body: {{innerText: {json.dumps(PAGE)}}}, createRange: () => ({{}}), querySelectorAll: () => []}};")
        js = f"{page}\nprocess.stdout.write(JSON.stringify({params['expression']}));"
        out = subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout
        return {"result": {"value": json.loads(out)}}


def wait(tmp_path, text):
    """`abx wait --text <text> --timeout 1`: (exit code, output)."""
    run = cli.Run(cli.parser().parse_args(["wait", "--text", text, "--timeout", "1"]), {"ABX_HOME": str(tmp_path)})
    run.tab = Tab(NodeChrome(), "T", "S")
    try:
        asyncio.run(run.cmd_wait())
    except cli.Fail as e:
        return e.code, f"error: {e}"
    return 0, "\n".join(run.lines)


@pytest.mark.parametrize("text", ["Tee times Monday", "Price: $45 · 4 spots", "Price: $45", "Book now", "7:05 AM $45"])
def test_wait_finds_text_as_snapshot_prints_it(tmp_path, text):
    assert wait(tmp_path, text) == (0, f"url={URL} title=Spaces")


@pytest.mark.parametrize("text", ["Price: $45", "7:05 AM\t$45", "Book\nnow", "Book  \n now"])
def test_wait_finds_text_with_other_whitespace_between_the_words(tmp_path, text):
    assert wait(tmp_path, text) == (0, f"url={URL} title=Spaces")


@pytest.mark.parametrize("text", ["\nTee times Monday", "7:05 AM $45\n"])
def test_wait_finds_text_copied_with_a_line_break_at_the_page_edge(tmp_path, text):
    assert wait(tmp_path, text) == (0, f"url={URL} title=Spaces")


@pytest.mark.parametrize("text", ["Price: $46", "Booknow", "7:05 AM $45 Book"])
def test_wait_still_times_out_on_text_not_on_the_page(tmp_path, text):
    assert wait(tmp_path, text) == (1, f"error: timeout: text {text!r} not on the page after 1 s")


# Two paragraphs of evidence/issues/273-wait-text-whitespace/r1-verifier/edges.html as Chrome's innerText gives them
# (r1-verifier/repro-main.txt, `text repr:`): U+FEFF is whitespace to JS but not to Python, U+001F the other way round.
EDGES = "Gift\ufeffcard\n\nUnit\x1fsep"


@pytest.mark.parametrize("text", ["Gift\ufeffcard", "Unit\x1fsep"])
def test_wait_finds_the_page_text_itself_across_u_feff_and_u_001f(tmp_path, monkeypatch, text):
    monkeypatch.setitem(globals(), "PAGE", EDGES)
    assert wait(tmp_path, text) == (0, f"url={URL} title=Spaces")


@pytest.mark.parametrize("text", ["$4 ", " 45"])
def test_wait_keeps_a_space_typed_at_the_edge_so_a_longer_word_does_not_match(tmp_path, text):
    assert wait(tmp_path, text) == (1, f"error: timeout: text {text!r} not on the page after 1 s")


@pytest.mark.parametrize("text", ["Book now ", " Price: $45 "])
def test_wait_finds_text_with_a_space_typed_at_the_edge_where_the_page_has_one(tmp_path, text):
    assert wait(tmp_path, text) == (0, f"url={URL} title=Spaces")
