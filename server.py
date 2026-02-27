#!/usr/bin/env python3
"""
Simple dev server for InvoiceOCR WebUI.
Serves static files on http://localhost:3000
Proxies /api/* and /swagger/* to http://localhost:5001
"""

import http.server
import urllib.request
import urllib.error
import os
import sys

PORT = 3000
API_BACKEND = "https://dev8x84.tail425a25.ts.net"
STATIC_DIR = os.path.dirname(os.path.abspath(__file__))


class ProxyHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def do_GET(self):
        if self.path == '/proxy-info':
            body = f'{{"backend":"{API_BACKEND}"}}'.encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif self._is_api_path():
            self._proxy()
        else:
            super().do_GET()

    def do_POST(self):
        if self._is_api_path():
            self._proxy()
        else:
            self.send_error(405)

    def do_PUT(self):
        if self._is_api_path():
            self._proxy()
        else:
            self.send_error(405)

    def do_DELETE(self):
        if self._is_api_path():
            self._proxy()
        else:
            self.send_error(405)

    def do_OPTIONS(self):
        if self._is_api_path():
            self._proxy()
        else:
            self.send_response(200)
            self.end_headers()

    def _is_api_path(self):
        return self.path.startswith("/api/") or self.path.startswith("/swagger")

    def _proxy(self):
        target_url = API_BACKEND + self.path

        # Read request body if present
        content_length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_length) if content_length > 0 else None

        # Build forwarded headers (skip hop-by-hop headers)
        skip = {"host", "connection", "keep-alive", "proxy-authenticate",
                "proxy-authorization", "te", "trailers", "transfer-encoding", "upgrade"}
        forward_headers = {k: v for k, v in self.headers.items()
                          if k.lower() not in skip}

        req = urllib.request.Request(target_url, data=body,
                                     headers=forward_headers, method=self.command)
        try:
            with urllib.request.urlopen(req) as resp:
                self.send_response(resp.status)
                for key, val in resp.headers.items():
                    if key.lower() not in {"transfer-encoding", "connection"}:
                        self.send_header(key, val)
                self.end_headers()
                self.wfile.write(resp.read())
        except urllib.error.HTTPError as e:
            self.send_response(e.code)
            for key, val in e.headers.items():
                if key.lower() not in {"transfer-encoding", "connection"}:
                    self.send_header(key, val)
            self.end_headers()
            self.wfile.write(e.read())
        except Exception as ex:
            self.send_error(502, f"Proxy error: {ex}")

    def log_message(self, fmt, *args):
        status = args[1] if len(args) > 1 else "?"
        color = "\033[32m" if str(status).startswith("2") else \
                "\033[33m" if str(status).startswith("3") else "\033[31m"
        reset = "\033[0m"
        print(f"{color}{self.command:6}{reset} {self.path}  →  {status}")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else PORT
    print(f"\n  InvoiceOCR WebUI")
    print(f"  ─────────────────────────────────────")
    print(f"  Local:   http://localhost:{port}")
    print(f"  API:     {API_BACKEND}")
    print(f"  ─────────────────────────────────────")
    print(f"  Press Ctrl+C to stop\n")

    with http.server.ThreadingHTTPServer(("", port), ProxyHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n  Server stopped.")
