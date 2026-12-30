"""Loopback-only classroom endpoint. The principal is a fixed demo user."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from wire import distinct_keys
from app import EVENT, classify, draft, verify

def respond(obj):
    # Deliberately expose no tenant, asset, model or write-action fields.
    if (type(obj) is not dict or set(obj) != {"event_id", "question"}
            or not isinstance(obj["question"], str) or not 1 <= len(obj["question"].strip()) <= 200):
        return 400, {"error":"invalid_request"}
    if obj["event_id"] != EVENT["event_id"]:
        return 404, {"error":"not_found"}
    route = classify(obj["question"], threshold=0.98)
    result = draft(EVENT,"north",route)
    if result["state"] == "draft" and not verify(result,EVENT,"north",route):
        return 500, {"error":"failed_check"}
    return 200, result

class Handler(BaseHTTPRequestHandler):
    timeout = 5

    def do_POST(self):
        status, body = 400, {"error":"invalid_request"}
        try:
            lengths = self.headers.get_all("Content-Length", [])
            if self.headers.get("Transfer-Encoding") is not None or len(lengths) != 1:
                raise ValueError("require one length")
            if not lengths[0].isascii() or not lengths[0].isdecimal():
                raise ValueError("unexpected length")
            size = int(lengths[0])
            if self.path != "/drafts/preview":
                status, body = 404, {"error":"not_found"}
            elif self.headers.get_content_type() != "application/json":
                status, body = 415, {"error":"json_required"}
            elif 0 < size <= 4096:
                raw = self.rfile.read(size)
                if len(raw) != size:
                    raise ValueError("short body")
                status, body = respond(json.loads(raw.decode("utf-8"), object_pairs_hook=distinct_keys))
        except (ValueError, RecursionError, TimeoutError):
            pass
        data = json.dumps(body,ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

if __name__ == "__main__":
    with HTTPServer(("127.0.0.1",8765),Handler) as server:
        print("POST http://127.0.0.1:8765/drafts/preview  |  Ctrl+C to stop",flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

