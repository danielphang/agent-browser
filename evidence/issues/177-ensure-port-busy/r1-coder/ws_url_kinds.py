"""Branch: what chrome.ws_url returns or raises for each state of 127.0.0.1:<port>, incl. a full listen queue."""
import socket, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from abx import chrome

def outcome(port):
    t = time.monotonic()
    try:
        out = f"returns {chrome.ws_url(port)!r}"
    except Exception as e:
        out = f"raises {type(e).__name__}: {str(e)[:110]}"
    return f"{time.monotonic() - t:5.2f}s {out}"

def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

def serve(status, body):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(status); self.end_headers(); self.wfile.write(body)
        def log_message(self, *a): pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv.server_address[1]

def raw(handler):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(5)
    def loop():
        while True:
            c, _ = s.accept(); handler(c)
    threading.Thread(target=loop, daemon=True).start()
    return s.getsockname()[1]

print("refused         ", outcome(free_port()))
print("404             ", outcome(serve(404, b"nope")))
print("200 html        ", outcome(serve(200, b"<html></html>")))
print("200 json no key ", outcome(serve(200, b'{"Browser": "x"}')))
print("200 chrome json ", outcome(serve(200, b'{"webSocketDebuggerUrl": "ws://127.0.0.1/devtools/browser/x"}')))
s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen(5)
print("listen, no answer", outcome(s.getsockname()[1]))
print("accept + close  ", outcome(raw(lambda c: c.close())))
print("non-HTTP banner ", outcome(raw(lambda c: (c.sendall(b"SSH-2.0-OpenSSH_9.0\r\n"), time.sleep(0.1), c.close()))))
full = socket.socket(); full.bind(("127.0.0.1", 0)); full.listen(1)
port, held = full.getsockname()[1], []
for _ in range(400):  # fill the accept queue; then new SYNs go unanswered
    c = socket.socket(); c.settimeout(0.3)
    try:
        c.connect(("127.0.0.1", port)); held.append(c)
    except OSError as e:
        print(f"  queue full after {len(held)} connections ({type(e).__name__})"); break
print(f"  {len(held)} connections held, none accepted")
print("full listen queue", outcome(port))
print("port 99999      ", outcome(99999))
print("port 0          ", outcome(0))
