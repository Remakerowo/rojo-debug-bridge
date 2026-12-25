"""Loopback-only, authenticated receiver for Studio log batches."""
import argparse
import hmac
import json
import secrets
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from bridge import Sourcemap, resolve_message, format_record

MAX_BODY = 128 * 1024
MAX_EVENTS = 128
MAX_MESSAGE = 8192
LEVELS = {"output", "info", "warning", "error"}

class Receiver(ThreadingHTTPServer):
    daemon_threads = True
    def __init__(self, port, mapping, token, emit):
        self.mapping, self.token, self.emit = mapping, token, emit
        self.emit_lock = threading.Lock()
        super().__init__(("127.0.0.1", port), Handler)

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def reply(self, status, payload):
        encoded = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def do_POST(self):
        if self.path != "/logs":
            return self.reply(404, {"error": "unknown endpoint"})
        # Browser-origin requests are not supported. Require exact local Host
        # as well as a per-launch secret; don't return permissive CORS headers.
        host = self.headers.get("Host", "")
        valid_hosts = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
        if host not in valid_hosts or self.headers.get("Origin") is not None:
            return self.reply(403, {"error": "local client required"})
        presented = self.headers.get("Authorization", "")
        if not hmac.compare_digest(presented.encode("utf-8"), ("Bearer " + self.server.token).encode("utf-8")):
            return self.reply(401, {"error": "unauthorized"})
        if self.headers.get("Transfer-Encoding") is not None or len(self.headers.get_all("Content-Length", [])) != 1:
            return self.reply(400, {"error": "one Content-Length required"})
        try:
            length = int(self.headers["Content-Length"])
            if not 0 < length <= MAX_BODY:
                return self.reply(413, {"error": "body size rejected"})
            if self.headers.get_content_type() != "application/json":
                return self.reply(415, {"error": "JSON required"})
            batch = json.loads(self.rfile.read(length))
            if not isinstance(batch, list) or not 1 <= len(batch) <= MAX_EVENTS:
                raise ValueError()
            records = []
            for event in batch:
                if not isinstance(event, dict) or set(event) != {"message", "level"}:
                    raise ValueError()
                if not isinstance(event["message"], str) or len(event["message"]) > MAX_MESSAGE:
                    raise ValueError()
                if not isinstance(event["level"], str) or event["level"] not in LEVELS:
                    raise ValueError()
                records.append(resolve_message(event["message"], self.server.mapping, event["level"]))
        except (TypeError, ValueError, UnicodeError, OSError):
            return self.reply(400, {"error": "invalid log batch"})
        with self.server.emit_lock:
            for record in records:
                self.server.emit(record)
        self.reply(200, {"accepted": len(records)})

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sourcemap", required=True, type=Path)
    parser.add_argument("--port", default=32197, type=int)
    parser.add_argument("--json", action="store_true", help="JSONL stdout; token is on stderr")
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("port must be 1024–65535")
    try:
        mapping = Sourcemap.from_file(args.sourcemap)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    token = secrets.token_urlsafe(32)
    def emit(record):
        print(json.dumps(record, ensure_ascii=True) if args.json else format_record(record), flush=True)
    with Receiver(args.port, mapping, token, emit) as receiver:
        print(f"Listening on http://127.0.0.1:{receiver.server_port}/logs; plugin token: {token}", file=sys.stderr, flush=True)
        try:
            receiver.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
