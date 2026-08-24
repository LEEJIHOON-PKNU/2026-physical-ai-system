"""전이 개연성 + 히스테리시스 + 낙상 fast-path 규칙."""
import numpy as np

from gsense.smoother import ActivitySmoother

L7 = ["empty", "fall", "lie", "run", "sit", "still", "walk"]


def P(**kw):
    p = np.full(len(L7), 0.01)
    for k, v in kw.items():
        p[L7.index(k)] = v
    return p / p.sum()


def warm(sm, lab, n=6):
    for _ in range(n):
        sm.update(P(**{lab: 0.9}), L7)
    assert sm.act == lab


def test_empty_cannot_become_still_without_walking():
    sm = ActivitySmoother()
    warm(sm, "empty")
    a, _ = sm.update(P(still=0.5, empty=0.42), L7)     # 애매한 증거: 개연성 벌점이 막는다
    assert a == "empty"
    for _ in range(4):                                  # 강한 증거는 결국 뚫는다 (금지가 아니라 사전확률)
        a, _ = sm.update(P(still=0.95), L7)
    assert a == "still"


def test_sit_to_still_is_smooth():
    sm = ActivitySmoother()
    warm(sm, "sit")
    for _ in range(3):
        a, _ = sm.update(P(still=0.7, sit=0.25), L7)
    assert a == "still"                                 # 자연스러운 다음 상태는 벌점 없이 전환


def test_fall_fastpath_guarded_during_sit():
    sm = ActivitySmoother()
    warm(sm, "sit")
    a, _ = sm.update(P(fall=0.65, sit=0.30), L7)        # 앉는 동작 중 어중간한 낙상: 억제
    assert a != "fall"
    sm2 = ActivitySmoother()
    warm(sm2, "walk")
    a, _ = sm2.update(P(fall=0.65, walk=0.30), L7)      # 걷다가 같은 확신: 즉시 낙상
    assert a == "fall"


def test_fall_fastpath_still_fires_on_screaming_evidence_from_sit():
    sm = ActivitySmoother()
    warm(sm, "sit")
    a, _ = sm.update(P(fall=0.95), L7)
    assert a == "fall"


def test_hysteresis_blocks_flicker():
    sm = ActivitySmoother()
    warm(sm, "walk")
    a, _ = sm.update(P(run=0.5, walk=0.48), L7)         # 근소한 우세로는 안 바뀜
    assert a == "walk"
