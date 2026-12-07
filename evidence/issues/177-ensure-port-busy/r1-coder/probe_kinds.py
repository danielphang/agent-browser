import json, socket, sys, threading, time, urllib.request, urllib.error
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

def probe(port):
    t = time.monotonic()
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=1) as r:
            out = json.load(r)["webSocketDebuggerUrl"]
    except BaseException as e:
        out = f"{type(e).__module__}.{type(e).__name__} mro={[c.__name__ for c in type(e).__mro__][:5]} reason={getattr(e, 'reason', None)!r}"
    return f"{time.monotonic()-t:.2f}s {out}"

def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

def serve(status, body, ctype="text/html"):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(status); self.send_header("Content-Type", ctype); self.end_headers(); self.wfile.write(body)
        def log_message(self, *a): pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]

print(sys.version)
print("refused   ", probe(free_port()))
print("404       ", probe(serve(404, b"nope")))
print("200 html  ", probe(serve(200, b"<html></html>")))
print("200 json  ", probe(serve(200, b'{"Browser": "x"}', "application/json")))
s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(5)
print("listen-noaccept", probe(s.getsockname()[1]))
s2 = socket.socket(); s2.bind(("127.0.0.1", 0)); s2.listen(5)
def closer():
    while True:
        c, _ = s2.accept(); c.close()
threading.Thread(target=closer, daemon=True).start()
print("accept-close", probe(s2.getsockname()[1]))
s3 = socket.socket(); s3.bind(("127.0.0.1", 0)); s3.listen(5)
def banner():
    while True:
        c, _ = s3.accept(); c.sendall(b"SSH-2.0-OpenSSH_9.0\r\n"); time.sleep(0.1); c.close()
threading.Thread(target=banner, daemon=True).start()
print("ssh-banner", probe(s3.getsockname()[1]))
print("port 99999", probe(99999))
print("port 0    ", probe(0))
