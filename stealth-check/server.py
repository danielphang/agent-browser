import http.server, sys, os, json
LOG=sys.argv[2]
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=sys.argv[1],**k)
    def do_POST(s):
        n=int(s.headers.get('content-length',0)); b=s.rfile.read(n)
        open(LOG,'a').write(b.decode()+'\n'); s.send_response(204); s.end_headers()
    def log_message(s,*a): pass
# usage: server.py <wwwdir> <logfile> [port]   (port defaults to 8765)
PORT=int(sys.argv[3]) if len(sys.argv)>3 else 8765
http.server.ThreadingHTTPServer(('127.0.0.1',PORT),H).serve_forever()
