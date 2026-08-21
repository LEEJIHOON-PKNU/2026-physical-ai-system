"""Binary UDP protocol shared with firmware/csi-node/protocol.h (byte-exact).

Every datagram = 32-byte header + payload.  Little-endian, packed.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Optional

import numpy as np

MAGIC = b"GS"
VERSION = 1

TYPE_CSI = 1
TYPE_RADAR = 2
TYPE_STATS = 3
TYPE_VITAL = 4          # v0.5: gp_vital_t (respiration / cadence report), 64 bytes

FLAG_FIRST_WORD_INVALID = 0x01
FLAG_PROMISC = 0x02
FLAG_SRC_IS_AP = 0x04
FLAG_SRC_IS_NODE = 0x08

# magic(2) ver type node flags seq(u16) node_us(u32) mac(6) rssi noise ch bb rate src_node rx_seq(u16) rx_ts(u32) len(u16)
HEADER = struct.Struct("<2sBBBBHI6sbbBBBBHIH")
assert HEADER.size == 32

RADAR = struct.Struct("<BBHBHBHBB9s9sBBI")
assert RADAR.size == 36

STATS = struct.Struct("<IIIIIHbBHHI")
assert STATS.size == 32

# gp_vital_t: magic(2) node n best bpm_x2 conf snr_x4 cadence_e2(u16) periodicity still_s node_ms(u32) + 6 x gp_linkvital_t
LINKVITAL = struct.Struct("<BBBBHBB")
assert LINKVITAL.size == 8
VITAL_HEAD = struct.Struct("<2sBBBBBBHBBI")
assert VITAL_HEAD.size == 16
VITAL_SIZE = VITAL_HEAD.size + 6 * LINKVITAL.size
assert VITAL_SIZE == 64

BB_FORMAT_NAMES = {0: "11b", 1: "11g", 2: "HT", 3: "VHT", 4: "HE_SU", 5: "HE_MU", 6: "HE_ERSU", 7: "HE_TB"}


@dataclass(slots=True)
class Header:
    type: int
    node_id: int
    flags: int
    seq: int
    node_us: int
    src_mac: str
    rssi: int
    noise_floor: int
    channel: int
    bb_format: int
    rate: int
    src_node_id: int
    rx_seq: int
    rx_timestamp: int
    payload_len: int

    @property
    def link(self) -> str:
        """Directional link id: '<src>-><node>' using node ids when known."""
        src = f"n{self.src_node_id}" if self.src_node_id else ("ap" if self.flags & FLAG_SRC_IS_AP else self.src_mac[-5:])
        return f"{src}->n{self.node_id}"


@dataclass(slots=True)
class Radar:
    state: int
    engineering: int
    moving_cm: int
    moving_energy: int
    static_cm: int
    static_energy: int
    detect_cm: int
    max_moving_gate: int
    max_static_gate: int
    moving_gate: list[int]
    static_gate: list[int]
    light: int
    out_pin: int
    frame_count: int

    def as_dict(self) -> dict:
        return {
            "state": self.state, "eng": self.engineering,
            "mov_cm": self.moving_cm, "mov_e": self.moving_energy,
            "stat_cm": self.static_cm, "stat_e": self.static_energy,
            "det_cm": self.detect_cm, "gates_m": self.moving_gate, "gates_s": self.static_gate,
            "light": self.light, "out": self.out_pin, "n": self.frame_count,
        }


@dataclass(slots=True)
class Stats:
    uptime_s: int
    csi_rx_total: int
    csi_dropped: int
    udp_sent: int
    probe_tx: int
    probe_hz: int
    wifi_rssi: int
    phy_mode: int
    bat_mv: int
    free_heap_kb: int
    radar_frames: int

    def as_dict(self) -> dict:
        return self.__dict__ if not hasattr(self, "__slots__") else {k: getattr(self, k) for k in self.__slots__}


@dataclass(slots=True)
class LinkVital:
    src_node: int
    bpm: float
    conf: float
    snr: float
    cadence_hz: float
    periodicity: float
    still_s: int

    def as_dict(self) -> dict:
        return {"src_node": self.src_node, "bpm": self.bpm, "conf": self.conf, "snr": self.snr,
                "cadence_hz": self.cadence_hz, "periodicity": self.periodicity, "still_s": self.still_s}


@dataclass(slots=True)
class Vital:
    node_id: int
    best_link: int
    bpm: float
    conf: float
    snr: float
    cadence_hz: float
    periodicity: float
    still_s: int
    node_ms: int
    links: list

    def as_dict(self) -> dict:
        return {"node": self.node_id, "bpm": self.bpm, "conf": self.conf, "snr": self.snr, "cadence_hz": self.cadence_hz,
                "periodicity": self.periodicity, "still_s": self.still_s, "node_ms": self.node_ms,
                "links": [l.as_dict() for l in self.links]}


def parse_vital(payload: bytes) -> Optional[Vital]:
    if len(payload) < VITAL_SIZE:
        return None
    (magic, node, n, best, bpm2, conf, snr4, cad, per, still, node_ms) = VITAL_HEAD.unpack_from(payload, 0)
    if magic != b"GV":
        return None
    links = []
    for i in range(min(n, 6)):
        (src, lb, lc, ls, lcad, lper, lstill) = LINKVITAL.unpack_from(payload, VITAL_HEAD.size + i * LINKVITAL.size)
        links.append(LinkVital(src, lb / 2.0, lc / 100.0, ls / 4.0, lcad / 100.0, lper / 100.0, lstill))
    return Vital(node, best, bpm2 / 2.0, conf / 100.0, snr4 / 4.0, cad / 100.0, per / 100.0, still, node_ms, links)


def pack_vital(v: Vital) -> bytes:
    head = VITAL_HEAD.pack(b"GV", v.node_id, len(v.links), v.best_link, int(v.bpm * 2) & 0xFF, int(v.conf * 100) & 0xFF,
                           min(255, int(v.snr * 4)), int(v.cadence_hz * 100) & 0xFFFF, int(v.periodicity * 100) & 0xFF,
                           min(255, int(v.still_s)), v.node_ms & 0xFFFFFFFF)
    body = b""
    for l in v.links[:6]:
        body += LINKVITAL.pack(l.src_node, int(l.bpm * 2) & 0xFF, int(l.conf * 100) & 0xFF, min(255, int(l.snr * 4)),
                               int(l.cadence_hz * 100) & 0xFFFF, int(l.periodicity * 100) & 0xFF, min(255, int(l.still_s)))
    body = body.ljust(6 * LINKVITAL.size, b"\0")
    return head + body


def mac_str(b: bytes) -> str:
    return ":".join(f"{x:02X}" for x in b)


def parse_header(data: bytes) -> Optional[Header]:
    if len(data) < HEADER.size:
        return None
    (magic, ver, typ, node, flags, seq, node_us, mac, rssi, noise, ch, bb, rate, src_node,
     rx_seq, rx_ts, plen) = HEADER.unpack_from(data, 0)
    if magic != MAGIC or ver != VERSION:
        return None
    if len(data) < HEADER.size + plen:
        return None
    return Header(typ, node, flags, seq, node_us, mac_str(mac), rssi, noise, ch, bb, rate,
                  src_node, rx_seq, rx_ts, plen)


def parse_radar(payload: bytes) -> Radar:
    (state, eng, mov_cm, mov_e, stat_cm, stat_e, det_cm, max_m, max_s, gm, gs, light, out, n) = RADAR.unpack_from(payload, 0)
    return Radar(state, eng, mov_cm, mov_e, stat_cm, stat_e, det_cm, max_m, max_s, list(gm), list(gs), light, out, n)


def parse_stats(payload: bytes) -> Stats:
    return Stats(*STATS.unpack_from(payload, 0))


def csi_complex(payload: bytes, first_word_invalid: bool = False) -> np.ndarray:
    """int8 [imag, real, imag, real, ...] -> complex64 per subcarrier.

    Espressif stores each subcarrier as (imaginary, real) int8 pairs.  On the
    ESP32-C6 an HT20 PPDU yields 64 pairs (128 B); an HE20 PPDU yields a
    ~532 B buffer (256 bins, 242 active tones).  We do not reorder bins here;
    downstream code works on |H| and uses per-bin statistics, so the
    physical subcarrier index does not matter for activity sensing.
    """
    a = np.frombuffer(payload, dtype=np.int8)
    if a.size % 2:
        a = a[:-1]
    im = a[0::2].astype(np.float32)
    re = a[1::2].astype(np.float32)
    h = re + 1j * im
    if first_word_invalid and h.size >= 2:
        h = h[2:]
    return h.astype(np.complex64)


def build_datagram(header_fields: dict, payload: bytes) -> bytes:
    """Inverse of parse_header; used by the simulator and tests."""
    f = header_fields
    mac = bytes(int(x, 16) for x in f.get("src_mac", "00:00:00:00:00:00").split(":"))
    hdr = HEADER.pack(MAGIC, VERSION, f["type"], f["node_id"], f.get("flags", 0), f.get("seq", 0) & 0xFFFF,
                      f.get("node_us", 0) & 0xFFFFFFFF, mac, f.get("rssi", -50), f.get("noise_floor", -95),
                      f.get("channel", 1), f.get("bb_format", 2), f.get("rate", 0), f.get("src_node_id", 0),
                      f.get("rx_seq", 0) & 0xFFFF, f.get("rx_timestamp", 0) & 0xFFFFFFFF, len(payload))
    return hdr + payload


def pack_radar(r: Radar) -> bytes:
    return RADAR.pack(r.state, r.engineering, r.moving_cm, r.moving_energy, r.static_cm, r.static_energy,
                      r.detect_cm, r.max_moving_gate, r.max_static_gate, bytes(r.moving_gate[:9]).ljust(9, b"\0"),
                      bytes(r.static_gate[:9]).ljust(9, b"\0"), r.light, r.out_pin, r.frame_count)
