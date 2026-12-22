import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import decision_client as dc

BODY = {"model": "jev-1.16.0", "state": {"text": "Grüße"}, "questions": {"a": {"type": "noul"}}}


@pytest.fixture
def server():
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            srv = self.server
            srv.seen.append((self.path, self.headers,
                             json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            time.sleep(srv.delay)
            status, headers, body = srv.reply
            raw = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(status)
            for name, value in headers.items():
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, *args):
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    srv.seen, srv.delay = [], 0
    srv.reply = (200, {}, {"answers": {"a": {"noul": 0.9}}, "usage": {"input_tokens": 1000000}})
    srv.url = "http://127.0.0.1:%d" % srv.server_port
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv
    srv.shutdown()


def send(srv, provider="custom", body=BODY, **kw):
    return dc.decide(provider, dc.endpoint("custom", srv.url), "sk-secret", body, **kw)


def failure(srv, *reply, **kw):
    srv.reply = reply
    with pytest.raises(dc.DecisionError) as info:
        send(srv, **kw)
    return info.value


def test_certificates_are_read_once(server, monkeypatch):
    calls, create = [], dc.ssl.create_default_context
    monkeypatch.setattr(dc.ssl, "create_default_context", lambda: calls.append(1) or create())
    dc._opener.cache_clear()
    send(server)
    send(server)
    assert len(calls) == 1


def test_request_and_result(server):
    result = send(server)
    path, headers, body = server.seen[0]
    assert path == "/v1/systemone" and body == BODY and headers["Authorization"] == "Bearer sk-secret"
    assert "TypeSafe-Danger-Zone-Images" not in headers
    assert result["answers"] == {"a": {"noul": 0.9}} and round(result["cost"], 6) == 0.042
    assert result["quota"] is None and result["model"] == "jev-1.16.0"


def test_images_header(server):
    send(server, body=dict(BODY, assets={"k": {}}))
    send(server, body=dict(BODY, questions={"a": {"type": "box"}}))
    assert all(h["TypeSafe-Danger-Zone-Images"] == "true" for _, h, _ in server.seen)


def test_chopchat_quota_and_cost(server):
    server.reply = (200, {"X-Decide-Limit": "500", "X-Decide-Remaining": "125", "X-Decide-Reset": "60"},
                    {"answers": {}, "usage": {"input_tokens": 9}})
    result = send(server, "chopchat")
    assert result["quota"] == (0.25, 60.0) and result["cost"] == 0


@pytest.mark.parametrize("status,body,code,text", [
    (401, {"detail": "Invalid API key"}, "auth", "Invalid API key"),
    (402, {}, "quota", "credit"),
    (429, {"detail": {"code": "quota", "message": "used up"}}, "quota", "used up"),
    (422, {"detail": [{"loc": ["body", "questions"], "msg": "bad"}]}, "validation", "body.questions: bad"),
    (400, {"error": {"message": "nope"}}, "validation", "nope"),
    (500, b"<html>", "provider", "500"),
    (200, b"<html>", "provider", "cannot be read"),
    (200, {"answers": []}, "provider", "cannot be read"),
])
def test_errors(server, status, body, code, text):
    error = failure(server, status, {"Retry-After": "7"}, body)
    assert error.code == code and text in error.message
    assert error.retry_after == (7 if code == "quota" or status == 500 else None)


def test_the_key_is_not_in_messages(server):
    assert "sk-secret" not in failure(server, 401, {}, {"detail": "bad key sk-secret"}).message


def test_redirects_are_not_followed(server):
    error = failure(server, 307, {"Location": server.url + "/elsewhere"}, {})
    assert error.code == "validation" and len(server.seen) == 1


def test_timeout_and_no_connection(server):
    server.delay = 1
    with pytest.raises(dc.DecisionError) as info:
        send(server, timeout=0.2)
    assert info.value.code == "timeout"
    with pytest.raises(dc.DecisionError) as info:
        dc.decide("custom", "http://127.0.0.1:9/v1/systemone", "k", BODY, timeout=3)
    assert info.value.code in ("provider", "timeout")


def test_endpoint():
    assert dc.endpoint("chopchat", "https://ignored.example") == "https://knowledge.chopchat.io/v1/decide"
    assert dc.endpoint("custom", "http://localhost:8001/v1/decide/") == "http://localhost:8001/v1/decide"
    assert dc.endpoint("custom", "http://192.168.1.5:80").endswith("/v1/systemone")
    for bad in ("", "example.com", "file:///x", "http://example.com", "http://8.8.8.8"):
        with pytest.raises(dc.DecisionError):
            dc.endpoint("custom", bad)


def test_keys(tmp_path, monkeypatch):
    path = tmp_path / "key.txt"
    path.write_text("﻿ sk-file \nsecond", encoding="utf-8")
    monkeypatch.setenv("MY_KEY", "sk-env\n")
    assert dc.resolve_key("file", path=str(path)) == "sk-file"
    assert dc.resolve_key("env", env="MY_KEY") == "sk-env"
    assert dc.resolve_key("par", value=" sk-par ") == "sk-par"
    for bad in (dict(source="env", env="NOT_SET_ANYWHERE"), dict(source="file", path="nope"),
                dict(source="par", value="two words")):
        with pytest.raises(dc.DecisionError) as info:
            dc.resolve_key(**bad)
        assert info.value.code == "auth" and "two words" not in info.value.message


def test_models_that_move_are_refused():
    assert dc.check_model(" jev-1.16.0 ") == "jev-1.16.0"
    for bad in ("", "jev-latest", "jev-preview"):
        with pytest.raises(dc.DecisionError):
            dc.check_model(bad)


def test_log_has_no_image_bytes():
    text = dc.loggable({"assets": {"k": {"format": "jpg", "data_base64": "A" * 40960}}})
    assert "AAAA" not in text and "<30 KB>" in text and json.loads(text)
