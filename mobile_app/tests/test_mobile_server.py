"""Unit and HTTP contract tests for mobile_app.server."""

from __future__ import annotations

from http.server import ThreadingHTTPServer
import json
import threading
import urllib.request

import pytest

from mobile_app import server as mobile_server


@pytest.fixture()
def mobile_test_server():
    """Start MobileHTTPHandler on an ephemeral localhost port without background hardware threads."""
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), mobile_server.MobileHTTPHandler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        httpd.shutdown()
        httpd.server_close()
        thread.join(timeout=2)


def _request(url: str, method: str = "GET", body: bytes | None = None, headers: dict | None = None):
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    with urllib.request.urlopen(req, timeout=5) as resp:
        return resp.status, dict(resp.headers), resp.read()


def test_healthz_and_static_routes(mobile_test_server: str) -> None:
    status, headers, raw = _request(f"{mobile_test_server}/healthz")
    assert status == 200
    assert json.loads(raw.decode("utf-8"))["ok"] is True
    assert "application/json" in headers["Content-Type"]

    expected = [
        ("/", "text/html", True),
        ("/manifest.json", "application/manifest+json", True),
        ("/sw.js", "application/javascript", True),
        ("/icon-192.png", "image/png", False),
        ("/icon-512.png", "image/png", False),
        ("/.well-known/assetlinks.json", "application/json", False),
    ]
    for path, ctype, expect_nocache in expected:
        st, hdrs, body = _request(f"{mobile_test_server}{path}")
        assert st == 200
        assert ctype in hdrs["Content-Type"]
        assert len(body) > 0
        if expect_nocache:
            assert "no-cache" in hdrs.get("Cache-Control", "")


def test_head_requests_and_cors_options(mobile_test_server: str) -> None:
    for path, ctype in [
        ("/", "text/html"),
        ("/manifest.json", "application/manifest+json"),
        ("/sw.js", "application/javascript"),
    ]:
        st, hdrs, body = _request(f"{mobile_test_server}{path}", method="HEAD")
        assert st == 200
        assert ctype in hdrs["Content-Type"]
        assert body == b""

    st, hdrs, body = _request(f"{mobile_test_server}/api/control", method="OPTIONS")
    assert st == 204
    assert body == b""
    assert hdrs["Access-Control-Allow-Origin"] == "*"
    assert "POST" in hdrs["Access-Control-Allow-Methods"]
    assert "Content-Type" in hdrs["Access-Control-Allow-Headers"]


def test_api_state_reports_and_controls(mobile_test_server: str) -> None:
    st, _, raw = _request(f"{mobile_test_server}/api/state")
    assert st == 200
    state = json.loads(raw.decode("utf-8"))
    assert "telemetry" in state
    assert "history" in state
    assert "events" in state
    conns = state["connections"]
    assert "fan_actuator" in conns
    assert "server_mode" in conns
    assert "active_serial_port" in conns

    st, _, raw = _request(f"{mobile_test_server}/api/reports")
    assert st == 200
    rep = json.loads(raw.decode("utf-8"))
    assert len(rep["experimental_results"]) == 36

    for action, value in [
        ("set_arch", "A2_EDGE"),
        ("set_net", "B1"),
        ("test_stimulus", "ALERT"),
        ("test_stimulus", "NORMAL"),
    ]:
        payload = json.dumps({"action": action, "value": value}).encode("utf-8")
        st, _, raw = _request(
            f"{mobile_test_server}/api/control",
            method="POST",
            body=payload,
            headers={"Content-Type": "application/json"},
        )
        assert st == 200
        assert json.loads(raw.decode("utf-8"))["ok"] is True
