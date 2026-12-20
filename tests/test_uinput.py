import struct
import pytest

from pomeracpy.uinput import CODE_MAP, EV_KEY, KEY_LEFTSHIFT, pack_input_event, text_to_key_events


def test_pack_input_event_structure():
    packed = pack_input_event(EV_KEY, CODE_MAP["Enter"], 1, timestamp=1234.5)
    assert len(packed) == struct.calcsize("llHHi")
    sec, usec, ev_type, code, value = struct.unpack("llHHi", packed)
    assert sec == 1234
    assert usec == 500000
    assert ev_type == EV_KEY
    assert code == 28
    assert value == 1


def test_text_to_key_events_jis_symbols():
    events = text_to_key_events("a@:_=", layout="jis")
    assert events == [
        (30, True), (30, False),
        (26, True), (26, False),
        (40, True), (40, False),
        (KEY_LEFTSHIFT, True), (89, True), (89, False), (KEY_LEFTSHIFT, False),
        (KEY_LEFTSHIFT, True), (12, True), (12, False), (KEY_LEFTSHIFT, False),
    ]


def test_text_to_key_events_us_symbols():
    events = text_to_key_events("A@=", layout="us")
    assert events == [
        (KEY_LEFTSHIFT, True), (30, True), (30, False), (KEY_LEFTSHIFT, False),
        (KEY_LEFTSHIFT, True), (3, True), (3, False), (KEY_LEFTSHIFT, False),
        (13, True), (13, False),
    ]


def test_text_to_key_events_invalid_layout():
    with pytest.raises(ValueError):
        text_to_key_events("abc", layout="dvorak")
