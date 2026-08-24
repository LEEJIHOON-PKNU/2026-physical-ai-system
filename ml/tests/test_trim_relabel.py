"""Training-time label rebuild from the manual press timeline (DB stays raw)."""
import sys
from pathlib import Path

import numpy as np

HUB = Path(__file__).resolve().parents[2] / "hub"
sys.path.insert(0, str(HUB))

from gsense_ml.train import load_db


def make_db(tmp_path):
    from gsense.db import DB
    db = DB(tmp_path / "g.db")
    db.start_session("s1", "s1", {"subject": "A"}, "d")
    names = ["f1"]
    # 20 windows over 10 s; the old 3 s expiry only labelled the first ~10
    for i in range(20):
        db.add_window("s1", 100.0 + i * 0.5, 2.0, np.array([float(i)], np.float32), names,
                      "fall" if i < 10 else None, "manual" if i < 10 else "", 12, 3)
    db.add_label("s1", 100.0, "fall", "manual")
    db.flush()
    db.close()
    return tmp_path / "g.db"


def test_rebuild_recovers_tail_and_trims_lead(tmp_path):
    path = make_db(tmp_path)
    X, y, names, groups, people, t = load_db(str(path), None, trim_lead=3.0)
    lab = {round(float(tt), 1): v for tt, v in zip(t, y)}
    assert lab[100.0] == "" and lab[102.5] == ""      # lead: getting into position, unlabelled
    assert lab[103.0] == "fall" and lab[109.5] == "fall"   # tail recovered to the session end
    assert (y == "fall").sum() == 14 and (y == "").sum() == 6
    assert set(people.tolist()) == {"A"}


def test_zero_trim_keeps_lead(tmp_path):
    path = make_db(tmp_path)
    _, y, *_ = load_db(str(path), None, trim_lead=0.0)
    assert (y == "fall").sum() == 20


def test_empty_press_closes_the_label(tmp_path):
    """빠른 캡처의 자동 마감: 빈 라벨 누름 뒤 구간은 미라벨로 남는다."""
    import numpy as np
    from gsense_ml.train import load_db
    from gsense.db import DB
    db = DB(tmp_path / "g.db")
    db.start_session("s1", "s1", {"subject": "A"}, "d")
    for i in range(20):
        db.add_window("s1", 100.0 + i * 0.5, 2.0, np.array([1.0], np.float32), ["f1"], None, "", 12, 3)
    db.add_label("s1", 100.0, "fall", "manual")
    db.add_label("s1", 105.0, "", "manual")          # 캡처 종료가 남기는 마감 표시
    db.flush(); db.close()
    _, y, *_ = load_db(str(tmp_path / "g.db"), None, trim_lead=2.5)
    lab = {round(float(t), 1): v for t, v in zip(_ .tolist() if False else [100.0+i*0.5 for i in range(20)], y)}
    assert lab[103.0] == "fall" and lab[104.5] == "fall"   # 절단 뒤 ~ 마감 전
    assert lab[105.0] == "" and lab[109.5] == ""            # 마감 뒤: 폰으로 걸어가는 구간 미라벨
