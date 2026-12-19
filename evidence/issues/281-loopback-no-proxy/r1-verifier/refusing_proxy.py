"""A local proxy that refuses everything (403 to GET and CONNECT) and logs one line per request to argv[2].
argv[1] = port. Used by real-chrome-403.sh."""
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

port, log = int(sys.argv[1]), sys.argv[2]


class Proxy(BaseHTTPRequestHandler):
    def _deny(self):
        with open(log, "a") as f:
            f.write(f"{self.command} {self.path}\n")
        self.send_response(403)
        self.end_headers()

    do_GET = do_POST = do_CONNECT = _deny

    def log_message(self, *a):
        pass


ThreadingHTTPServer(("127.0.0.1", port), Proxy).serve_forever()
