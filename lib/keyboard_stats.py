"""In-memory UART/keyboard counters for /diag/keyboard (no panel required)."""

_frames = 0
_logged_chars = 0
_last_press = ""


def note_frame(key_count: int, press_str: str) -> None:
    global _frames, _logged_chars, _last_press
    _frames += 1
    if press_str:
        _logged_chars += len(press_str)
        _last_press = press_str[-48:]


def snapshot():
    return {
        "uart_frames": _frames,
        "logged_chars": _logged_chars,
        "last_press": _last_press,
    }


def reset():
    global _frames, _logged_chars, _last_press
    _frames = 0
    _logged_chars = 0
    _last_press = ""