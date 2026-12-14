"""Serveur local facultatif. Seules la démo autonome et la recherche sont exposées."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import argparse
import json
from threading import BoundedSemaphore
from credit.engine import ROOT, CASES
from credit.workflow import workflow, ask

SLOT=BoundedSemaphore(1)


class Demo(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send(self, body, status=200, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("X-Frame-Options","DENY")
        self.end_headers()
        self.wfile.write(body)

    def valid_host(self):
        return self.headers.get('Host') == self.server.hostport

    def do_GET(self):
        if not self.valid_host() or self.path not in ('/','/index.html'):
            return self.send(b'{}',404)
        html=(ROOT/'docs/index.html').read_text(encoding='utf8')
        mode='local' if self.server.llm else 'search'
        self.send(html.replace('data-mode="replay"',f'data-mode="{mode}"',1).encode(),200,"text/html")

    def do_POST(self):
        if self.path!='/ask' or not self.valid_host() or self.headers.get('Origin')!='http://'+self.server.hostport:
            return self.send(b'{}',403)
        if self.headers.get_content_type()!='application/json':
            return self.send(b'{}',415)
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<=2048:
                raise ValueError
            item=json.loads(self.rfile.read(n))
            cid,q=item['case_id'],item['query']
            if cid not in CASES or not isinstance(q,str) or not 3<=len(q.strip())<=260:
                raise ValueError
        except (ValueError,TypeError,KeyError):
            return self.send(b'{}',400)
        if not SLOT.acquire(blocking=False):
            return self.send(b'{}',429)
        try:
            reply=ask(self.server.graph,cid,q)
        finally:
            SLOT.release()
        self.send(json.dumps(reply,ensure_ascii=False).encode())


def create_server(port=8765, generate=None):
    server=ThreadingHTTPServer(('127.0.0.1',port),Demo)
    server.hostport=f"127.0.0.1:{server.server_port}"
    server.graph=workflow(generate)
    server.llm=generate is not None
    return server


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--llm', action='store_true', help='Utiliser le modèle local (voir docs/modele.md)')
    args=parser.parse_args()
    model=None
    if args.llm:
        from credit.local import generate
        model=generate
    with create_server(generate=model) as server:
        print(f"Ouvrir http://{server.hostport}/ puis Ctrl+C pour arrêter.",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
