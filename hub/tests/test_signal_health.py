"""수집 중 신호 검증: 시퀀스 손실 집계, 등급(좋음/약함/끊김), 끊김 구간 집계, 프로토콜 일시정지,
카메라 여부를 세션에 기록, 시작 시 노드 데이터 확인, DB quality 컬럼 마이그레이션."""
import sqlite3
import time

import numpy as np
import pytest

from gsense import protocol as P
from gsense.collect import Collector, ProtocolRun
from gsense.db import DB
from gsense.signal_health import GAP_MIN_S, SignalMonitor
from gsense.store import LinkBuffer, NodeState, Store


def _hdr(seq: int, node: int = 2, src: int = 1) -> P.Header:
    return P.Header(type=P.TYPE_CSI, node_id=node, flags=P.FLAG_SRC_IS_NODE, seq=seq, node_us=0, src_mac="aa:bb:cc:dd:ee:ff",
                    rssi=-50, noise_floor=-90, channel=1, bb_format=0, rate=0, src_node_id=src, rx_seq=0, rx_timestamp=0, payload_len=0)


def _feed(store: Store, seq: int, t: float, node: int = 2, src: int = 1, amp=None):
    """Push one CSI frame the way Store.ingest does, without building a datagram."""
    node_st = store.nodes.setdefault(node, NodeState(node))
    node_st.last_seen = t
    h = _hdr(seq, node, src)
    if node_st.csi_seq is not None:
        gap = (h.seq - node_st.csi_seq - 1) & 0xFFFF
        if 0 < gap < 1000:
            node_st.csi_lost += gap
    node_st.csi_seq = h.seq; node_st.csi_recv += 1
    lb = store.links.setdefault(h.link, LinkBuffer(h.link))
    lb.push(t, h, np.ones(4, np.float32) if amp is None else amp)
    store.last_csi_t = t


def test_store_counts_seq_gaps_and_wrap_but_not_reboots():
    st = Store()
    t = 1000.0
    for seq in (0, 1, 2, 5, 6):          # 3 and 4 never arrived
        _feed(st, seq, t); t += 0.02
    n = st.nodes[2]
    assert n.csi_recv == 5 and n.csi_lost == 2
    n.csi_seq = 0xFFFE
    _feed(st, 0xFFFF, t); _feed(st, 0, t + 0.02); _feed(st, 1, t + 0.04)      # u16 wrap is not loss
    assert n.csi_lost == 2
    _feed(st, 3, t + 0.06)                                                    # 2 skipped: one more lost
    assert n.csi_lost == 3
    _feed(st, 0, t + 0.08); _feed(st, 1, t + 0.10)                            # counter restarted: a reboot, not 65 k losses
    assert n.csi_lost == 3
    rep = st.signal_report(t + 0.1)
    assert rep["links"]["n1->n2"]["rate_hz"] > 0 and rep["nodes"][2]["csi_lost"] == 3


def test_bad_frames_are_counted():
    lb = LinkBuffer("x")
    h = _hdr(0)
    lb.push(1.0, h, np.array([1.0, 2.0], np.float32))
    lb.push(1.1, h, np.zeros(2, np.float32))
    lb.push(1.2, h, np.array([np.nan, 1.0], np.float32))
    assert lb.bad_frames == 2 and lb.count == 3


def test_grade_ok_warn_bad():
    st = Store()
    mon = SignalMonitor(st, 0.5)
    now = 2000.0
    # nothing at all while recording (after warm-up) -> bad
    h = mon.check(now, recording=True, session_started=now - 10)
    assert h["grade"] == "bad" and h["quality"] == 0.0
    # same silence inside the first 3 s -> warming, not bad
    assert mon.check(now, recording=True, session_started=now - 1)["grade"] == "warn"
    # two boards, both links alive at a healthy rate -> ok
    for i in range(100):
        _feed(st, i, now - 2 + i * 0.02, node=2, src=1)
        _feed(st, i, now - 2 + i * 0.02, node=1, src=2)
    for nid in (1, 2):
        st.nodes[nid].radar = P.Radar(1, 0, 100, 50, 100, 50, 100, 8, 8, [0] * 9, [0] * 9, 0, 0, 0)
        st.nodes[nid].radar_time = now
    h = mon.check(now, recording=True, session_started=now - 10)
    assert h["links_alive"] == 2 and h["links_expected"] == 2
    assert h["grade"] == "ok", h
    assert h["quality"] == 1.0
    # heavy loss over the last seconds -> warn with the loss reason
    st.nodes[2].csi_lost += 80; st.nodes[2].csi_recv += 20
    h = mon.check(now + 0.5, recording=True, session_started=now - 10)
    assert h["grade"] == "warn" and any("손실" in r for r in h["reasons"]) and h["quality"] < 1.0
    # camera promised but no pose for a while -> warn with the camera reason
    st.nodes[2].csi_lost = 0
    mon2 = SignalMonitor(st, 0.5)
    h = mon2.check(now + 0.5, recording=True, camera=True, pose_age_s=9.0, session_started=now - 10)
    assert h["camera_ok"] is False and any("카메라" in r for r in h["reasons"])
    h = mon2.check(now + 0.5, recording=True, camera=True, pose_age_s=0.4, session_started=now - 10)
    assert h["camera_ok"] is True
    # idle (no session): judged by boards online only
    assert SignalMonitor(Store()).check(now, recording=False)["grade"] == "bad"


