import fcntl
import io
import mmap
import os
import struct
import threading
import zlib
from dataclasses import dataclass
from PIL import Image

FBIOGET_VSCREENINFO = 0x4600
FBIOGET_FSCREENINFO = 0x4602


@dataclass(frozen=True)
class FramebufferInfo:
    width: int
    height: int
    bpp: int
    line_length: int
    red_offset: int
    green_offset: int
    blue_offset: int

    @property
    def frame_bytes(self) -> int:
        return self.line_length * self.height

    @property
    def raw_mode(self) -> str:
        if self.bpp == 32:
            offsets = (self.red_offset, self.green_offset, self.blue_offset)
            if offsets == (16, 8, 0):
                return "BGRX"
            if offsets == (0, 8, 16):
                return "RGBX"
            if offsets == (8, 16, 24):
                return "XRGB"
            if offsets == (24, 16, 8):
                return "XBGR"
            return "BGRX"
        if self.bpp == 24:
            if (self.red_offset, self.green_offset, self.blue_offset) == (16, 8, 0):
                return "BGR"
            return "RGB"
        if self.bpp == 16:
            return "BGR;16"
        raise ValueError(f"Unsupported framebuffer bpp: {self.bpp}")


def parse_vscreeninfo(buf: bytes, line_length: int | None = None) -> FramebufferInfo:
    if len(buf) < 160:
        raise ValueError(f"vscreeninfo buffer too short: {len(buf)}")
    vals = struct.unpack("40I", buf[:160])
    width = vals[0]
    height = vals[1]
    bpp = vals[6]
    red_offset = vals[8]
    green_offset = vals[11]
    blue_offset = vals[14]
    stride = line_length if (line_length and line_length > 0) else width * (bpp // 8)
    return FramebufferInfo(
        width=width,
        height=height,
        bpp=bpp,
        line_length=stride,
        red_offset=red_offset,
        green_offset=green_offset,
        blue_offset=blue_offset,
    )


_FSCREENINFO_FMT = "16sLIIIIHHHI"


def parse_fscreeninfo_line_length(buf: bytes) -> int:
    need = struct.calcsize(_FSCREENINFO_FMT)
    if len(buf) < need:
        raise ValueError(f"fscreeninfo buffer too short: {len(buf)}")
    fields = struct.unpack_from(_FSCREENINFO_FMT, buf, 0)
    return fields[-1]


def read_fb_info(fb_path: str) -> FramebufferInfo:
    with open(fb_path, "rb") as f:
        vbuf = fcntl.ioctl(f, FBIOGET_VSCREENINFO, bytes(160))
        line_length = None
        try:
            fbuf = fcntl.ioctl(f, FBIOGET_FSCREENINFO, bytes(80))
            line_length = parse_fscreeninfo_line_length(fbuf)
        except OSError:
            line_length = None
        return parse_vscreeninfo(vbuf, line_length=line_length)


def encode_frame_jpeg(raw: bytes, info: FramebufferInfo, quality: int = 88) -> bytes:
    img = Image.frombuffer(
        "RGB",
        (info.width, info.height),
        raw,
        "raw",
        info.raw_mode,
        info.line_length,
        1,
    )
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    return buf.getvalue()


class FrameCapture:
    def __init__(self, fb_path: str = "/dev/fb0", quality: int = 88):
        self.fb_path = fb_path
        self.quality = max(10, min(95, int(quality)))
        self.info = read_fb_info(fb_path)
        self.fb_fd = os.open(fb_path, os.O_RDONLY)
        self.mm = mmap.mmap(self.fb_fd, self.info.frame_bytes, mmap.MAP_SHARED, mmap.PROT_READ)
        self.mv = memoryview(self.mm)
        self.lock = threading.Lock()
        self.activity = threading.Event()
        self.last_sig: int | None = None
        self.last_jpg: bytes | None = None

    def notify(self) -> None:
        self.activity.set()

    def wait_activity(self, timeout: float) -> bool:
        triggered = self.activity.wait(timeout=timeout)
        if triggered:
            self.activity.clear()
        return triggered

    def get_jpeg(self) -> tuple[bytes, bool]:
        with self.lock:
            sig = zlib.adler32(self.mv[: self.info.frame_bytes])
            if sig == self.last_sig and self.last_jpg is not None:
                return self.last_jpg, False
            jpg = encode_frame_jpeg(self.mv[: self.info.frame_bytes], self.info, quality=self.quality)
            self.last_sig = sig
            self.last_jpg = jpg
            return jpg, True

    def close(self) -> None:
        try:
            self.mv.release()
            self.mm.close()
        finally:
            os.close(self.fb_fd)
