"""#307 r1 coder: a proxy that refuses every request with 403 and logs it, one line per request:
`<time> <client port> <method> <target> Host=<host>`. Usage: python3 logging_proxy.py <port> <log file>"""
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT, LOG = int(sys.argv[1]), sys.argv[2]


class Refuse(BaseHTTPRequestHandler):
    def refuse(self):
        with open(LOG, "a") as f:
            f.write(f"{time.strftime('%T')} {self.client_address[1]} {self.command} {self.path} "
                    f"Host={self.headers.get('Host')}\n")
        self.send_error(403, "blocked by proxy")

    do_GET = do_POST = do_PUT = do_HEAD = do_DELETE = do_OPTIONS = do_CONNECT = refuse

    def log_message(self, *args):
        pass


ThreadingHTTPServer(("127.0.0.1", PORT), Refuse).serve_forever()
