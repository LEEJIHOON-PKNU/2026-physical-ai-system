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


def test_snapshot_roundtrip():
    d = {"state": "moving", "activity": "walk", "activity_conf": 0.8, "presence_score": 0.95, "breath_bpm": 14.5, "breath_conf": 0.6,
         "zone_node": 2, "people": 1, "sleep": "awake", "nodes_online": 2, "motion_index": 0.1234, "jerk": 0.05, "cadence_hz": 1.8,
         "still_s": 0, "radar_distance_cm": 180, "epoch": 1_780_000_000, "uptime_s": 3600, "alert": False, "armed": True,
         "intrusion": False, "raw_streaming": True, "calibrated": True, "wifi_up": True,
         "nodes": [{"node_id": 1, "online": True, "radar_state": 1, "radar_mov_e": 70, "radar_stat_e": 10, "radar_det_cm": 180,
                    "breath_bpm": 0, "age_s": 0, "motion": 0.1234, "bat_mv": 0, "hub": True, "radar_ok": True, "streaming": True},
                   {"node_id": 2, "online": True, "radar_state": 0, "radar_mov_e": 0, "radar_stat_e": 0, "radar_det_cm": 0,
                    "breath_bpm": 14.5, "age_s": 1, "motion": 0.02, "bat_mv": 3900, "espnow": True, "radar_ok": True}]}
    b = P.pack_snapshot(d)
    assert len(b) == P.SNAPSHOT_SIZE == 142
    s = P.parse_snapshot(b)
    assert s["state"] == "moving" and s["activity"] == "walk" and s["people"] == 1 and s["armed"] and s["calibrated"] and s["wifi_up"]
    assert abs(s["motion_index"] - 0.1234) < 1e-4 and s["breath_bpm"] == 14.5 and s["epoch"] == 1_780_000_000
    assert len(s["nodes"]) == 2 and s["nodes"][0]["hub"] and s["nodes"][1]["espnow"] and s["nodes"][1]["bat_mv"] == 3900
    assert P.parse_snapshot(b[:100]) is None


def test_truncated_radar_and_stats_do_not_raise():
    assert P.parse_radar(b"\0" * 10) is None
    assert P.parse_stats(b"\0" * 10) is None
