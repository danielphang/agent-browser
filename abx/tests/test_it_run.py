"""#456: how a stealth-check/t_abx.py run starts and stops. `--only` runs the named check functions alone and prints the
seconds each took; a taken port among the ten web ports the run uses stops it before any abx command; a run stopped
with SIGTERM leaves nothing listening."""
import importlib.util
import os
import random
import re
import signal
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path

import pytest

HARNESS = Path(__file__).resolve().parents[2] / "stealth-check" / "t_abx.py"


def free(port):
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def listening(port):
    with socket.socket() as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


@contextmanager
def taken(host, port):
    with socket.create_server((host, port), family=socket.AF_INET6 if ":" in host else socket.AF_INET):
        yield


@pytest.fixture
def ports():
    """(web port, CDP port): the web port and the 20 above it are free; the CDP port is 20 above the web port."""
    while True:
        web = random.randrange(20000, 40000)
        if all(free(p) for p in range(web, web + 21)):
            return web, web + 20


@pytest.fixture
def load(tmp_path, monkeypatch):
    """A fresh copy of the harness module on the given ports, scratch dirs under tmp_path. Each abx command it would run
    is recorded and fails without starting anything, so no Chrome starts."""
    def load(ports, *argv):
        web, cdp = ports
        monkeypatch.setattr(sys, "argv", [str(HARNESS), *argv])
        monkeypatch.setenv("ABX_IT_BASE", str(tmp_path))
        monkeypatch.setenv("ABX_IT_WEB_PORT", str(web))
        monkeypatch.setenv("ABX_IT_CDP_PORT", str(cdp))
        spec = importlib.util.spec_from_file_location("t_abx_under_test", HARNESS)
        t = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(t)
        monkeypatch.setattr(t.chrome, "frontmost", lambda: (None, None))
        t.abx_calls = []
        monkeypatch.setattr(t, "abx", lambda *a, **k: t.abx_calls.append(a) or t.R(a, 1, "", "", 0.0, 0.0))
        return t
    return load


@pytest.fixture(autouse=True)
def sigterm_handler_restored():
    handler = signal.getsignal(signal.SIGTERM)
    yield
    signal.signal(signal.SIGTERM, handler)


def fake_check(t, ran, name, ok, secs):
    def run():
        ran.append(name)
        time.sleep(secs)
        t.check(f"fake: {name}", ok)
    return run


def seconds(out, name):
    return float(re.search(rf"^INFO {name}\b.*?(\d+\.\d+) s\b", out, re.M).group(1))


@pytest.mark.parametrize("drag_ok, rc", [(True, 0), (False, 1)])
def test_only_runs_the_named_checks_alone_in_order_and_prints_their_seconds(load, ports, monkeypatch, capsys, drag_ok,
                                                                           rc):
    t = load(ports, "--only", "check_wait_popup,check_drag")
    ran = []
    monkeypatch.setattr(t, "check_wait_popup", fake_check(t, ran, "check_wait_popup", True, 0.4))
    monkeypatch.setattr(t, "check_drag", fake_check(t, ran, "check_drag", drag_ok, 0.0))
    assert t.main() == rc
    out = capsys.readouterr().out
    assert ran == ["check_wait_popup", "check_drag"] and t.abx_calls == []
    assert [(st, n) for st, n, *_ in t.RESULTS if n.startswith("fake: ")] == [
        ("PASS", "fake: check_wait_popup"), ("PASS" if drag_ok else "FAIL", "fake: check_drag")]
    assert [n for st, n, *_ in t.RESULTS if st == "FAIL"] == ([] if drag_ok else ["fake: check_drag"])
    assert seconds(out, "check_wait_popup") >= 0.4 and seconds(out, "check_drag") < 0.3


@pytest.mark.parametrize("name", ["check_nope", "port_open"])
def test_only_refuses_a_name_that_is_no_check_function(load, ports, monkeypatch, capsys, name):
    t = load(ports, "--only", f"check_wait_popup,{name}")
    ran = []
    monkeypatch.setattr(t, "check_wait_popup", fake_check(t, ran, "check_wait_popup", True, 0.0))
    assert t.main() == 2
    out = capsys.readouterr().out
    assert re.search(rf"^SETUP ERROR: .*\b{name}\b", out, re.M), out
    assert ran == [] and t.abx_calls == []


def test_only_with_an_empty_name_list_is_refused(load, ports, capsys):
    t = load(ports, "--only", "")
    assert t.main() == 2
    assert re.search(r"^SETUP ERROR: --only\b", capsys.readouterr().out, re.M)
    assert t.abx_calls == []


