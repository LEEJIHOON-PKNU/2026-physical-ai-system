"""수집 안전장치: 라벨 어휘 통일, 살아 있는 링크 세기, 무신호 창 미저장, 미종료 세션 정리,
빠른 캡처(서버 확인 뒤 라벨), 세션 자동 종료, 스트림 감시(재요청 + 경고)."""
import time
from pathlib import Path

import numpy as np
import pytest

from gsense.collect import CLASSES, Collector, LABEL_MAP, PROTOCOLS, canon_label
from gsense.db import DB
from gsense.store import LinkBuffer, Store


def test_canon_label_unifies_spellings():
    assert canon_label("stand") == "still" and canon_label("standing") == "still"
    assert canon_label("fall") == "fall" and canon_label(" walk ") == "walk"
    assert canon_label("") == "" and canon_label(None) is None and canon_label("dance") is None
    assert all(s["label"] in CLASSES or s["label"] == "" for p in PROTOCOLS.values() for s in p["steps"])
    assert all(v in CLASSES for v in LABEL_MAP.values() if v)


def test_alive_links_ignores_dead_ones():
    st = Store()
    now = time.time()
    st.links["a->b"] = LinkBuffer("a->b"); st.links["a->b"].times.append(now - 0.3)
    st.links["c->d"] = LinkBuffer("c->d"); st.links["c->d"].times.append(now - 90)     # died a minute ago
    assert len(st.links) == 2 and st.alive_links(now) == 1


class _FakeStore:
    session_id = "s"


class _FakeDB:
    def __init__(self):
        self.windows = []; self.states = []
    def add_window(self, *a, **k): self.windows.append(a)
    def add_state(self, *a, **k): self.states.append(a)


def test_dead_hop_is_counted_not_stored():
    c = Collector(_FakeDB(), _FakeStore())
    names = ["f"]
    c.on_hop(100.0, np.array([0.0], np.float32), names, 0, 0, {})
    assert c.dead_hops == 1 and c.db.windows == []
    c.on_hop(100.5, np.array([1.0], np.float32), names, 12, 4, {})
    assert c.windows_written == 1 and len(c.db.windows) == 1


def test_manual_label_rejects_unknown_and_canonicalises():
    c = Collector(_FakeDB(), _FakeStore())
    c.add_manual(1.0, "stand")
    assert c.window_label(0.0, 2.0) == ("still", "manual")
    with pytest.raises(ValueError):
        c.add_manual(2.0, "dance")


def test_close_open_sessions(tmp_path):
    db = DB(tmp_path / "g.db")
    db.start_session("open1", "x", {"subject": "A", "started": 100.0}, "d")
    for i in range(4):
        db.add_window("open1", 100.0 + i * 0.5, 2.0, np.zeros(1, np.float32), ["f"], "walk", "manual", 12, 3)
    db.start_session("open2", "y", {"started": 200.0}, "d")           # nothing written
    db.start_session("done", "z", {"started": 300.0}, "d"); db.stop_session("done", {"stopped": 310.0})
    closed = db.close_open_sessions(now=1000.0)
    assert set(closed) == {"open1", "open2"}
    rows = {r["session_id"]: r for r in db.sessions()}
    assert rows["open1"]["stopped"] == 101.5 and rows["open2"]["stopped"] == 200.0 and rows["done"]["stopped"] == 310.0
    assert "다음 시작 때 닫음" in rows["open1"]["notes"]
    db.close()


@pytest.fixture
def hub(tmp_path, monkeypatch):
    """A Hub with its files in tmp, no MQTT, no team-log posting, no ESP hub."""
    from gsense import config as C
    from gsense import hub as H
    from gsense import store as S
    monkeypatch.setattr(C, "DATA_DIR", tmp_path)
    monkeypatch.setattr(C, "DB_PATH", tmp_path / "g.db")
    monkeypatch.setattr(C, "MQTT_ENABLED", False)
    monkeypatch.setattr(S, "DATA_DIR", tmp_path)
    monkeypatch.setattr(H, "progress_report", lambda *a, **k: None)
    monkeypatch.setattr(H, "QUICK_MIN_S", 0.1)                      # sub-second clips keep the test fast
    h = H.Hub()
    h.record_cmds = []
    monkeypatch.setattr(h, "_hub_record", lambda on: h.record_cmds.append(on))
    yield h
    if h.store.recording:
        h.set_recording(False, _quiet=True)
    h.db.close()


