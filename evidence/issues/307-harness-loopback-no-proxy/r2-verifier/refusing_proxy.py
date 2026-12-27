"""#307 r1 verifier: a proxy that logs every TCP connection it accepts, then every request line, and answers 403.
Usage: python3 refusing_proxy.py <port> <log file>. Log lines: `<time> accept <client port>` and
`<time> <client port> <method> <target> Host=<host>`."""
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT, LOG = int(sys.argv[1]), sys.argv[2]


def log(line):
    with open(LOG, "a") as f:
        f.write(f"{time.strftime('%T')} {line}\n")


class Refuse(BaseHTTPRequestHandler):
    def setup(self):
        log(f"accept {self.client_address[1]}")
        super().setup()

    def refuse(self):
        log(f"{self.client_address[1]} {self.command} {self.path} Host={self.headers.get('Host')}")
        self.send_error(403, "blocked by proxy")

    do_GET = do_POST = do_PUT = do_HEAD = do_DELETE = do_OPTIONS = do_CONNECT = refuse

    def log_message(self, *args):
        pass


ThreadingHTTPServer(("127.0.0.1", PORT), Refuse).serve_forever()
