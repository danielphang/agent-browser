"""#175, V1 and V2 on a fake clock, calling Pacer.response as Run.act and check_status call it: paced domain, landed
status and domain, the act's kind, and the HTTP status of the page the tab showed before the act (start_status). An
older Pacer gets only the arguments it takes, as its own cli passed them.
Usage: python3 -I flows.py <dir holding the abx package>"""
import inspect
import random
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from abx.pace import Pacer


class Tab:
    def __init__(self, path):
        self.t = [1e9]
        self.p = Pacer(path, clock=lambda: self.t[0], sleep=lambda s: None, rng=random.Random(0), env={})
        self.takes = inspect.signature(self.p.response).parameters
        self.page = 0

    def act(self, kind, paced, status, landed):
        kw = {k: v for k, v in (("kind", kind), ("start_status", self.page)) if k in self.takes}
        w = self.p.response(paced, status, landed, **kw)
        self.page = status
        self.t[0] += w + 10
        return round(w)

    def backoff(self):
        with self.p._state() as st:
            return st.get("backoff")


def tab():
    return Tab(Path(tempfile.mkdtemp()) / "pacing.json")


def issue_175_open():
    t = tab()
    t.act("open", "b.com", 429, "b.com")
    t.act("act", "b.com", 200, "a.com")
    w = t.act("open", "b.com", 429, "b.com")
    return f"second 429 waits {w} s (240-288 expected): {'PASS' if 240 <= w <= 288 else 'FAIL'}"


def issue_175_click():
    t = tab()
    t.page = 200
    t.act("act", "a.com", 429, "b.com")
    t.act("act", "b.com", 200, "a.com")
    w = t.act("act", "a.com", 429, "b.com")
    return f"second 429 waits {w} s (240-288 expected): {'PASS' if 240 <= w <= 288 else 'FAIL'}"


def v1_open_redirects():
    t, waits = tab(), []
    for _ in range(7):
        waits.append(t.act("open", "twitter.com", 429, "x.com"))
        t.act("open", "twitter.com", 200, "x.com")
        t.t[0] += 3600
    return f"429 waits per cycle = {waits}; backoff after = {t.backoff()}"


def v2_new_tab_results():
    t, waits = tab(), []
    for i in range(7):
        t.page = 200
        waits.append(t.act("act", "list.com", 429, f"busy{i}.com"))
        t.page = 200
        t.act("act", "list.com", 200, f"ok{i}.com")
        t.t[0] += 3600
    return f"429 waits per cycle = {waits}; backoff after = {t.backoff()}"


print(f"abx at {sys.argv[1]}; Pacer.response takes {list(inspect.signature(Pacer.response).parameters)[1:]}")
for flow in (issue_175_open, issue_175_click, v1_open_redirects, v2_new_tab_results):
    print(f"{flow.__name__}: {flow()}")
