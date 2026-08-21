import numpy as np

from gsense import protocol as P


def test_header_roundtrip():
    payload = bytes(range(64)) * 2
    d = P.build_datagram({"type": P.TYPE_CSI, "node_id": 2, "flags": P.FLAG_SRC_IS_NODE, "seq": 77,
                          "node_us": 123456, "src_mac": "AA:BB:CC:00:00:01", "rssi": -48, "noise_floor": -93,
                          "channel": 6, "bb_format": 4, "rate": 11, "src_node_id": 1, "rx_seq": 5, "rx_timestamp": 999},
                         payload)
    assert len(d) == 32 + 128
    h = P.parse_header(d)
    assert h is not None and h.type == P.TYPE_CSI and h.node_id == 2 and h.seq == 77
    assert h.src_mac == "AA:BB:CC:00:00:01" and h.rssi == -48 and h.noise_floor == -93
    assert h.bb_format == 4 and h.src_node_id == 1 and h.payload_len == 128
    assert h.link == "n1->n2"


def test_csi_complex():
    raw = np.array([1, 2, 3, 4, -5, 6], dtype=np.int8).tobytes()   # (im,re) pairs
    h = P.csi_complex(raw)
    assert h.shape == (3,)
    assert h[0] == 2 + 1j and h[2] == 6 - 5j


def test_radar_roundtrip():
    r = P.Radar(3, 1, 150, 80, 160, 40, 150, 8, 8, list(range(9)), list(range(9, 18)), 60, 1, 42)
    b = P.pack_radar(r)
    assert len(b) == 36
    r2 = P.parse_radar(b)
    assert r2 == r


def test_bad_magic():
    assert P.parse_header(b"XX" + bytes(40)) is None
