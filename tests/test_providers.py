"""Providers are tested against a tiny fake HTTP server: no keys, no network."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from ms_lab.providers import complete

SAMPLE = {"id": "t", "type": "keywords", "must_include": ["x"]}
seen = {}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        seen.update(path=self.path, body=body, headers=dict(self.headers))
        if self.path == "/v1/messages":
            out = {"content": [{"type": "text", "text": "hello from anthropic"}], "usage": {"input_tokens": 11, "output_tokens": 4}}
        elif self.path == "/v1/chat/completions":
            out = {"choices": [{"message": {"content": "hello from openai-style"}}], "usage": {"prompt_tokens": 7, "completion_tokens": 3}}
        else:
            self.send_response(404); self.end_headers(); self.wfile.write(b'{"error":"no such model"}'); return
        data = json.dumps(out).encode()
        self.send_response(200); self.send_header("content-type", "application/json"); self.end_headers(); self.wfile.write(data)

    def log_message(self, *a):
        pass


@pytest.fixture(scope="module")
def server():
    srv = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


def test_anthropic_protocol(server, monkeypatch):
    monkeypatch.setenv("TEST_KEY", "secret")
    cfg = {"provider": "anthropic", "model": "m", "base_url": server, "api_key_env": "TEST_KEY"}
    c = complete("m", cfg, "sys", "usr", SAMPLE)
    assert (c.text, c.in_tokens, c.out_tokens, c.error) == ("hello from anthropic", 11, 4, None)
    assert {k.lower(): v for k, v in seen["headers"].items()}["x-api-key"] == "secret" and seen["body"]["system"] == "sys"


def test_openai_compat_protocol_no_key(server):
    cfg = {"provider": "openai_compat", "model": "m", "base_url": server + "/v1", "api_key_env": None}
    c = complete("m", cfg, "sys", "usr", SAMPLE)
    assert (c.text, c.in_tokens, c.out_tokens, c.error) == ("hello from openai-style", 7, 3, None)
    assert "authorization" not in {k.lower() for k in seen["headers"]}


def test_missing_key_is_reported_not_raised(server, monkeypatch):
    monkeypatch.delenv("NOPE_KEY", raising=False)
    c = complete("m", {"provider": "anthropic", "model": "m", "base_url": server, "api_key_env": "NOPE_KEY"}, "s", "u", SAMPLE)
    assert c.error and "NOPE_KEY" in c.error


def test_http_error_and_unreachable_are_reported(server):
    assert "404" in complete("m", {"provider": "openai_compat", "model": "m", "base_url": server + "/bad", "api_key_env": None}, "s", "u", SAMPLE).error
    c = complete("m", {"provider": "openai_compat", "model": "m", "base_url": "http://127.0.0.1:9/v1", "api_key_env": None}, "s", "u", SAMPLE)
    assert "cannot reach" in c.error
