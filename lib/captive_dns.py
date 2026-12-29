import asyncio
import socket


def build_dns_response(query: bytes, ip: str) -> bytes:
    if len(query) < 12:
        return b""
    tid = query[:2]
    flags = b"\x81\x80"
    counts = b"\x00\x01\x00\x01\x00\x00\x00\x00"
    question = query[12:]
    ip_bytes = bytes(int(part) for part in ip.split("."))
    answer = b"\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x3c\x00\x04" + ip_bytes
    return tid + flags + counts + question + answer


async def run(ip: str = "192.168.4.1"):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setblocking(False)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    except Exception:
        pass

    bound = False
    for addr in (ip, "0.0.0.0"):
        try:
            sock.bind((addr, 53))
            bound = True
            print("Captive DNS on", addr, "->", ip)
            break
        except OSError as exc:
            print("Captive DNS bind failed", addr, exc)

    if not bound:
        sock.close()
        return

    try:
        while True:
            try:
                data, addr = sock.recvfrom(512)
                resp = build_dns_response(data, ip)
                if resp:
                    sock.sendto(resp, addr)
            except OSError as exc:
                if exc.args and exc.args[0] in (11, 35, 115):  # EAGAIN / WSAEWOULDBLOCK
                    await asyncio.sleep_ms(20)
                else:
                    await asyncio.sleep_ms(50)
    finally:
        sock.close()