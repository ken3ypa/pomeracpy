import fcntl
import os
import struct
import threading
import time

EV_SYN = 0x00
EV_KEY = 0x01
SYN_REPORT = 0x00

UI_SET_EVBIT = 0x40045564
UI_SET_KEYBIT = 0x40045565
UI_DEV_CREATE = 0x5501
UI_DEV_DESTROY = 0x5502
BUS_USB = 0x03

KEY_LEFTSHIFT = 42

CODE_MAP: dict[str, int] = {
    "Escape": 1,
    "Digit1": 2, "Digit2": 3, "Digit3": 4, "Digit4": 5, "Digit5": 6,
    "Digit6": 7, "Digit7": 8, "Digit8": 9, "Digit9": 10, "Digit0": 11,
    "Minus": 12, "Equal": 13, "Backspace": 14, "Tab": 15,
    "KeyQ": 16, "KeyW": 17, "KeyE": 18, "KeyR": 19, "KeyT": 20,
    "KeyY": 21, "KeyU": 22, "KeyI": 23, "KeyO": 24, "KeyP": 25,
    "BracketLeft": 26, "BracketRight": 27, "Enter": 28, "ControlLeft": 29,
    "KeyA": 30, "KeyS": 31, "KeyD": 32, "KeyF": 33, "KeyG": 34,
    "KeyH": 35, "KeyJ": 36, "KeyK": 37, "KeyL": 38, "Semicolon": 39,
    "Quote": 40, "Backquote": 41, "ShiftLeft": 42, "Backslash": 43,
    "KeyZ": 44, "KeyX": 45, "KeyC": 46, "KeyV": 47, "KeyB": 48,
    "KeyN": 49, "KeyM": 50, "Comma": 51, "Period": 52, "Slash": 53,
    "ShiftRight": 54, "AltLeft": 56, "Space": 57, "CapsLock": 58,
    "F1": 59, "F2": 60, "F3": 61, "F4": 62, "F5": 63, "F6": 64,
    "F7": 65, "F8": 66, "F9": 67, "F10": 68, "F11": 87, "F12": 88,
    "ZenkakuHankaku": 85, "IntlRo": 89, "Convert": 92, "KanaMode": 93, "NonConvert": 94,
    "ControlRight": 97, "AltRight": 100, "Home": 102, "ArrowUp": 103,
    "PageUp": 104, "ArrowLeft": 105, "ArrowRight": 106, "End": 107,
    "ArrowDown": 108, "PageDown": 109, "Insert": 110, "Delete": 111,
    "IntlYen": 124, "MetaLeft": 125, "MetaRight": 126,
}

_ALPHA_NUM: dict[str, tuple[int, bool]] = {
    "a": (30, False), "b": (48, False), "c": (46, False), "d": (32, False),
    "e": (18, False), "f": (33, False), "g": (34, False), "h": (35, False),
    "i": (23, False), "j": (36, False), "k": (37, False), "l": (38, False),
    "m": (50, False), "n": (49, False), "o": (24, False), "p": (25, False),
    "q": (16, False), "r": (19, False), "s": (31, False), "t": (20, False),
    "u": (22, False), "v": (47, False), "w": (17, False), "x": (45, False),
    "y": (21, False), "z": (44, False),
    "0": (11, False), "1": (2, False), "2": (3, False), "3": (4, False),
    "4": (5, False), "5": (6, False), "6": (7, False), "7": (8, False),
    "8": (9, False), "9": (10, False),
    " ": (57, False), "\t": (15, False), "\n": (28, False),
}

for _ch, (_kc, _) in list(_ALPHA_NUM.items()):
    if "a" <= _ch <= "z":
        _ALPHA_NUM[_ch.upper()] = (_kc, True)

