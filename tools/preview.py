#!/usr/bin/env python3
"""Local clean-URL server. Serves only the reconstructed export."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit, unquote
from pathlib import Path
import argparse, mimetypes, re

class Preview(BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*args):pass
    def do_HEAD(self):self.do_GET()
    def do_GET(self):
        u=urlsplit(self.path)
        path=unquote(u.path)
        root=self.server.root
        if not re.fullmatch(r'/[a-zA-Z0-9/._-]*',path) or '..' in path.split('/') or '//' in path:
            self.send_error(400);return
        f=(root/path.lstrip('/')).resolve()
        if root!=f and root not in f.parents:
            self.send_error(403);return
        if f.is_dir() and (f/'index.html').is_file():
            if path!='/' and path.endswith('/'):
                self.send_response(308)
                self.send_header('Location',path.rstrip('/')+('?' + u.query if u.query else ''))
                self.send_header('Content-Length','0')
                self.end_headers();return
            f=f/'index.html'
        status=200
        if not f.is_file() or path.endswith('/index.html'):
            f=root/'404.html'
            status=404
        data=f.read_bytes()
        typ={'.woff2':'font/woff2','.js':'text/javascript','.webp':'image/webp'}.get(f.suffix) or mimetypes.guess_type(str(f))[0] or 'application/octet-stream'
        self.send_response(status)
        self.send_header('Content-Type',typ+('; charset=utf-8' if typ.startswith('text/') else ''))
        self.send_header('Content-Length',str(len(data)))
        self.send_header('X-Robots-Tag','noindex, nofollow')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        if self.command=='GET':self.wfile.write(data)

def server(root,port=0):
    root=root.resolve()
    if not all((root/name).is_file() for name in ('local/ui.js','index.html','404.html')):
        raise SystemExit('Run python3 project/build.py --out dist first. Serve only the export.')
    ThreadingHTTPServer.request_queue_size=128
    s=ThreadingHTTPServer(('127.0.0.1',port),Preview);s.root=root
    return s
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1]/'dist')
    p.add_argument('--port',type=int,default=18192)
    args=p.parse_args()
    with server(args.root,args.port) as s:
        print('Preview http://127.0.0.1:%s/  •  Ctrl+C to stop'%s.server_port,flush=True)
        try:s.serve_forever()
        except KeyboardInterrupt:pass