def test_note_counts_gaps_blips_and_strip():
    mon = SignalMonitor(Store(), 0.5)
    ok = {"grade": "ok", "quality": 1.0, "loss": 0.0, "links_alive": 12, "warming": False}
    bad = {"grade": "bad", "quality": 0.0, "loss": 0.0, "links_alive": 0, "warming": False}
    t = 100.0
    ev = []
    for g in [ok, ok, bad, ok, ok] + [bad] * 8 + [ok, ok]:     # one 0.5 s blip, one 4 s gap
        ev.append(mon.note(t, g)); t += 0.5
    started = [e for e in ev if "gap_started" in e]; ended = [e for e in ev if "gap_ended" in e]
    assert len(started) == 1 and len(ended) == 1 and ended[0]["gap_ended"] == 4.0
    s = mon.session.summary(t)
    assert s["gaps"] == 1 and s["gap_s"] == 4.0 and s["blips"] == 1
    assert s["hops"]["bad"] == 9 and s["links_min"] == 0 and s["links_max"] == 12
    strip = mon.strip(t, seconds=10, step_s=1.0)
    assert "b" in strip and "o" in strip and len(strip) == 10
    assert GAP_MIN_S <= 4.0


def test_protocol_pause_freezes_the_step_clock():
    p = ProtocolRun("basic", 0.0, [{"label": "empty", "seconds": 30, "text": ""}, {"label": "still", "seconds": 45, "text": ""}])
    assert p.current(10.0)["remaining_s"] == 20.0
    p.pause(10.0)
    c = p.current(25.0)
    assert c["remaining_s"] == 20.0 and c["paused"] and c["paused_s"] == 15.0
    p.resume(25.0)
    c = p.current(30.0)
    assert c["remaining_s"] == 15.0 and not c["paused"] and p.paused_s == 15.0
    assert p.current(60.0)["index"] == 1                         # 30 s of step 0 counted, ignoring the pause
    assert p.current(200.0) is None


class _FakeDB:
    def __init__(self):
        self.windows = []
    def add_window(self, *a, **k): self.windows.append((a, k))
    def add_state(self, *a, **k): pass


class _FakeStore:
    session_id = "s"


def test_window_rows_carry_the_hop_quality():
    c = Collector(_FakeDB(), _FakeStore())
    c.hop_quality = 0.42
    c.on_hop(100.0, np.array([1.0], np.float32), ["f"], 3, 1, {})
    assert c.db.windows[0][1]["quality"] == 0.42


def test_db_quality_column_is_added_to_old_files(tmp_path):
    old = tmp_path / "old.db"
    conn = sqlite3.connect(old)
    conn.execute("CREATE TABLE windows (id INTEGER PRIMARY KEY, session TEXT, t REAL, window_s REAL, label TEXT, label_source TEXT, n_links INTEGER, n_radars INTEGER, feature_set INTEGER, features BLOB)")
    conn.execute("INSERT INTO windows(session,t,window_s,label,n_links,n_radars) VALUES('a',1,2,'walk',12,4)")
    conn.commit(); conn.close()
    db = DB(old)
    db.start_session("a", "x", {"started": 0.0}, "d")
    db.add_window("a", 2.0, 2.0, np.zeros(1, np.float32), ["f"], "walk", "manual", 6, 4, quality=0.3)
    db.flush()
    rows = db.conn.execute("SELECT quality FROM windows ORDER BY t").fetchall()
    assert rows == [(None,), (0.3,)]
    assert db.sessions()[0]["weak_windows"] == 1
    db.close()


