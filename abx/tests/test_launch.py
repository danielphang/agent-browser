"""#177: abx launches Chrome only when nothing listens on the port. A local server stands in for whatever holds the
port. subprocess.run records every command abx runs and fakes the launch (`open`) and the front-app tools, so no
Chrome starts; lsof and ps run for real."""
import asyncio
import itertools
import json
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from contextlib import suppress
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from websockets.sync.server import serve as serve_websocket

from abx import cdp, chrome, cli

REAL_RUN = subprocess.run


class Calls(list):
    on_open = staticmethod(lambda: None)  # what the faked launch does, e.g. start a fake Chrome on the port


@pytest.fixture
def calls(monkeypatch):
    recorded = Calls()

    def run(argv, **kw):
        recorded.append(argv)
        if argv[0] == "open":
            recorded.on_open()
        if argv[0] in ("open", "lsappinfo", "osascript"):
            return subprocess.CompletedProcess(argv, 0, "", "")
        return REAL_RUN(argv, **kw)
    monkeypatch.setattr(subprocess, "run", run)
    return recorded


def launches(calls):
    return [argv for argv in calls if argv[0] == "open"]


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def serve(port, answer):
    """HTTP server on 127.0.0.1:`port`; answer(n) = (delay s, status, body) for its n-th request."""
    count = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            count.append(self.path)
            delay, status, body = answer(len(count))
            time.sleep(delay)
            with suppress(OSError):  # the client gave up waiting
                self.send_response(status)
                self.end_headers()
                self.wfile.write(body)

        def log_message(self, *a):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def stop(server):
    server.shutdown()
    server.server_close()


def devtools(port):
    """What Chrome's /json/version answers, and the websocket URL in it."""
    ws = f"ws://127.0.0.1:{port}/devtools/browser/fake"
    return json.dumps({"Browser": "Chrome/143.0.0.0", "webSocketDebuggerUrl": ws}).encode(), ws


