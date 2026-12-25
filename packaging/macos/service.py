"""Faux service de reconnaissance vocale, pour check.sh : note la durée du son reçu."""

import sys
from http.server import BaseHTTPRequestHandler, HTTPServer


class Service(BaseHTTPRequestHandler):
    def do_POST(self):
        size = int(self.headers["Content-Length"])
        self.rfile.read(size)
        with open(sys.argv[2], "a", encoding="utf-8") as seen:
            print(f"{size / 32000:.1f} s", file=seen)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"text": "ls -la"}')


HTTPServer(("127.0.0.1", int(sys.argv[1])), Service).serve_forever()
