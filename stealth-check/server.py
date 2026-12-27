import http.server, sys, os, json, time
LOG=sys.argv[2]
HDRLOG=sys.argv[4] if len(sys.argv)>4 else None
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(s,*a,**k): super().__init__(*a,directory=sys.argv[1],**k)
    def do_GET(s):
        if HDRLOG:  # request headers in the order sent (TELLS B8: open vs link click vs typed URL)
            open(HDRLOG,'a').write(json.dumps({'wall':int(time.time()*1000),'path':s.path,'headers':list(s.headers.items())})+'\n')
        if 'nostore' in s.path:
            time.sleep(2)
        super().do_GET()
    def end_headers(s):  # #290: a .csv is a file to save, never from Chrome's cache, as a bank statement is
        if s.path.split('?')[0].endswith('.csv'):
            s.send_header('Content-Disposition','attachment'); s.send_header('Cache-Control','no-store')
        if 'nostore' in s.path: s.send_header('Cache-Control','no-store')
        super().end_headers()
    def do_POST(s):
        n=int(s.headers.get('content-length',0)); b=s.rfile.read(n)
        open(LOG,'a').write(b.decode()+'\n'); s.send_response(204); s.end_headers()
    def log_message(s,*a): pass
# usage: server.py <wwwdir> <logfile> [port] [headerlog]   (port defaults to 8765; headerlog: one JSON line per GET)
# A URL holding `nostore` is answered after 2 s with Cache-Control: no-store (#171, www/back.html).
PORT=int(sys.argv[3]) if len(sys.argv)>3 else 8765
http.server.ThreadingHTTPServer(('127.0.0.1',PORT),H).serve_forever()