def abx_snapshot(tmp_path, monkeypatch, capsys, port, profile):
    """`abx snapshot` on `port` with `profile`: (exit code, output line 1, seconds it took)."""
    monkeypatch.setattr(cli.sys, "platform", "darwin")
    monkeypatch.delenv("ABX_PROFILE_NAME", raising=False)
    monkeypatch.setenv("ABX_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("ABX_PORT", str(port))
    monkeypatch.setenv("ABX_PROFILE", str(profile))
    start = time.monotonic()
    with pytest.raises(SystemExit) as e:
        cli.main(["snapshot"])
    return e.value.code, capsys.readouterr().out.splitlines()[0], time.monotonic() - start


def lock(profile, pid):
    """Chrome's profile lock: a symlink to `<host>-<pid of the browser process>`."""
    profile.mkdir(exist_ok=True)
    (profile / "SingletonLock").symlink_to(f"{socket.gethostname()}-{pid}")


@pytest.mark.parametrize("status,body", [(404, b"File not found"), (200, b"<html>someone's dev server</html>")])
def test_a_port_held_by_another_program_fails_at_once_and_launches_nothing(tmp_path, monkeypatch, capsys, calls,
                                                                         status, body):
    """Measured in #177: with `python3 -m http.server` on the port, abx launched Chrome, failed after 15 s with
    `RuntimeError: Chrome did not open port`, and left that Chrome on the profile for every later command to trip on."""
    port = free_port()
    server = serve(port, lambda n: (0, status, body))
    try:
        code, line, took = abx_snapshot(tmp_path, monkeypatch, capsys, port, tmp_path / "profile")
    finally:
        stop(server)
    assert line.startswith(f"error: port {port} is in use by another program"), line
    assert f"pid {os.getpid()}" in line, line  # this test process runs the server, so it holds the port
    assert code == 1 and took < 5
    assert launches(calls) == []


@pytest.mark.parametrize("body", [b'{"webSocketDebuggerUrl": null}', b'{"webSocketDebuggerUrl": ""}', b"[]", b'"x"'])
def test_json_that_is_not_chromes_answer_is_a_port_held_by_another_program(tmp_path, monkeypatch, capsys, calls, body):
    """Chrome's /json/version always carries a websocket URL; a null one made abx launch Chrome onto the held port."""
    test_a_port_held_by_another_program_fails_at_once_and_launches_nothing(tmp_path, monkeypatch, capsys, calls, 200,
                                                                         body)


def test_a_chrome_slow_to_answer_is_waited_for_and_not_launched_again(calls):
    """Measured in #177: a Chrome paused for 3 s got a second launch, which opened a stray window in it."""
    port = free_port()
    body, ws = devtools(port)
    server = serve(port, lambda n: (1.5 if n == 1 else 0, 200, body))  # the first answer comes after abx's 1 s
    try:
        assert chrome.ensure(port, "/no/such/profile") == ws
    finally:
        stop(server)
    assert launches(calls) == []


def test_a_chrome_that_stopped_accepting_is_waited_for_and_not_launched_again(calls):
    """A Chrome paused long enough fills its listen queue, and macOS then resets new connections instead of letting
    them time out (evidence/issues/177-ensure-port-busy/r1-coder/ws-url-kinds.txt). It is still a slow Chrome."""
    port = free_port()
    body, ws = devtools(port)
    with socket.socket() as server:
        server.bind(("127.0.0.1", port))
        server.listen(1)
        queued = []
        with suppress(OSError):
            for _ in range(8):
                queued.append(socket.create_connection(("127.0.0.1", port), timeout=0.3))

        def resume():
            time.sleep(1.5)
            for c in queued:
                c.close()
            with suppress(OSError):
                while True:
                    conn, _ = server.accept()
                    with conn:
                        if conn.recv(65536):
                            conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n%s" % (len(body), body))
        threading.Thread(target=resume, daemon=True).start()
        assert chrome.ensure(port, "/no/such/profile") == ws
    assert launches(calls) == []


def test_a_program_that_hangs_up_without_answering_is_waited_for_and_not_launched(calls):
    """A listener that reads the request and closes the connection gives http.client.RemoteDisconnected, which is an
    HTTPException as well as an OSError. Nothing answered, so abx waits as for any other OSError (DECISIONS.md #177)."""
    port = free_port()
    body, ws = devtools(port)
    with socket.socket() as server:
        server.bind(("127.0.0.1", port))
        server.listen()

        def hang_up_twice_then_answer():
            with suppress(OSError):
                for n in itertools.count():
                    conn, _ = server.accept()
                    with conn:
                        if conn.recv(65536) and n >= 2:
                            conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\n\r\n%s" % (len(body), body))
        threading.Thread(target=hang_up_twice_then_answer, daemon=True).start()
        assert chrome.ensure(port, "/no/such/profile") == ws
    assert launches(calls) == []


def test_a_chrome_already_on_the_profile_fails_at_once_and_launches_nothing(tmp_path, monkeypatch, capsys, calls):
    """A Chrome on the profile that does not answer on the port (started without the flag, or one that found the
    port taken) gets any launch forwarded to it: a new window, and the port still closed."""
    profile = tmp_path / "profile"
    chrome_on_profile = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)",
                                          f"--user-data-dir={profile}"])
    try:
        lock(profile, chrome_on_profile.pid)
        code, line, took = abx_snapshot(tmp_path, monkeypatch, capsys, free_port(), profile)
    finally:
        chrome_on_profile.kill()
        chrome_on_profile.wait()
    assert line.startswith(f"error: Chrome pid {chrome_on_profile.pid} already runs profile {profile}"), line
    assert code == 1 and took < 5
    assert launches(calls) == []


