import io
import struct
import pytest
from PIL import Image

from pomeracpy.fb import (
    FramebufferInfo,
    encode_frame_jpeg,
    parse_fscreeninfo_line_length,
    parse_vscreeninfo,
)


def test_parse_fscreeninfo_line_length():
    buf = struct.pack("16sLIIIIHHHI", b"fb0", 0, 0, 0, 0, 0, 0, 0, 0, 4096)
    assert parse_fscreeninfo_line_length(buf) == 4096
    with pytest.raises(ValueError):
        parse_fscreeninfo_line_length(b"short")


def _make_vscreeninfo(width: int, height: int, bpp: int, r_off: int, g_off: int, b_off: int) -> bytes:
    vals = [0] * 40
    vals[0] = width
    vals[1] = height
    vals[6] = bpp
    vals[8] = r_off
    vals[9] = 8
    vals[11] = g_off
    vals[12] = 8
    vals[14] = b_off
    vals[15] = 8
    return struct.pack("40I", *vals)


def test_parse_vscreeninfo_bgrx():
    buf = _make_vscreeninfo(1024, 600, 32, 16, 8, 0)
    info = parse_vscreeninfo(buf)
    assert info.width == 1024
    assert info.height == 600
    assert info.bpp == 32
    assert info.line_length == 1024 * 4
    assert info.raw_mode == "BGRX"
    assert info.frame_bytes == 1024 * 600 * 4


def test_parse_vscreeninfo_custom_stride_and_rgbx():
    buf = _make_vscreeninfo(800, 480, 32, 0, 8, 16)
    info = parse_vscreeninfo(buf, line_length=3264)
    assert info.line_length == 3264
    assert info.raw_mode == "RGBX"
    assert info.frame_bytes == 3264 * 480


def test_parse_vscreeninfo_16bpp_and_short_buffer():
    buf = _make_vscreeninfo(320, 240, 16, 11, 5, 0)
    info = parse_vscreeninfo(buf)
    assert info.raw_mode == "BGR;16"
    with pytest.raises(ValueError):
        parse_vscreeninfo(b"short")


def test_encode_frame_jpeg_bgrx_colors():
    info = FramebufferInfo(
        width=2,
        height=2,
        bpp=32,
        line_length=8,
        red_offset=16,
        green_offset=8,
        blue_offset=0,
    )
    red_bgrx = bytes([0, 0, 255, 0])
    raw = red_bgrx * 4
    jpg = encode_frame_jpeg(raw, info, quality=95)
    img = Image.open(io.BytesIO(jpg))
    assert img.size == (2, 2)
    r, g, b = img.getpixel((0, 0))
    assert r > 220 and g < 30 and b < 30
