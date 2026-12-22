"""Timeout lines of wait --text vs --gone for a value with a double quote and a newline (unit fake from
abx/tests/test_wait_gone_url.py; node runs the page expressions)."""
import sys
sys.path.insert(0, "tests")
from pathlib import Path
import tempfile
from test_wait_gone_url import ChangingChrome, wait, URL

page = (URL, 'Flights\nSay "hi"\nnow')
for opt, val in (("--text", 'Say "bye"\nnow'), ("--gone", 'Say "hi"\nnow')):
    with tempfile.TemporaryDirectory() as d:
        code, out, _ = wait(Path(d), ChangingChrome(page), opt, val, "--timeout", "0.5")
        print(opt, code, repr(out))