@pytest.fixture
def hub(tmp_path, monkeypatch):
    from gsense import config as C
    from gsense import hub as H
    from gsense import store as S
    monkeypatch.setattr(C, "DATA_DIR", tmp_path)
    monkeypatch.setattr(C, "DB_PATH", tmp_path / "g.db")
    monkeypatch.setattr(C, "MQTT_ENABLED", False)
    monkeypatch.setattr(S, "DATA_DIR", tmp_path)
    monkeypatch.setattr(H, "progress_report", lambda *a, **k: None)
    h = H.Hub()
    monkeypatch.setattr(h, "_hub_record", lambda on: None)
    yield h
    if h.store.recording:
        h.set_recording(False, _quiet=True)
    h.db.close()


def test_start_collection_refuses_silence_and_starts_protocol_after_data(hub):
    r = hub.start_collection("x", {"device": "phone", "camera": True}, "basic", wait_s=0.4)
    assert not r["ok"] and not hub.store.recording and hub.db.sessions() == []
    _feed(hub.store, 0, time.time())
    r = hub.start_collection("x", {"device": "phone", "camera": False}, "basic", wait_s=0.5)
    assert r["ok"] and r["links"] == 1 and r["protocol"]["running"] and r["camera"] is False
    assert hub.collector.camera is False and hub.store.session_meta["camera"] is False
    assert not hub.start_collection("y", {}, "", wait_s=0.1)["ok"]      # already recording


def test_signal_gap_pauses_protocol_and_lands_in_session_meta(hub):
    from gsense.inference import RoomState
    now0 = time.time()
    _feed(hub.store, 0, now0)
    r = hub.start_collection("x", {"device": "phone", "camera": True}, "basic", wait_s=0.5)
    assert r["ok"]
    hub.store.session_meta["started"] = now0 - 10                       # past the warm-up allowance
    p = hub.collector.protocol
    d = {}
    for i in range(4):                                                  # links alive: ok hops
        _feed(hub.store, i + 1, now0 + i * 0.5)
        hub._watch_signal(now0 + i * 0.5, d)
    assert d["signal"]["grade"] in ("ok", "warn") and p.pause_since is None
    t = now0 + 10                                                       # nothing for 5 s: gap, pause
    for i in range(10):
        hub._watch_signal(t + i * 0.5, d)
    assert d["signal"]["grade"] == "bad" and p.pause_since is not None
    assert hub.collector.hop_quality == 0.0
    assert [e["kind"] for e in hub.events if e["kind"].startswith("signal")] == ["signal_gap"]
    assert any(e["kind"] == "camera_stale" for e in hub.events)
    _feed(hub.store, 100, t + 5.0); hub.collector.last_pose_t = t + 5.0
    hub._watch_signal(t + 5.0, d)
    assert p.pause_since is None and p.paused_s > 0
    kinds = [e["kind"] for e in hub.events]
    assert "signal_ok" in kinds and "camera_ok" in kinds
    st = hub.collector.status(t + 5.0)
    assert st["camera"] is True and st["signal"]["session"]["gaps"] == 1 and st["signal"]["strip"]
    sid = hub.store.session_id
    hub.set_recording(False, _quiet=True)
    row = next(r for r in hub.db.sessions() if r["session_id"] == sid)
    assert row["signal"]["gaps"] == 1 and row["signal"]["gap_s"] >= 4.5
    assert row["meta"]["camera"] is True


def test_ingest_path_tracks_seq_loss_from_real_datagrams():
    from gsense.simulator import make_csi
    st = Store()
    rng = np.random.default_rng(0)
    t = 3000.0
    for seq in (0, 1, 2, 6, 7):                                   # 3, 4, 5 lost on the way
        hdr = {"type": P.TYPE_CSI, "node_id": 2, "flags": P.FLAG_SRC_IS_NODE, "seq": seq, "src_node_id": 1, "bb_format": 2}
        assert st.ingest(P.build_datagram(hdr, make_csi(52, t, 0.1, rng)), ("127.0.0.1", 1), t) is not None
        t += 0.02
    n = st.nodes[2]
    assert n.csi_recv == 5 and n.csi_lost == 3
    assert st.links["n1->n2"].bad_frames == 0