LAYOUT_CHAR_MAP: dict[str, dict[str, tuple[int, bool]]] = {
    "jis": {
        **_ALPHA_NUM,
        "!": (2, True), '"': (3, True), "#": (4, True), "$": (5, True),
        "%": (6, True), "&": (7, True), "'": (8, True), "(": (9, True),
        ")": (10, True), "-": (12, False), "=": (12, True), "^": (13, False),
        "~": (13, True), "\\": (124, False), "|": (124, True), "@": (26, False),
        "`": (26, True), "[": (27, False), "{": (27, True), ";": (39, False),
        "+": (39, True), ":": (40, False), "*": (40, True), "]": (43, False),
        "}": (43, True), ",": (51, False), "<": (51, True), ".": (52, False),
        ">": (52, True), "/": (53, False), "?": (53, True), "_": (89, True),
    },
    "us": {
        **_ALPHA_NUM,
        "!": (2, True), "@": (3, True), "#": (4, True), "$": (5, True),
        "%": (6, True), "^": (7, True), "&": (8, True), "*": (9, True),
        "(": (10, True), ")": (11, True), "-": (12, False), "_": (12, True),
        "=": (13, False), "+": (13, True), "[": (26, False), "{": (26, True),
        "]": (27, False), "}": (27, True), "\\": (43, False), "|": (43, True),
        ";": (39, False), ":": (39, True), "'": (40, False), '"': (40, True),
        "`": (41, False), "~": (41, True), ",": (51, False), "<": (51, True),
        ".": (52, False), ">": (52, True), "/": (53, False), "?": (53, True),
    },
}


def text_to_key_events(text: str, layout: str = "jis") -> list[tuple[int, bool]]:
    table = LAYOUT_CHAR_MAP.get(layout)
    if table is None:
        raise ValueError(f"Unsupported keyboard layout: {layout}")
    events: list[tuple[int, bool]] = []
    for ch in text.replace("\r\n", "\n").replace("\r", "\n"):
        mapping = table.get(ch)
        if mapping is None:
            continue
        keycode, need_shift = mapping
        if need_shift:
            events.append((KEY_LEFTSHIFT, True))
        events.append((keycode, True))
        events.append((keycode, False))
        if need_shift:
            events.append((KEY_LEFTSHIFT, False))
    return events


def pack_input_event(ev_type: int, code: int, value: int, timestamp: float | None = None) -> bytes:
    now = time.time() if timestamp is None else timestamp
    sec = int(now)
    usec = int((now - sec) * 1_000_000)
    return struct.pack("llHHi", sec, usec, ev_type, code, value)


class VirtualKeyboard:
    def __init__(self, device_path: str = "/dev/uinput", name: bytes = b"pomeracpy-kbd"):
        self.lock = threading.Lock()
        self.fd = os.open(device_path, os.O_WRONLY | os.O_NONBLOCK)
        fcntl.ioctl(self.fd, UI_SET_EVBIT, EV_KEY)
        fcntl.ioctl(self.fd, UI_SET_EVBIT, EV_SYN)
        for keycode in set(CODE_MAP.values()):
            fcntl.ioctl(self.fd, UI_SET_KEYBIT, keycode)
        uinput_user_dev = struct.pack(
            "80sHHHHi" + "i" * 64 * 4,
            name.ljust(80, b"\x00"),
            BUS_USB, 0x1209, 0x2500, 1, 0,
            *([0] * (64 * 4)),
        )
        os.write(self.fd, uinput_user_dev)
        fcntl.ioctl(self.fd, UI_DEV_CREATE)
        time.sleep(0.1)

    def send(self, keycode: int, down: bool) -> None:
        now = time.time()
        ev_key = pack_input_event(EV_KEY, keycode, 1 if down else 0, timestamp=now)
        ev_syn = pack_input_event(EV_SYN, SYN_REPORT, 0, timestamp=now)
        with self.lock:
            os.write(self.fd, ev_key)
            os.write(self.fd, ev_syn)

    def type_text(self, text: str, layout: str = "jis", delay: float = 0.008) -> int:
        events = text_to_key_events(text, layout=layout)
        for keycode, down in events:
            self.send(keycode, down)
            if delay > 0:
                time.sleep(delay)
        return len(events)

    def close(self) -> None:
        try:
            fcntl.ioctl(self.fd, UI_DEV_DESTROY)
        finally:
            os.close(self.fd)
