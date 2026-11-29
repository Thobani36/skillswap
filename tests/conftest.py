import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from storage import JsonBackend


@pytest.fixture
def backend(tmp_path):
    """A fresh, empty JSON backend in a temporary folder."""
    return JsonBackend(str(tmp_path / "data.json"))


class _FakeMockApi(BaseHTTPRequestHandler):
    """A tiny stand-in for mockapi.io: /<resource> and /<resource>/<id>."""

    store: dict = {}

    def log_message(self, *args):
        pass

    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _parts(self):
        parts = [p for p in self.path.split("/") if p]
        return parts[0], (parts[1] if len(parts) > 1 else None)

    def _body(self):
        return json.loads(self.rfile.read(int(self.headers["Content-Length"])))

    def _find(self, resource, item_id):
        return next((r for r in self.store.setdefault(resource, []) if r["id"] == item_id), None)

    def do_GET(self):
        resource, item_id = self._parts()
        if item_id is None:
            return self._send(200, self.store.setdefault(resource, []))
        record = self._find(resource, item_id)
        self._send(200, record) if record else self._send(404, "Not found")

    def do_POST(self):
        resource, _ = self._parts()
        records = self.store.setdefault(resource, [])
        record = self._body()
        record["id"] = str(len(records) + 1)
        records.append(record)
        self._send(201, record)

    def do_PUT(self):
        resource, item_id = self._parts()
        record = self._find(resource, item_id)
        if not record:
            return self._send(404, "Not found")
        record.update(self._body())
        self._send(200, record)

    def do_DELETE(self):
        resource, item_id = self._parts()
        record = self._find(resource, item_id)
        if not record:
            return self._send(404, "Not found")
        self.store[resource].remove(record)
        self._send(200, record)


@pytest.fixture
def api_url():
    """Start the fake mockapi server and return its base URL."""
    _FakeMockApi.store = {}
    server = ThreadingHTTPServer(("127.0.0.1", 0), _FakeMockApi)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