@pytest.mark.parametrize("offset, host", [(0, "127.0.0.1"), (3, "::1"), (9, "127.0.0.1")])
def test_a_taken_web_port_stops_the_run_before_any_abx_command(load, ports, capsys, offset, host):
    t = load(ports)
    port = ports[0] + offset
    with taken(host, port):
        rc = t.main()
    out = capsys.readouterr().out
    assert rc == 2
    assert re.search(rf"^SETUP ERROR: .*\b{port}\b", out, re.M), out
    assert t.abx_calls == []


def test_the_port_above_the_ten_web_ports_does_not_stop_the_run(load, ports, capsys):
    t = load(ports)
    with taken("127.0.0.1", ports[0] + 10):
        t.main()
    assert "SETUP ERROR" not in capsys.readouterr().out
    assert t.abx_calls[:1] == [("open", t.BASE + "/index.html?tag=it")]


def test_a_cdp_port_among_the_ten_web_ports_is_refused(load, ports):
    web, _ = ports
    with pytest.raises(AssertionError, match="refusing CDP port"):
        load((web, web + 9))


# A run in progress: the probe server is up and a stand-in Chrome, started the way abx starts Chrome (its own session,
# --user-data-dir on its command line), listens on the CDP port. The driver prints "ready", then waits to be stopped.
CHROME = "import socket, sys, time; s = socket.create_server(('127.0.0.1', int(sys.argv[1]))); time.sleep(120)"
DRIVER = f"""
import importlib.util, subprocess, sys, time
harness = sys.argv[1]
sys.argv = [harness]
spec = importlib.util.spec_from_file_location("t_abx", harness)
t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)
t.chrome.frontmost = lambda: (None, None)

def run_checks():
    subprocess.Popen([sys.executable, "-c", {CHROME!r}, str(t.CDP_PORT), f"--user-data-dir={{t.PROFILE}}"],
                     start_new_session=True)
    while not t.port_open(t.CDP_PORT):
        time.sleep(0.05)
    print("ready", flush=True)
    time.sleep(120)

t.run_checks = run_checks
sys.exit(t.main())
"""


def test_a_run_stopped_with_sigterm_leaves_nothing_listening(tmp_path, ports):
    web, cdp = ports
    env = dict(os.environ, ABX_IT_BASE=str(tmp_path), ABX_IT_WEB_PORT=str(web), ABX_IT_CDP_PORT=str(cdp))
    p = subprocess.Popen([sys.executable, "-c", DRIVER, str(HARNESS)], env=env, stdout=subprocess.PIPE, text=True)
    try:
        assert "ready\n" in iter(p.stdout.readline, "")
        assert listening(web) and listening(cdp)
        p.send_signal(signal.SIGTERM)
        rc = p.wait(timeout=20)
        end = time.time() + 2
        while (listening(web) or listening(cdp)) and time.time() < end:
            time.sleep(0.1)
        assert (rc, [port for port in (web, cdp) if listening(port)]) == (128 + signal.SIGTERM, [])
    finally:
        p.kill()
        subprocess.run(["pkill", "-9", "-f", str(tmp_path)], capture_output=True)


CHROME_SLOW_TO_QUIT = "import signal; signal.signal(signal.SIGTERM, signal.SIG_IGN); " + CHROME
DRIVER_WITH_OUT = DRIVER.replace("sys.argv = [harness]", "sys.argv = [harness, '--out', sys.argv[2]]").replace(
    repr(CHROME), repr(CHROME_SLOW_TO_QUIT))


def test_a_second_sigterm_during_the_cleanup_still_stops_chrome_and_copies_the_out_files(tmp_path, ports):
    web, cdp = ports
    out = tmp_path / "out"
    env = dict(os.environ, ABX_IT_BASE=str(tmp_path), ABX_IT_WEB_PORT=str(web), ABX_IT_CDP_PORT=str(cdp))
    p = subprocess.Popen([sys.executable, "-c", DRIVER_WITH_OUT, str(HARNESS), str(out)], env=env,
                         stdout=subprocess.PIPE, text=True)
    try:
        assert "ready\n" in iter(p.stdout.readline, "")
        p.send_signal(signal.SIGTERM)
        end = time.time() + 10
        while listening(web) and time.time() < end:
            time.sleep(0.05)
        p.send_signal(signal.SIGTERM)
        rc = p.wait(timeout=20)
        end = time.time() + 2
        while listening(cdp) and time.time() < end:
            time.sleep(0.1)
        assert (rc, [port for port in (web, cdp) if listening(port)]) == (128 + signal.SIGTERM, [])
        assert sorted(f.name for f in out.iterdir()) == ["focus-samples.json", "headers.jsonl", "probe-abx.jsonl",
                                                          "results.json", "transcript.txt"]
    finally:
        p.kill()
        subprocess.run(["pkill", "-9", "-f", str(tmp_path)], capture_output=True)
