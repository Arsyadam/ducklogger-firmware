from machine import Pin
import neopixel
import time


PIN_NUM = 48  
NUM_LEDS = 1

np = neopixel.NeoPixel(Pin(PIN_NUM), NUM_LEDS)

for _ in range(5):
    np[0] = (0, 255, 0)  # ON
    np.write()
    time.sleep(0.2)

    np[0] = (0, 0, 0)        # OFF
    np.write()
    time.sleep(0.2)

# main
from machine import UART
from uart_buffer import UARTBuffer
from key_led import KeyboardLED
from logger import Log
from keyboard import Keyboard
import asyncio

uart = UART(1, baudrate=115200, tx=Pin(2), rx=Pin(1) )

buffer = UARTBuffer(uart)
led = KeyboardLED(uart)
log = Log(20_000, led) # flush to file when there's 20,000 char in the buffer
kbd = Keyboard()

from api import DuckLoggerAPI
from mapper import HIDEncoder, mod_map
from duckyscript import DuckyScript
from inject_keys import after_injected_keys
from queue import Queue
from cloud_client import cloud_enabled, cloud_loop
import captive_portal
import keyboard_stats
import network
import wifi_radio
radio_mode, radio_ip = wifi_radio.start()
pairing_mode = (radio_mode == "ap") or (not cloud_enabled())

encoder = HIDEncoder()

async def main():
    api = DuckLoggerAPI(pairing_mode=pairing_mode, setup_url="http://" + radio_ip + "/setup")
    remote_keys = api.keys
    scripts = api.scripts
    script_execution = api.script_execution
    asyncio.create_task(api.start_server())
    if radio_mode == "ap":
        captive_portal.ensure_captive_dns(radio_ip, asyncio.create_task)
    elif cloud_enabled():
        log.cloud_queue = Queue()
        asyncio.create_task(cloud_loop(log, scripts, script_execution))
    last_activity = time.ticks_ms()
    last_cloud_flush = time.ticks_ms()
    last_ap_check = time.ticks_ms()
    cloud_periodic_ms = 800
    ap_check_ms = 30000
    use_cloud = cloud_enabled() and log.cloud_queue is not None

    while True:
        now = time.ticks_ms()
        if pairing_mode and radio_mode == "ap":
            if time.ticks_diff(now, last_ap_check) >= ap_check_ms:
                if not wifi_radio.ap_is_healthy():
                    radio_ip = wifi_radio.ensure_pairing_ap()
                    captive_portal.ensure_captive_dns(radio_ip, asyncio.create_task)
                last_ap_check = now
        if use_cloud:
            if time.ticks_diff(now, last_cloud_flush) >= cloud_periodic_ms:
                log.flush_if_pending()
                last_cloud_flush = now
        elif time.ticks_diff(now, last_activity) >= 10_000:
            log.flush_if_pending()
            last_activity = now

        if not scripts.is_empty():
            ducky_script = DuckyScript(scripts.dequeue(), kbd, key_lock=led, log=log)
            try:
                await ducky_script.inject()
                script_execution.enqueue("Success")
            except ValueError as e:
                script_execution.enqueue(str(e))

        if not remote_keys.is_empty():
            key = remote_keys.dequeue()
            key_codes = encoder.key_parser(key)
            kbd.send_keys(key_codes) # press 
            await asyncio.sleep_ms(20)
            kbd.send_keys([]) # release
            after_injected_keys(led, log, key_codes)
            continue

        if not uart.any():
            await asyncio.sleep(0)
            continue

        try:
            frame = await buffer.get_frame()
        except Exception as exc:
            print("uart frame error:", exc)
            await asyncio.sleep_ms(20)
            continue

        led.update_led(frame)
        kbd.emulate(frame)

        modifiers = kbd.get_modifiers(frame)
        keys = kbd.get_keys(frame)
        press_str = log.add(modifiers, keys)
        keyboard_stats.note_frame(len(keys), press_str or "")

        last_activity = time.ticks_ms()


try:
    asyncio.run(main())
except Exception as exc:
    import sys

    with open("boot_error.txt", "w") as err_file:
        sys.print_exception(exc, err_file)
    raise

