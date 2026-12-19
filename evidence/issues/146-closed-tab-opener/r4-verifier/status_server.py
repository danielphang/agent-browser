"""r4 verifier: a local page server that answers any path with `status=<code>` in its query with that HTTP status
(body unchanged), so a real page can come with HTTP 404 as a "no seats left" page can. Serves the first of the given
directories that holds the file. usage: status_server.py <port> <dir> [<dir> ...]"""
import http.server
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

PORT, DIRS = int(sys.argv[1]), [Path(d) for d in sys.argv[2:]]


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        u = urlsplit(s.path)
        f = next((d / u.path.lstrip("/") for d in DIRS if (d / u.path.lstrip("/")).is_file()), None)
        if f is None:
            s.send_response(404); s.end_headers(); return
        body = f.read_bytes()
        s.send_response(int(parse_qs(u.query).get("status", ["200"])[0]))
        s.send_header("Content-Type", "text/html; charset=utf-8")
        s.send_header("Content-Length", str(len(body)))
        s.end_headers()
        s.wfile.write(body)

    def log_message(s, *a):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
