import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from providers.base import ProviderError
from providers.ollama_provider import OllamaProvider


def serve(content, done_reason="stop"):
    class Stub(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers["content-length"]))
            reply = json.dumps({"message": {"content": content},
                                "done_reason": done_reason}).encode()
            self.send_response(200)
            self.send_header("content-length", str(len(reply)))
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def call(content, done_reason="stop"):
    server = serve(content, done_reason)
    try:
        url = f"http://127.0.0.1:{server.server_port}"
        return OllamaProvider(url=url).generate("extract", "", {}, {})
    finally:
        server.shutdown()


def test_reads_json_reply():
    assert call('{"indicators": []}') == {"indicators": []}


@pytest.mark.parametrize("content, reason", [("not json", "stop"), ("{}", "length")])
def test_bad_replies_become_provider_errors(content, reason):
    with pytest.raises(ProviderError):
        call(content, reason)


def test_unreachable_server_is_a_provider_error():
    with pytest.raises(ProviderError):
        OllamaProvider(url="http://127.0.0.1:1", timeout=5).generate("extract", "", {}, {})
