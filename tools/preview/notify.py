"""Queue one preview sync. No request data is passed to the sync service."""

import hmac
import ipaddress
import os
from pathlib import Path
import re
import socket
from http.server import BaseHTTPRequestHandler, HTTPServer


class Trigger(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Even malformed request lines may contain credentials.
        pass

    def do_POST(self):
        auth = self.headers.get_all("Authorization", [])
        if self.path != "/refresh" or self.requestline != "POST /refresh HTTP/1.1":
            status = 404
        elif (self.headers.defects or self.headers.get_all("Content-Length") != ["0"]
              or "Transfer-Encoding" in self.headers or "Expect" in self.headers
              or len(self.headers.get_all("Host", [])) != 1):
            status = 400
        elif len(auth) != 1 or not hmac.compare_digest(
                auth[0].encode("latin1"), self.server.authorization):
            status = 403
        else:
            try:
                self.server.pending.touch(mode=0o600)
                status = 202
            except OSError:
                status = 503
        self.send_response(status)
        self.send_header("Content-Length", "0")
        self.end_headers()


class Listener(HTTPServer):
    def get_request(self):
        conn, peer = super().get_request()
        conn.settimeout(5)
        return conn, peer

    def handle_error(self, request, client_address):
        print("Preview request failed", flush=True)


if __name__ == "__main__":
    address = ipaddress.IPv4Address(os.environ["PREVIEW_TS_IPV4"])
    token = (Path(os.environ["CREDENTIALS_DIRECTORY"]) / "token").read_bytes().strip()
    if address not in ipaddress.ip_network("100.64.0.0/10") or not re.fullmatch(b"[a-f0-9]{64}", token):
        raise SystemExit("Invalid preview listener configuration")
    with Listener((str(address), 8787), Trigger, bind_and_activate=False) as server:
        server.socket.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, b"tailscale0")
        server.server_bind()
        server.server_activate()
        server.authorization = b"Bearer " + token
        server.pending = Path("/run/wiki-preview/pending")
        server.serve_forever()
