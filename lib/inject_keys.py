"""Keep lock/key LED state aligned when keys are injected (DuckyScript / remote)."""

CAPS_HID = 57


def after_injected_keys(key_lock, log, key_codes) -> None:
    if CAPS_HID not in key_codes:
        return
    key_lock.flip_caps_lock_state_only()
    if log is not None:
        log.add([], {CAPS_HID})