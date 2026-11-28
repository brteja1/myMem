"""R7: loopback-only, read-only HTTP graph projection."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from .store import Store

WEB = Path(__file__).resolve().parents[1] / 'web'


def handler_for(path):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            # Reject DNS rebinding and foreign browser origins.
            allowed = {f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'}
            if self.headers.get('Host') not in allowed or self.headers.get('Origin') not in (None, *['http://' + h for h in allowed]):
                self.send_error(403); return
            parsed = urlparse(self.path)
            if parsed.path == '/api/graph':
                q = parse_qs(parsed.query)
                try:
                    data = Store(path).export(q.get('q', [''])[0], q.get('type', [''])[0], q.get('relation', [''])[0])
                    self.respond(json.dumps(data, ensure_ascii=False).encode(), 'application/json; charset=utf-8')
                except (ValueError, OSError):
                    self.send_error(500, 'Unable to read KB')
            elif parsed.path == '/api/content':
                try:
                    node = Store(path).get(parse_qs(parsed.query).get('id', [''])[0])
                    self.respond(node['content'].encode('utf-8'), 'text/plain; charset=utf-8')
                except (ValueError, OSError):
                    self.send_error(404, 'Capture Markdown unavailable')
            elif parsed.path in ('/', '/app.js', '/style.css'):
                name = {'/': 'index.html', '/app.js': 'app.js', '/style.css': 'style.css'}[parsed.path]
                mime = {'/': 'text/html', '/app.js': 'text/javascript', '/style.css': 'text/css'}[parsed.path]
                self.respond((WEB / name).read_bytes(), mime + '; charset=utf-8')
            elif parsed.path in ('/fonts/Inter.ttf', '/fonts/SourceSerif4.ttf'):
                self.respond((WEB / parsed.path.lstrip('/')).read_bytes(), 'font/ttf')
            else:
                self.send_error(404)

        def respond(self, data, mime):
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'")
            self.end_headers(); self.wfile.write(data)

        def log_message(self, *args):
            pass
    return Handler


def make_server(path, port=8765):
    return ThreadingHTTPServer(('127.0.0.1', port), handler_for(path))


def serve(path, port=8765):
    with make_server(path, port) as server:
        print(f'myMem: http://127.0.0.1:{server.server_port}', flush=True)
        try: server.serve_forever()
        except KeyboardInterrupt: pass
