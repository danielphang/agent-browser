"""#177 r2 verifier: chrome.ensure against local HTTP listeners for the fix wave's ws_url change (V1, V2), plus the
boundaries its new `isinstance(url, str) and url` check draws. No Chrome is started: subprocess.run is wrapped so
`open` is recorded and skipped (lsof/ps run for real).
Usage: uv run --project <abx dir> python edge_probe2.py"""
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from abx import chrome

CASES = {  # name: (body, Content-Length to send or None for the true length)
    "json-null-url": (b'{"webSocketDebuggerUrl": null}', None),  # V1
    "json-empty-url": (b'{"webSocketDebuggerUrl": ""}', None),  # V1
    "json-array": (b"[]", None),  # V2
    "json-string": (b'"x"', None),  # V2
    "json-number-url": (b'{"webSocketDebuggerUrl": 5}', None),  # new boundary: non-string, truthy
    "json-list-url": (b'{"webSocketDebuggerUrl": ["ws://x"]}', None),  # new boundary: non-string, truthy
    "json-no-key": (b"{}", None),  # KeyError path, unchanged
    "truncated": (b'{"webSocketDebuggerUrl": "ws://127.0.0.1/devtools/browser/x"}', 500),  # IncompleteRead
    "chrome-like": (b'{"Browser": "Chrome/1", "webSocketDebuggerUrl": "ws://127.0.0.1:1/devtools/browser/abc"}',
                    None),  # must still be returned, no launch
}


def http_server(body, length):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(length or len(body)))
            self.end_headers()
            self.wfile.write(body)
            self.wfile.flush()
            self.close_connection = True

        def log_message(self, *a):
            pass

    s = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s.server_address[1]


calls = []
real_run = subprocess.run


def recording_run(argv, *a, **k):
    calls.append(argv[0])
    if argv[0] == "open":
        return subprocess.CompletedProcess(argv, 0, "", "")
    return real_run(argv, *a, **k)


subprocess.run = recording_run

for case, (body, length) in CASES.items():
    port = http_server(body, length)
    calls.clear()
    t = time.monotonic()
    try:
        result = f"returned {chrome.ensure(port, '/nonexistent/abx177-profile')!r}"
    except Exception as e:
        result = f"raised {type(e).__module__}.{type(e).__name__}: {str(e)[:110]}"
    print(f"case={case} elapsed={time.monotonic() - t:.2f}s open_calls={calls.count('open')}")
    print(f"  {result}")
