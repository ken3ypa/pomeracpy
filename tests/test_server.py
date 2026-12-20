import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from pomeracpy.fb import FramebufferInfo
from pomeracpy.server import ServerConfig, make_handler


class DummyCapture:
    def __init__(self):
        self.info = FramebufferInfo(
            width=1024,
            height=600,
            bpp=32,
            line_length=4096,
            red_offset=16,
            green_offset=8,
            blue_offset=0,
        )

    def get_jpeg(self):
        return b"\xff\xd8\xff\xd9", True

    def notify(self):
        return None

    def wait_activity(self, timeout: float):
        return False


class DummyKeyboard:
    def __init__(self):
        self.keys = []
        self.pasted = []

    def send(self, keycode: int, down: bool) -> None:
        self.keys.append((keycode, down))

    def type_text(self, text: str, layout: str = "jis") -> int:
        self.pasted.append((text, layout))
        return len(text)


_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _open(req):
    return _OPENER.open(req)


def _start_server(config: ServerConfig):
    cap = DummyCapture()
    kbd = None if config.read_only else DummyKeyboard()
    handler = make_handler(config, cap, kbd)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    return srv, port, kbd


def test_health_frame_key_and_paste():
    srv, port, kbd = _start_server(ServerConfig(layout="jis"))
    base = f"http://127.0.0.1:{port}"
    try:
        with _open(f"{base}/health") as r:
            data = json.loads(r.read().decode("utf-8"))
            assert data["status"] == "ok"
            assert data["width"] == 1024
            assert data["height"] == 600

        with _open(f"{base}/frame.jpg") as r:
            assert r.headers["Content-Type"] == "image/jpeg"
            assert r.read() == b"\xff\xd8\xff\xd9"

        req = urllib.request.Request(
            f"{base}/key",
            data=json.dumps({"code": "Enter", "down": True}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with _open(req) as r:
            assert r.status == 204
        assert kbd.keys == [(28, True)]

        req = urllib.request.Request(
            f"{base}/paste",
            data=json.dumps({"text": "ls -la"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with _open(req) as r:
            assert r.status == 204
        assert kbd.pasted == [("ls -la", "jis")]
    finally:
        srv.shutdown()
        srv.server_close()


def test_read_only_blocks_input():
    srv, port, _ = _start_server(ServerConfig(read_only=True))
    base = f"http://127.0.0.1:{port}"
    try:
        req = urllib.request.Request(
            f"{base}/key",
            data=json.dumps({"code": "Enter", "down": True}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with pytest.raises(urllib.error.HTTPError) as exc:
            _open(req)
        assert exc.value.code == 403
    finally:
        srv.shutdown()
        srv.server_close()


def test_token_authentication():
    srv, port, _ = _start_server(ServerConfig(token="secret123"))
    base = f"http://127.0.0.1:{port}"
    try:
        with pytest.raises(urllib.error.HTTPError) as exc:
            _open(f"{base}/frame.jpg")
        assert exc.value.code == 401

        req = urllib.request.Request(
            f"{base}/frame.jpg",
            headers={"Authorization": "Bearer secret123"},
        )
        with _open(req) as r:
            assert r.status == 200

        with _open(f"{base}/?token=secret123") as r:
            assert r.status == 200
            cookie = r.headers["Set-Cookie"]
            assert "pomeracpy_token=secret123" in cookie
            body = r.read().decode("utf-8")
            assert "history.replaceState" in body

        req = urllib.request.Request(
            f"{base}/frame.jpg",
            headers={"Cookie": "pomeracpy_token=secret123"},
        )
        with _open(req) as r:
            assert r.status == 200
    finally:
        srv.shutdown()
        srv.server_close()
