"""#177 r1 verifier: chrome.ensure against local listeners the tests do not cover. No Chrome is started:
subprocess.run is wrapped so `open` is recorded and skipped (lsof/ps run for real).
Usage: uv run --project <abx dir> python edge_probe.py <case>..."""
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from abx import chrome

BODIES = {"json-array": b"[]", "json-string": b'"x"', "json-null-url": b'{"webSocketDebuggerUrl": null}'}


def http_server(body):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    s = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_address[1]


def accept_and_close():
    """Accepts every connection and closes it without a byte: http.client raises RemoteDisconnected."""
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(16)

    def loop():
        while True:
            c, _ = srv.accept()
            c.close()

    threading.Thread(target=loop, daemon=True).start()
    return srv.getsockname()[1]


calls = []
real_run = subprocess.run


def recording_run(argv, *a, **k):
    calls.append(argv[0])
    if argv[0] == "open":
        return subprocess.CompletedProcess(argv, 0, "", "")
    return real_run(argv, *a, **k)


subprocess.run = recording_run

for case in sys.argv[1:]:
    port = accept_and_close() if case == "accept-close" else http_server(BODIES[case])
    calls.clear()
    t = time.monotonic()
    try:
        result = f"returned {chrome.ensure(port, '/nonexistent/abx177-profile')!r}"
    except Exception as e:
        result = f"raised {type(e).__module__}.{type(e).__name__}: {e}"
    print(f"case={case} port={port} elapsed={time.monotonic() - t:.2f}s open_calls={calls.count('open')}")
    print(f"  {result}")
