# Run on ESP: mpremote connect COM13 run scripts/board_uart_sniff.py
# Type on CH9350 keyboard during the countdown (not laptop keys).
from machine import Pin, UART
import time

uart = UART(1, baudrate=115200, tx=Pin(2), rx=Pin(1))
print("UART sniff 20s — type on CH9350 now")
frames = 0
bytes_seen = 0
last_hex = ""
end = time.ticks_add(time.ticks_ms(), 20_000)

while time.ticks_diff(end, time.ticks_ms()) > 0:
    if uart.any():
        chunk = uart.read(uart.any())
        if chunk:
            bytes_seen += len(chunk)
            last_hex = chunk[-16:].hex()
        i = 0
        while i <= len(chunk) - 3:
            if chunk[i] == 0x57 and chunk[i + 1] == 0xAB:
                cmd = chunk[i + 2]
                if cmd == 0x01 and i + 11 <= len(chunk):
                    frames += 1
                    i += 11
                elif cmd in (0x83, 0x88) and i + 4 <= len(chunk):
                    ln = chunk[i + 3]
                    frames += 1
                    i += min(4 + ln, len(chunk) - i)
                elif cmd == 0x82:
                    i += min(4, len(chunk) - i)
                else:
                    i += 1
            else:
                i += 1
    else:
        time.sleep_ms(20)

print("SNIFF_BYTES", bytes_seen)
print("SNIFF_FRAMES", frames)
print("SNIFF_LAST_HEX", last_hex)
if frames > 0:
    print("PASS_UART_CH9350")
elif bytes_seen > 0:
    print("WARN_BYTES_NO_SYNC_57AB01")
else:
    print("FAIL_NO_UART_DATA")