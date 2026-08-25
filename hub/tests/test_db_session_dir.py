"""`sessions.dir` 은 녹화한 사람의 컴퓨터 경로를 들고 있으면 안 된다.

gsense.db 는 팀의 학습 스냅샷으로 git 에 올라간다. 절대경로가 들어 있으면 남의 홈 경로가
같이 올라가고, 그 경로는 다른 컴퓨터에서 존재하지도 않아 export_zip 이 원본을 못 찾는다.
데이터 디렉터리 기준 상대경로면 익명이면서 실제로 찾아진다.
"""
import sqlite3

import numpy as np

from gsense.db import DB


def test_new_sessions_are_stored_relative(tmp_path):
    db = DB(tmp_path / "gsense.db")
    d = tmp_path / "sessions" / "s1"
    d.mkdir(parents=True)
    db.start_session("s1", "이름", {"started": 0.0}, str(d))
    got = db.conn.execute("SELECT dir FROM sessions WHERE id='s1'").fetchone()[0]
    db.close()
    assert got == "sessions/s1"
    assert not got.startswith("/")


def test_outside_the_data_dir_keeps_only_the_leaf(tmp_path):
    """데이터 디렉터리 밖을 주더라도 홈 경로는 흘리지 않는다."""
    db = DB(tmp_path / "gsense.db")
    db.start_session("s2", "이름", {"started": 0.0}, "/Users/누군가/어딘가/sessions/s2")
    got = db.conn.execute("SELECT dir FROM sessions WHERE id='s2'").fetchone()[0]
    db.close()
    assert got == "sessions/s2"
    assert "누군가" not in got


def test_old_absolute_rows_heal_on_open(tmp_path):
    """이미 절대경로로 저장된 DB 는 한 번 열기만 하면 고쳐진다."""
    path = tmp_path / "gsense.db"
    db = DB(path)
    db.close()
    raw = sqlite3.connect(path)
    raw.executemany("INSERT INTO sessions(id,name,dir) VALUES(?,?,?)", [
        ("win", "a", r"C:\Users\seeun\Desktop\makerthon\hub\data\sessions\win"),
        ("mac", "b", "/Users/ijihun/grounding/hub/data/sessions/mac"),
        ("unc", "c", r"\\nas\share\sessions\unc"),
        ("ok", "d", "sessions/ok"),
    ])
    raw.commit()
    raw.close()

    db = DB(path)                                  # 여는 것만으로 마이그레이션
    got = dict(db.conn.execute("SELECT id, dir FROM sessions").fetchall())
    db.close()
    assert got == {"win": "sessions/win", "mac": "sessions/mac",
                   "unc": "sessions/unc", "ok": "sessions/ok"}
    assert not any("seeun" in v or "ijihun" in v or "nas" in v for v in got.values())


def test_session_dir_resolves_against_this_db(tmp_path):
    """상대경로 행은 이 DB 옆의 데이터 디렉터리에서 찾는다."""
    db = DB(tmp_path / "gsense.db")
    assert db.session_dir("sessions/s1") == tmp_path / "sessions" / "s1"
    assert db.session_dir("/tmp/절대") == __import__("pathlib").Path("/tmp/절대")
    assert db.session_dir("") is None and db.session_dir(None) is None
    db.close()


def test_export_zip_finds_raw_files_through_the_relative_dir(tmp_path):
    """상대경로로 바뀐 뒤에도 원본이 zip 에 들어가야 한다."""
    db = DB(tmp_path / "gsense.db")
    d = tmp_path / "sessions" / "s1"
    d.mkdir(parents=True)
    (d / "csi_raw.bin").write_bytes(b"raw")
    db.start_session("s1", "이름", {"started": 0.0}, str(d))
    db.add_window("s1", 1.0, 2.0, np.zeros(2, dtype=np.float32), ["a", "b"], "walk", "manual", 1, 0)
    db.stop_session("s1", {"stopped": 2.0})
    blob = db.export_session_zip("s1", include_raw=True)
    db.close()

    import io
    import zipfile
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        assert "raw/csi_raw.bin" in z.namelist()
        assert z.read("raw/csi_raw.bin") == b"raw"
