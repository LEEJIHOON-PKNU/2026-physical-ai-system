"""asyncio UDP server: every datagram from a node goes straight into the Store."""
from __future__ import annotations

import asyncio
import socket
import struct

from .store import Store


class _Proto(asyncio.DatagramProtocol):
    def __init__(self, store: Store):
        self.store = store
        self.transport = None

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data: bytes, addr):
        self.store.ingest(data, addr)

    def error_received(self, exc):
        print(f"[collector] udp error: {exc}")


async def start_udp(store: Store, host: str, port: int):
    loop = asyncio.get_running_loop()
    transport, proto = await loop.create_datagram_endpoint(lambda: _Proto(store), local_addr=(host, port),
                                                           reuse_port=False)
    sock = transport.get_extra_info("socket")
    if sock is not None:
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
        except OSError:
            pass
    print(f"[collector] listening udp://{host}:{port}")
    return transport


def local_ip(probe_host: str = "8.8.8.8") -> str:
    """The LAN IP nodes can reach (no packets are actually sent)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect((probe_host, 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def _broadcast_targets(ip: str) -> list[str]:
    """255.255.255.255 plus the /24 directed broadcast of our LAN IP (some stacks drop one of them)."""
    targets = ["255.255.255.255"]
    parts = ip.split(".")
    if len(parts) == 4 and ip != "127.0.0.1":
        targets.append(".".join(parts[:3] + ["255"]))
    return targets


async def start_beacon(udp_port: int, beacon_port: int, interval_s: float = 2.0, advertise_ip: str = ""):
    """v0.7: announce this server to the ESP hub -- "GSLAB" + u16 udp_port, broadcast every
    interval_s.  The hub adopts the sender's IP:port and starts streaming; nobody types an
    address.  Runs until cancelled."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    sock.setblocking(False)
    payload = b"GSLAB" + struct.pack("<H", udp_port)
    print(f"[collector] beacon every {interval_s:g}s on udp/{beacon_port} (hub auto-discovers {advertise_ip or local_ip()}:{udp_port})")
    try:
        while True:
            for target in _broadcast_targets(advertise_ip or local_ip()):
                try:
                    sock.sendto(payload, (target, beacon_port))
                except OSError:
                    pass
            await asyncio.sleep(interval_s)
    finally:
        sock.close()