@pytest.mark.parametrize("holder", ["exited", "another program"])
def test_a_stale_profile_lock_does_not_stop_the_launch(tmp_path, calls, holder):
    """Chrome leaves SingletonLock behind when it crashes, and its pid may since belong to another program."""
    if holder == "exited":
        gone = subprocess.Popen([sys.executable, "-c", ""])
        gone.wait()
        pid = gone.pid
    else:
        pid = os.getpid()
    profile = tmp_path / "profile"
    lock(profile, pid)
    port = free_port()
    body, ws = devtools(port)
    started = []
    calls.on_open = lambda: started.append(serve(port, lambda n: (0, 200, body)))
    try:
        assert chrome.ensure(port, profile) == ws
    finally:
        for server in started:
            stop(server)
    [launch] = launches(calls)
    assert f"--user-data-dir={profile}" in launch and f"--remote-debugging-port={port}" in launch


def test_a_chrome_still_starting_is_launched_once(tmp_path, calls):
    """A launched Chrome refuses connections for about 0.4 s before it answers (r1-coder/startup-probe.txt). A second
    launch in that time would find the first one's profile lock and fail, or open a stray window."""
    port = free_port()
    body, ws = devtools(port)
    started = []
    calls.on_open = lambda: threading.Timer(0.5, lambda: started.append(serve(port, lambda n: (0, 200, body)))).start()
    try:
        assert chrome.ensure(port, tmp_path / "profile") == ws
    finally:
        for server in started:
            stop(server)
    assert len(launches(calls)) == 1


@pytest.fixture(params=["closed", "refusing"])
def proxied_chrome(request, monkeypatch):
    """#281: a fake Chrome serving /json/version and a CDP websocket on one loopback port, with http_proxy and
    https_proxy naming a closed port or a proxy that refuses every request, and no no_proxy. Yields (port, ws URL).
    urlopen keeps the opener of its first call, with that call's proxies, for the life of the process; each abx
    command is a new process, so none is kept from an earlier test, nor left for a later one."""
    urllib.request.install_opener(None)
    proxy_port = free_port()
    proxy = serve(proxy_port, lambda n: (0, 403, b"blocked by proxy")) if request.param == "refusing" else None
    for name in ("no_proxy", "NO_PROXY"):
        monkeypatch.delenv(name, raising=False)
    for name in ("http_proxy", "https_proxy"):
        monkeypatch.setenv(name, f"http://127.0.0.1:{proxy_port}")

    def version(connection, req):
        if req.path == "/json/version":
            return connection.respond(HTTPStatus.OK, devtools(port)[0].decode())

    def answer(ws):
        for raw in ws:
            ws.send(json.dumps({"id": json.loads(raw)["id"], "result": {"targetInfos": []}}))

    with serve_websocket(answer, "127.0.0.1", 0, process_request=version) as server:
        port = server.socket.getsockname()[1]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        yield port, devtools(port)[1]
    urllib.request.install_opener(None)
    if proxy:
        stop(proxy)


def test_a_proxy_in_the_environment_does_not_hide_a_running_chrome(proxied_chrome, calls):
    """Measured in #281 on main: a refusing proxy made a healthy Chrome read as `port N is in use by another program`;
    a closed one read as nothing listening, so abx launched a second Chrome and failed after 15 s."""
    port, ws = proxied_chrome
    calls.on_open = lambda: pytest.fail("abx launched Chrome while one answers on the port")
    assert chrome.ensure(port, "/no/such/profile") == ws


def test_a_proxy_in_the_environment_does_not_stop_the_cdp_websocket(proxied_chrome):
    """Measured in #281 on main: websockets' connect sent `CONNECT 127.0.0.1:<port>` to the proxy and failed."""
    _, ws = proxied_chrome

    async def get_targets():
        browser = await cdp.CDP.connect(ws, timeout=2)
        try:
            return await browser.send("Target.getTargets")
        finally:
            await browser.close()
    assert asyncio.run(get_targets()) == {"targetInfos": []}
