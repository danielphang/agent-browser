"""Verifier r2 for #4: code-level reproduction of two paths the round-2 fix (cli.py close()/attach()) handles wrongly.

Drives the real cli.Run.close()/attach() and the real chrome.restore_front()/should_restore(); only the OS probes
(frontmost, chrome_pid) and subprocess.run (the activation call) are faked, so no browser or screen is needed.
Run: cd abx && uv run python ../evidence/issues/4-prove-focus-restore/r2-verifier/repro_paths.py
"""
import asyncio, json, sys, tempfile
from pathlib import Path
from abx import cli, chrome

TERM, CHROME = (69992, "com.mitchellh.ghostty"), (4417, "com.google.Chrome")
calls, FRONT = [], [TERM]


class FakeCDP:
    def __init__(self, pages): self.pages = pages
    async def send(self, method, params=None, **kw): return {"targetInfos": self.pages}
    async def attach(self, tid): return "S-" + tid
    async def close(self): pass


class FakeTab:
    def __init__(self, cdp, tid, sid, mouse=None): self.target_id, self.mouse = tid, mouse
    async def location(self): return "http://x/", "x"


def page(tid, opener=None): return {"targetId": tid, "type": "page", "url": "http://x/", "openerId": opener}


cli.Tab = FakeTab
chrome.frontmost = lambda: FRONT[0]
chrome.chrome_pid = lambda port: CHROME[0]
chrome.subprocess.run = lambda argv, **kw: calls.append(argv)
chrome.time.sleep = lambda s: None


def run(home, pages, front):
    FRONT[0] = front
    r = cli.Run(cli.parser().parse_args(["snapshot"]), {"ABX_HOME": str(home), "ABX_PORT": "9335"})
    r.state_path.parent.mkdir(parents=True, exist_ok=True)
    try: r.state = json.loads(r.state_path.read_text())
    except OSError: r.state = {"targetId": "A"}
    r.cdp = FakeCDP(pages)
    return r


ok = True
# P1: hand-off / user takes over the agent window. Command 1 ends with the terminal frontmost (recorded as `front`).
# The user then switches to the agent Chrome on purpose (e.g. to log in after exit 3) and the page opens a popup
# (OAuth "Sign in with ..." window). The agent's next command adopts the popup and activates the terminal,
# pulling the user out of the window they are typing in.
with tempfile.TemporaryDirectory() as h:
    calls.clear()
    asyncio.run(run(h, [page("A")], TERM).close())
    print("P1 state after cmd1:", Path(h, "agents/main.json").read_text())
    r = run(h, [page("A"), page("POPUP", opener="A")], CHROME)  # user is in the agent Chrome now
    asyncio.run(r.attach())
    print("P1 frontmost at cmd2 start:", CHROME, "| adopted:", r.tab.target_id, "| activation calls:", calls)
    p1 = bool(calls) and all(c == ["open", "-b", TERM[1]] for c in calls)  # 2 calls here: the fake front never changes, so restore_front retries once
    print("P1", "REPRODUCED: abx activates the terminal while the user is in the agent window" if p1 else "not reproduced")
    ok &= p1

# P2: the late popup lands while a non-act command runs (agent does `click` then `wait --text ...`, which takes > 3 s).
# cmd_wait has no restore (only act() does), so Chrome is frontmost when close() runs: close records front=Chrome
# and puts the popup in `seen`. The next command neither adopts the popup nor restores: Chrome keeps the front,
# contrary to DECISIONS.md "takes the front until the next abx command; that command ... re-activates".
with tempfile.TemporaryDirectory() as h:
    calls.clear()
    asyncio.run(run(h, [page("A"), page("POPUP", opener="A")], CHROME).close())  # end of `wait`, Chrome front
    print("P2 state after wait:", Path(h, "agents/main.json").read_text())
    r = run(h, [page("A"), page("POPUP", opener="A")], CHROME)
    asyncio.run(r.attach())
    print("P2 adopted:", r.tab.target_id, "| activation calls:", calls)
    p2 = r.tab.target_id == "A" and calls == []
    print("P2", "REPRODUCED: no adoption, no restore; Chrome keeps the front" if p2 else "not reproduced")
    ok &= p2
sys.exit(0 if ok else 1)
