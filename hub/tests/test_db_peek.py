"""db_peek 가 진짜 DB 를 읽고, 학습을 망칠 것들을 실제로 짚어내는지.

스키마가 바뀌면 이 테스트가 먼저 깨지라고 gsense.db.DB 로 직접 써 넣는다.
"""
import sqlite3

import numpy as np
import pytest

import db_peek
from gsense.db import DB

NAMES = ["a", "b", "c"]


@pytest.fixture()
def made(tmp_path):
    path = tmp_path / "gsense.db"
    x = np.arange(3, dtype=np.float32)
    db = DB(path)
    db.start_session("s1", "거실", {"started": 100.0, "subject": "tester", "room": "거실"}, "")
    for i in range(30):
        db.add_window("s1", 100.0 + i, 2.0, x, NAMES, "walk", "manual", 2, 1)
    db.add_label("s1", 101.0, "walk", "manual")
    db.stop_session("s1", {"stopped": 130.0})

    # s2: 버리는 이름, 클래스가 하나뿐인 라벨, 라벨 없는 창, 그리고 stop 하지 않은 채로 둔다
    db.start_session("s2", "testrun", {"started": 200.0}, "")
    db.add_window("s2", 200.0, 2.0, x, NAMES, "stand", "manual", 2, 1)
    db.add_window("s2", 201.0, 2.0, x, NAMES, None, None, 2, 1)
    db.close()
    return path


def peek(path):
    conn = db_peek.open_ro(path)
    d = db_peek.collect(conn, path)
    return conn, d


def test_counts_and_labels(made):
    conn, d = peek(made)
    assert d["counts"]["sessions"] == 2
    assert d["counts"]["windows"] == 32
    assert d["labelled"] == 31 and d["unlabelled"] == 1
    assert dict((l, n) for l, n, _ in d["label_dist"]) == {"walk": 30, "stand": 1}
    conn.close()


def test_rebuild_matches_train_py_rules(made):
    """학습이 쓰는 라벨은 저장된 컬럼이 아니라 누름 타임라인에서 다시 만든 것이다.

    s1 은 t=101 에 walk 를 눌렀다. trim_lead 만큼은 버려지므로 t=101 창은 빠지고,
    누르기 전(t=100)도 빠진다. 나머지는 walk 로 남는다.  s2 는 누름이 없어서
    저장된 라벨을 그대로 쓴다."""
    conn, d = peek(made)
    rules, src = db_peek.label_rules()
    assert rules["TRIM_LEAD"] > 0 and rules["FALL_SPAN"] > 0
    got = dict((l, n) for l, n, _ in d["train_dist"])
    expected_walk = sum(1 for i in range(30) if 100.0 + i >= 101.0 + rules["TRIM_LEAD"])
    assert got["walk"] == expected_walk, got
    assert got["stand"] == 1                      # 누름이 없는 세션은 저장된 라벨 그대로
    assert got["walk"] < 30                       # 누름 전 구간과 lead 는 빠져야 한다


def test_fall_press_is_capped(tmp_path):
    """낙상 누름은 fall_span 초만 낙상이다. 그 뒤 누워 있는 구간은 라벨이 없어야 한다."""
    from gsense.db import DB
    path = tmp_path / "g.db"
    x = np.arange(3, dtype=np.float32)
    db = DB(path)
    db.start_session("f1", "낙상", {"started": 0.0}, "")
    for i in range(30):                            # t = 0 .. 29, 1초 간격
        db.add_window("f1", float(i), 2.0, x, NAMES, "fall", "manual", 2, 1)
    db.add_label("f1", 0.0, "fall", "manual")
    db.stop_session("f1", {"stopped": 30.0})
    db.close()

    conn = db_peek.open_ro(path)
    d = db_peek.collect(conn, path)
    rules, _ = db_peek.label_rules()
    stored = dict((l, n) for l, n, _ in d["label_dist"])
    trained = dict((l, n) for l, n, _ in d["train_dist"])
    assert stored["fall"] == 30                    # 저장된 컬럼은 30개 전부 낙상
    assert trained["fall"] == sum(
        1 for i in range(30) if rules["TRIM_LEAD"] <= i <= rules["FALL_SPAN"])
    assert trained["fall"] < stored["fall"]        # 여기가 비율이 달라지는 이유다
    conn.close()


def test_sensor_dead_windows_are_dropped(tmp_path):
    """링크가 0개인 창은 학습에 안 들어간다 (train.py 의 mask)."""
    from gsense.db import DB
    path = tmp_path / "g.db"
    x = np.arange(3, dtype=np.float32)
    db = DB(path)
    db.start_session("d1", "죽은링크", {"started": 0.0}, "")
    for i in range(10):
        db.add_window("d1", float(i), 2.0, x, NAMES, "walk", "camera", 0, 1)   # n_links = 0
    for i in range(10, 20):
        db.add_window("d1", float(i), 2.0, x, NAMES, "walk", "camera", 3, 1)
    db.stop_session("d1", {"stopped": 20.0})
    db.close()

    conn = db_peek.open_ro(path)
    d = db_peek.collect(conn, path)
    assert dict((l, n) for l, n, _ in d["label_dist"])["walk"] == 20
    assert dict((l, n) for l, n, _ in d["train_dist"])["walk"] == 10
    conn.close()


def test_health_catches_what_breaks_training(made):
    conn, d = peek(made)
    msgs = " ".join(m for _, m in db_peek.health(conn, d))
    assert "'stand'" in msgs and "통째로 빠진다" in msgs        # 클래스가 너무 얇다
    assert "'walk'" in msgs and "일반화되지 않는다" in msgs      # 세션 하나에서만 나왔다
    assert "끝나지 않은 세션이 1개" in msgs
    assert "test/debug" in msgs
    assert "라벨 없는 창이 1개" in msgs
    assert "전부 온전하다" in msgs                              # 특징 블롭은 멀쩡하다
    conn.close()


def test_html_is_written_and_closed(made, tmp_path):
    conn, d = peek(made)
    out = db_peek.write_html(conn, d, tmp_path / "peek.html")
    doc = out.read_text(encoding="utf-8")
    assert doc.startswith("<!doctype html>") and doc.rstrip().endswith("</html>")
    assert "walk" in doc and "거실" in doc
    conn.close()


def test_open_is_read_only(made):
    conn = db_peek.open_ro(made)
    with pytest.raises(sqlite3.OperationalError):
        conn.execute("DELETE FROM windows")
    conn.close()


def test_sql_refuses_to_write(made, capsys):
    conn = db_peek.open_ro(made)
    with pytest.raises(SystemExit):
        db_peek.run_sql(conn, "DELETE FROM windows")
    conn.close()
