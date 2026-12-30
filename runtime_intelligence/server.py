from __future__ import annotations
import argparse
import json
import math
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from .collector import HostCollector
from .store import SampleStore
from .report import build_report, markdown_report

class State:
    def __init__(self, data_dir: Path, interval: float, history_limit: int, nvidia: bool):
        self.store = SampleStore(data_dir, history_limit)
        self.collector = HostCollector(nvidia)
        self.interval = max(0.5, interval)
        self.latest_host = None
        self.lock = threading.Lock()
        self.stop = threading.Event()

    def run_sampler(self):
        while not self.stop.is_set():
            started = time.monotonic()
            try:
                sample = self.collector.sample()
                self.store.append(sample)
                with self.lock: self.latest_host = sample
            except Exception as exc:
                self.store.append({"type": "collector_error", "timestamp": time.time(),
                                   "error": type(exc).__name__, "message": str(exc)[:300]})
            self.stop.wait(max(0, self.interval - (time.monotonic() - started)))

def make_handler(state):
    class Handler(BaseHTTPRequestHandler):
        server_version = "RuntimeIntelligence/0.1"
        def log_message(self, fmt, *args):
            # Keep console output concise; no request body is logged.
            print("%s - %s" % (self.address_string(), fmt % args))
        def _send(self, status, payload, content_type="application/json"):
            body = payload.encode("utf-8") if isinstance(payload, str) else json.dumps(payload, indent=2).encode("utf-8")
            self.send_response(status); self.send_header("Content-Type", content_type + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            parsed = urlparse(self.path)
            if parsed.path == "/health":
                self._send(200, {"ok": True, "service": "runtime-intelligence", "version": "0.1"})
            elif parsed.path == "/snapshot":
                with state.lock: host = state.latest_host
                records = state.store.recent(3)
                godot = next((r for r in reversed(records) if r.get("type") == "godot"), None)
                self._send(200, {"host": host, "godot": godot, "server_time": time.time()})
            elif parsed.path == "/history":
                q = parse_qs(parsed.query)
                try: seconds = float(q.get("seconds", ["60"])[0])
                except ValueError: seconds = 60
                self._send(200, {"records": state.store.recent(seconds)})
            elif parsed.path == "/report":
                report = build_report(state.store.all_recent())
                self._send(200, report)
            elif parsed.path == "/report.md":
                report = build_report(state.store.all_recent())
                self._send(200, markdown_report(report), "text/markdown")
            else:
                self._send(404, {"error": "not_found"})
        def do_POST(self):
            route = urlparse(self.path).path
            if route not in ("/event", "/godot_sample"):
                self._send(404, {"error": "not_found"}); return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 8192: raise ValueError("invalid body size")
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ValueError("request body must be a JSON object")
                if route == "/godot_sample":
                    if payload.get("type") != "godot":
                        raise ValueError("type must be godot")
                    # Accept only the expected, bounded metric fields.
                    allowed = {"type", "timestamp", "fps", "frame_time_ms", "process_frames", "monitors"}
                    if not set(payload).issubset(allowed):
                        raise ValueError("unexpected fields")
                    if not isinstance(payload.get("monitors", {}), dict):
                        raise ValueError("monitors must be an object")
                    timestamp = payload.get("timestamp", time.time())
                    if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)):
                        raise ValueError("timestamp must be a number")
                    if not math.isfinite(float(timestamp)):
                        raise ValueError("timestamp must be finite")
                    payload["timestamp"] = float(timestamp)
                    payload["type"] = "godot"
                    for field in ("fps", "frame_time_ms", "process_frames"):
                        if field in payload:
                            value = payload[field]
                            if isinstance(value, bool) or not isinstance(value, (int, float)):
                                raise ValueError(f"{field} must be a number")
                            if not math.isfinite(float(value)):
                                raise ValueError(f"{field} must be finite")
                    state.store.append(payload)
                else:
                    name = payload.get("name")
                    if not isinstance(name, str) or not name.strip() or len(name) > 100:
                        raise ValueError("name must be a non-empty string up to 100 chars")
                    details = payload.get("details", {})
                    if not isinstance(details, dict): raise ValueError("details must be an object")
                    state.store.append({"type": "event", "timestamp": time.time(),
                                        "name": name.strip(), "details": details})
                self._send(200, {"ok": True})
            except (ValueError, json.JSONDecodeError) as exc:
                self._send(400, {"error": str(exc)[:200]})
    return Handler

def main():
    parser = argparse.ArgumentParser(description="Local Godot + host runtime monitor")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--interval", type=float, default=1.0)
    parser.add_argument("--data", default="data")
    parser.add_argument("--no-nvidia", action="store_true")
    args = parser.parse_args()
    if args.host not in ("127.0.0.1", "localhost"):
        raise SystemExit("For safety, this prototype only binds to localhost.")
    state = State(Path(args.data), args.interval, 3600, not args.no_nvidia)
    thread = threading.Thread(target=state.run_sampler, daemon=True); thread.start()
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(state))
    print(f"Runtime Intelligence listening on http://127.0.0.1:{args.port}")
    print("Press Ctrl+C to stop.")
    try: httpd.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        state.stop.set(); httpd.shutdown(); httpd.server_close()

if __name__ == "__main__":
    main()