def _live_link(store: Store, when: float | None = None):
    lb = store.links.setdefault("n1->n2", LinkBuffer("n1->n2"))
    lb.times.append(when or time.time())
    store.last_csi_t = when or time.time()


def test_quick_capture_refuses_without_data_and_discards_session(hub, tmp_path):
    r = hub.quick_capture("fall", seconds=1.0, wait_s=0.3, meta={"device": "test"})
    assert not r["ok"] and r["links"] == 0
    assert not hub.store.recording
    assert hub.db.sessions() == []                                  # no ghost row
    assert not list((tmp_path / "sessions").iterdir()) if (tmp_path / "sessions").exists() else True


def test_quick_capture_labels_then_closes_then_session_idles_out(hub):
    _live_link(hub.store)
    r = hub.quick_capture("stand", seconds=0.4, wait_s=0.5, meta={"device": "test"})
    assert r["ok"] and r["label"] == "still" and r["started_here"] and hub.store.recording
    assert hub.collector.quick and hub.collector.window_label(r["t0"], r["t0"] + 2) == ("still", "manual")
    # a second press while a clip runs is refused, not stacked
    assert not hub.quick_capture("walk", seconds=0.4)["ok"]
    time.sleep(0.7)
    assert hub.collector.quick is None
    assert hub.collector.window_label(r["t1"] + 0.1, r["t1"] + 2.1) == ("", "manual")   # closed: the walk back is unlabelled
    sid = hub.store.session_id
    labs = [row[2] for row in hub.db.conn.execute("SELECT session, t, label FROM labels WHERE session=? ORDER BY t", (sid,))]
    assert labs == ["still", ""]
    # the same open session is reused for the next clip (no second warm-up) ...
    r2 = hub.quick_capture("walk", seconds=0.3, wait_s=0.5)
    assert r2["ok"] and not r2["started_here"] and r2["session_id"] == sid
    time.sleep(0.5)
    # ... and closes itself 20 s after the last clip
    hub._watch_idle(r2["t1"] + 5)
    assert hub.store.recording
    hub._watch_idle(r2["t1"] + 25)
    assert not hub.store.recording
    assert any(e["kind"] == "session_auto_stop" for e in hub.events)


def test_browser_session_idles_out_but_not_during_protocol(hub):
    hub.set_recording(True, "x", {"device": "phone"})
    hub.collector.touch(1000.0)
    hub._watch_idle(1000.0 + 60)
    assert hub.store.recording
    hub.collector.start_protocol("basic", now=1000.0)
    hub._watch_idle(1000.0 + 200)                                    # protocol still running: stays open
    assert hub.store.recording
    hub.collector.stop_protocol()
    hub._watch_idle(1000.0 + 200)
    assert not hub.store.recording


def test_stream_watchdog_retries_and_warns_once(hub):
    from gsense.inference import RoomState
    hub.set_recording(True, "x", {"device": "phone"})
    hub.record_cmds.clear()
    t0 = hub.store.session_meta["started"]
    hub.store.last_csi_t = 0.0
    silent = RoomState(n_links=0)
    hub._watch_stream(t0 + 1.0, silent)                              # too early after start: give the nodes time
    assert hub.record_cmds == [] and not hub._stream_warned
    hub._last_record_cmd = 0.0
    hub._watch_stream(t0 + 4.0, silent)
    assert hub.record_cmds == [True] and hub._stream_warned
    assert [e["kind"] for e in hub.events][-1] == "stream_missing"
    hub._watch_stream(t0 + 6.0, silent)                              # inside the retry interval: no spam
    assert hub.record_cmds == [True]
    hub._watch_stream(t0 + 10.0, silent)
    assert hub.record_cmds == [True, True] and sum(e["kind"] == "stream_missing" for e in hub.events) == 1
    hub._watch_stream(t0 + 11.0, RoomState(n_links=12))
    assert not hub._stream_warned and [e["kind"] for e in hub.events][-1] == "stream_ok"


def test_status_reports_live_stream_and_warnings(hub):
    hub.set_recording(True, "x", {"device": "phone"})
    st = hub.collector.status()
    assert st["links_alive"] == 0 and st["stream_ok"] is False and st["warnings"]
    _live_link(hub.store)
    st = hub.collector.status()
    assert st["links_alive"] == 1 and st["stream_ok"] is True
