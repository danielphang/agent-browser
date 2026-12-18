"""#185 verifier probe (not a shipped test). Copied next to test_hung_page.py in an exported tree and run there.
Reuses its fixture and checks what the two tests do not: which CDP calls the fake saw (the timeout must come from the
page session, not the browser), that no helper process (lsappinfo/osascript/open/lsof) is started, and that the typed
text is in no file abx wrote anywhere under ABX_HOME (state, lock, runs)."""
import json
import subprocess

import pytest
from websockets.sync.server import ServerConnection

from test_hung_page import hung_page, run_abx  # noqa: F401  (fixture reused as is)


@pytest.fixture
def spy(monkeypatch):
    seen = {"procs": [], "cdp": []}
    for name in ("run", "Popen", "check_output", "call"):
        real = getattr(subprocess, name)
        monkeypatch.setattr(subprocess, name, lambda *a, _r=real, **k: (seen["procs"].append(a[0]), _r(*a, **k))[1])
    real_recv = ServerConnection.recv
    def recv(self, *a, **k):
        raw = real_recv(self, *a, **k)
        msg = json.loads(raw)
        seen["cdp"].append((msg["method"], msg.get("sessionId")))
        return raw
    monkeypatch.setattr(ServerConnection, "recv", recv)
    monkeypatch.setattr(ServerConnection, "__iter__", lambda self: iter(lambda: self.recv(), None))
    return seen


@pytest.mark.parametrize("argv", [["snapshot"], ["type", "e12", "hunter2 pw"]])
def test_probe(hung_page, spy, capsys, argv):
    code, out = run_abx(argv, capsys)
    files = sorted(p for p in hung_page.rglob("*") if p.is_file())
    leaks = [str(p.relative_to(hung_page)) for p in files if b"hunter2" in p.read_bytes()]
    print(f"PROBE argv={argv} exit={code} line1={out[0]!r}")
    print(f"PROBE cdp calls (method, sessionId)={spy['cdp']}")
    print(f"PROBE subprocesses={spy['procs']}")
    print(f"PROBE files under ABX_HOME={[str(p.relative_to(hung_page)) for p in files]}")
    print(f"PROBE files containing 'hunter2'={leaks}")
    assert code == 3 and not spy["procs"] and not leaks
    assert spy["cdp"][-1][1] == "S", "the call that timed out must be on the page session"
