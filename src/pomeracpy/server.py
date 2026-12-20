import argparse
import hmac
import json
import os
import subprocess
import time
from dataclasses import dataclass
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import __version__
from .fb import FrameCapture
from .uinput import CODE_MAP, VirtualKeyboard
from .web import render_html


@dataclass(frozen=True)
class ServerConfig:
    host: str = "0.0.0.0"
    port: int = 18765
    fb_path: str = "/dev/fb0"
    uinput_path: str = "/dev/uinput"
    quality: int = 88
    max_fps: float = 20.0
    layout: str = "jis"
    token: str | None = None
    read_only: bool = False
    backlight_cmd: str = "/usr/local/bin/pomera-backlight"


def extract_token(headers, query_params: dict[str, list[str]]) -> str | None:
    auth = headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:].strip()
    header_tok = headers.get("X-Pomeracpy-Token")
    if header_tok:
        return header_tok.strip()
    q_tok = query_params.get("token")
    if q_tok:
        return q_tok[0]
    raw_cookie = headers.get("Cookie", "")
    if raw_cookie:
        cookie = SimpleCookie()
        cookie.load(raw_cookie)
        if "pomeracpy_token" in cookie:
            return cookie["pomeracpy_token"].value
    return None


def make_handler(config: ServerConfig, cap, kbd):
    has_backlight = bool(config.backlight_cmd and os.path.exists(config.backlight_cmd))
    html_bytes = render_html(
        width=cap.info.width,
        height=cap.info.height,
        read_only=config.read_only,
        has_backlight=has_backlight,
    ).encode("utf-8")
    min_frame_interval = 1.0 / max(1.0, config.max_fps)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def _check_auth(self, parsed) -> tuple[bool, str | None]:
            if not config.token:
                return True, None
            qs = parse_qs(parsed.query)
            provided = extract_token(self.headers, qs)
            if provided and hmac.compare_digest(provided, config.token):
                return True, (qs["token"][0] if "token" in qs else None)
            self.send_response(401)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"Unauthorized")
            return False, None

        def do_GET(self):
            parsed = urlparse(self.path)
            if parsed.path == "/health":
                payload = json.dumps({
                    "status": "ok",
                    "version": __version__,
                    "width": cap.info.width,
                    "height": cap.info.height,
                    "bpp": cap.info.bpp,
                    "read_only": config.read_only,
                }).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return

            ok, query_tok = self._check_auth(parsed)
            if not ok:
                return

            if parsed.path == "/":
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html_bytes)))
                if query_tok:
                    self.send_header(
                        "Set-Cookie",
                        f"pomeracpy_token={query_tok}; Path=/; HttpOnly; SameSite=Strict",
                    )
                self.end_headers()
                self.wfile.write(html_bytes)
            elif parsed.path == "/frame.jpg":
                jpg, _ = cap.get_jpeg()
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(jpg)))
                self.end_headers()
                self.wfile.write(jpg)
            elif parsed.path == "/stream":
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                last_sent = 0.0
                last_change = time.monotonic()
                try:
                    while True:
                        jpg, changed = cap.get_jpeg()
                        now = time.monotonic()
                        if changed or (now - last_sent) >= 2.0:
                            part = (
                                b"--frame\r\n"
                                b"Content-Type: image/jpeg\r\n"
                                + f"Content-Length: {len(jpg)}\r\n\r\n".encode("ascii")
                                + jpg
                                + b"\r\n"
                            )
                            self.wfile.write(part)
                            self.wfile.flush()
                            last_sent = now
                            if changed:
                                last_change = now
                            cap.wait_activity(min_frame_interval)
                        else:
                            idle = now - last_change
                            wait_s = 0.08 if idle < 1.0 else (0.16 if idle < 3.0 else 0.25)
                            cap.wait_activity(wait_s)
                except (BrokenPipeError, ConnectionResetError):
                    return
            else:
                self.send_error(404)

        def do_POST(self):
            parsed = urlparse(self.path)
            ok, _ = self._check_auth(parsed)
            if not ok:
                return

            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8"))
            except Exception:
                self.send_error(400)
                return

            if parsed.path == "/key":
                if config.read_only or kbd is None:
                    self.send_error(403)
                    return
                code = payload.get("code", "")
                down = bool(payload.get("down", False))
                keycode = CODE_MAP.get(code)
                if keycode is not None:
                    kbd.send(keycode, down)
                    cap.notify()
                self.send_response(204)
                self.end_headers()
            elif parsed.path == "/paste":
                if config.read_only or kbd is None:
                    self.send_error(403)
                    return
                text = payload.get("text", "")
                if isinstance(text, str) and text:
                    kbd.type_text(text[:4096], layout=config.layout)
                    cap.notify()
                self.send_response(204)
                self.end_headers()
            elif parsed.path == "/action":
                act = payload.get("action", "")
                if has_backlight and act == "bright_up":
                    subprocess.run([config.backlight_cmd, "up"], check=False)
                elif has_backlight and act == "bright_down":
                    subprocess.run([config.backlight_cmd, "down"], check=False)
                self.send_response(204)
                self.end_headers()
            else:
                self.send_error(404)

    return Handler


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pomeracpy",
        description="Browser-based screen mirror and remote keyboard for Linux framebuffer devices.",
    )
    parser.add_argument("--host", default=os.environ.get("POMERACPY_HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("POMERACPY_PORT", "18765")))
    parser.add_argument("--fb", default=os.environ.get("POMERACPY_FB", "/dev/fb0"))
    parser.add_argument("--uinput", default=os.environ.get("POMERACPY_UINPUT", "/dev/uinput"))
    parser.add_argument("--quality", type=int, default=int(os.environ.get("POMERACPY_QUALITY", "88")))
    parser.add_argument("--fps", type=float, default=float(os.environ.get("POMERACPY_FPS", "20")))
    parser.add_argument("--layout", choices=["jis", "us"], default=os.environ.get("POMERACPY_LAYOUT", "jis"))
    parser.add_argument("--token", default=os.environ.get("POMERACPY_TOKEN"))
    parser.add_argument("--read-only", action="store_true")
    parser.add_argument(
        "--backlight-cmd",
        default=os.environ.get("POMERACPY_BACKLIGHT_CMD", "/usr/local/bin/pomera-backlight"),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    config = ServerConfig(
        host=args.host,
        port=args.port,
        fb_path=args.fb,
        uinput_path=args.uinput,
        quality=args.quality,
        max_fps=args.fps,
        layout=args.layout,
        token=args.token,
        read_only=args.read_only,
        backlight_cmd=args.backlight_cmd,
    )
    cap = FrameCapture(fb_path=config.fb_path, quality=config.quality)
    kbd = None if config.read_only else VirtualKeyboard(device_path=config.uinput_path)
    handler = make_handler(config, cap, kbd)
    server = ThreadingHTTPServer((config.host, config.port), handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        cap.close()
        if kbd is not None:
            kbd.close()
