"""Loopback-only read API for real ingestion metadata."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from pipeline import Pipeline, SCENARIOS


def create_server(pipeline, port=8765):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            parsed = urlsplit(self.path)
            handlers = {"/status": ("branch_id", pipeline.get_pipeline_status),
                        "/logs": ("batch_id", pipeline.read_ingestion_logs)}
            if parsed.path in handlers:
                field, function = handlers[parsed.path]
                values = parse_qs(parsed.query).get(field, [])
                result = function(values[0]) if len(values) == 1 else "error: expected one identifier"
                status = 200 if isinstance(result, dict) else 400
            else:
                result, status = "error: route unavailable", 404
            content = json.dumps(result).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, *_):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".runtime")
    parser.add_argument("--scenario", choices=SCENARIOS, default="missing")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    pipeline = Pipeline(args.root, args.scenario)
    pipeline.initialize()
    with create_server(pipeline, args.port) as server:
        print(f"Read-only API on http://127.0.0.1:{server.server_port} ({args.scenario})", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
