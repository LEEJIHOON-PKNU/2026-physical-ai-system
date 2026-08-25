"""데이터셋 재편: 사람별 상한이 실제로 독점을 깨고, npz 왕복이 손실 없이 도는지."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

HUB = Path(__file__).resolve().parents[2] / "hub"
sys.path.insert(0, str(HUB))

from gsense_ml import curate as C
from gsense_ml.train import Data


def make_data(counts: dict[tuple[str, str], int], n_feat: int = 4) -> Data:
    """counts[(라벨, 사람)] = 창 수 인 가짜 타임라인.  사람마다 세션 하나씩 준다."""
    y, people, groups, t = [], [], [], []
    for (lab, person), n in counts.items():
        for i in range(n):
            y.append(lab)
            people.append(person)
            groups.append(f"sess-{person}-{lab}")
            t.append(float(len(t)))
    n = len(y)
    rng = np.random.default_rng(0)
    X = rng.normal(size=(n, n_feat)).astype(np.float32)
    names = [f"f{i}" for i in range(n_feat - 1)] + ["n_links"]
    X[:, -1] = 3.0                                  # 링크 살아 있음
    return Data(X, np.array(y, dtype=object), names,
                np.array(groups), np.array(people), np.array(t))


def test_cap_breaks_one_person_dominance():
    """한 사람이 3분의 2를 가진 클래스는 중앙값까지 잘린다. 적게 가진 사람은 그대로."""
    d = make_data({("fall", "A"): 190, ("fall", "B"): 61, ("fall", "C"): 30,
                   ("walk", "A"): 80, ("walk", "B"): 84, ("walk", "C"): 92})
    c = C.curate(d, cap_ratio=1.0)
    fall = c.after["fall"]
    assert fall["C"] == 30, "적게 가진 사람은 손대지 않는다"
    assert fall["A"] == fall["B"] == 61, "중앙값(61)이 상한이다"
    assert c.caps["fall"] == 61
    # walk 은 이미 고르므로 중앙값 84 위로만 살짝 깎인다
    assert c.after["walk"]["A"] == 80 and c.after["walk"]["C"] == 84


def test_dropped_rows_are_blanked_not_deleted():
    """타임라인은 보존해야 한다. 시간 맥락이 라이브와 같게 계산되려면 행이 남아 있어야 한다."""
    d = make_data({("fall", "A"): 100, ("fall", "B"): 20, ("walk", "A"): 20, ("walk", "B"): 20})
    c = C.curate(d, cap_ratio=1.0)
    assert len(c.y) == len(d.y), "행을 지우면 안 된다"
    assert (c.y == "").sum() == len(d.y) - c.keep.sum()
    assert set(c.y[c.keep].tolist()) == {"fall", "walk"}


def test_thin_class_is_removed():
    d = make_data({("fall", "A"): 50, ("fall", "B"): 50, ("stand", "A"): 3})
    c = C.curate(d, cap_ratio=1.0, min_per_class=10)
    assert "stand" not in c.after
    assert any("stand" in k for k in c.dropped)


def test_dead_link_windows_never_enter():
    d = make_data({("fall", "A"): 20, ("walk", "A"): 20})
    d.X[:10, -1] = 0.0                              # n_links = 0
    c = C.curate(d, cap_ratio=1.0)
    assert c.dropped["링크가 죽은 창"] == 10
    assert c.keep[:10].sum() == 0


def test_empty_only_group_is_not_counted_as_a_person():
    """빈방 녹화에는 사람이 없다. 이름이 아니라 '어떤 클래스를 가졌나'로 판정해야 한다."""
    d = make_data({("empty", "빈방"): 40, ("empty", "20260824-1-x"): 40,
                   ("walk", "가나다"): 40, ("walk", "라마바"): 40})
    c = C.curate(d, cap_ratio=1.0)
    assert set(c.real_people) == {"가나다", "라마바"}
    assert "빈방" in c.people and "빈방" not in c.real_people


def test_seed_makes_it_repeatable():
    d = make_data({("fall", "A"): 200, ("fall", "B"): 50, ("walk", "A"): 50, ("walk", "B"): 50})
    a = C.curate(d, cap_ratio=1.0, seed=7)
    b = C.curate(d, cap_ratio=1.0, seed=7)
    assert np.array_equal(a.keep, b.keep)
    assert not np.array_equal(a.keep, C.curate(d, cap_ratio=1.0, seed=8).keep)


def test_npz_round_trip_keeps_person(tmp_path):
    """train.py 가 npz 에서 사람을 되살려야 사람 교차검증이 돈다."""
    from gsense_ml.train import load_npz
    d = make_data({("fall", "A"): 30, ("fall", "B"): 30, ("walk", "A"): 30, ("walk", "B"): 30})
    c = C.curate(d, cap_ratio=1.0)
    out = tmp_path / "curated.npz"
    meta = [json.dumps({"session": str(s), "person": str(p), "t": float(tt)}, ensure_ascii=False)
            for s, p, tt in zip(d.groups, d.people, d.t)]
    np.savez_compressed(out, X=d.X, y=np.array([str(v) for v in c.y]),
                        feature_names=np.array(d.names), meta=np.array(meta))
    X, y, names, groups, people, t = load_npz(str(out))
    assert names == d.names
    assert np.allclose(t, d.t)
    assert set(people.tolist()) == {"A", "B"}, "사람이 세션 id 로 뭉개지면 안 된다"
    assert (y != "").sum() == c.keep.sum()


def test_report_carries_no_absolute_path(tmp_path):
    """CURATION.md 는 git 에 올라간다. 내 노트북 경로가 들어가면 안 된다."""
    d = make_data({("fall", "A"): 30, ("fall", "B"): 30, ("walk", "A"): 30, ("walk", "B"): 30})
    c = C.curate(d, cap_ratio=1.0)
    md, js = tmp_path / "CURATION.md", tmp_path / "CURATION.json"
    C.write_report(c, None, None, md, js, "hub/data/gsense.db", "ml/data/curated.npz", 1.0)
    for f in (md, js):
        assert "/Users/" not in f.read_text(encoding="utf-8")
    assert "재편 전" in md.read_text(encoding="utf-8")
