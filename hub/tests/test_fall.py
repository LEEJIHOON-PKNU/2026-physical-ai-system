"""낙상 판정 시험. 앉기가 낙상으로 새지 않는지를 코드로 못 박아 둔다."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gsense.fall import FALL_STILL_S, FALL_WINDOW_S, REL_STILL, FallRule
from gsense.smoother import ActivitySmoother
import numpy as np


HOP = 0.5
QUIET, BUSY = 0.20, 0.60          # 이 방의 조용한 수준과 크게 움직일 때


def feed(rule, n, motion, jerk, present=True, p=None, t0=0.0):
    """홉 n 개를 넣고 마지막 판정을 돌려준다."""
    v = None
    for k in range(n):
        v = rule.update(t0 + k * HOP, motion, jerk, present, p)
    return v, t0 + n * HOP


def warm(rule, t0=0.0, n=40):
    """이 방의 분포가 잡힐 만큼 조용한 홉을 넣는다."""
    for k in range(n):
        rule.update(t0 + k * HOP, QUIET + 0.02 * (k % 5), 1.0 + 0.1 * (k % 3), True)
    return t0 + n * HOP


def test_기준이_잡히기_전에는_낙상을_부르지_않는다():
    r = FallRule()
    v, _ = feed(r, 4, BUSY, 5.0)
    assert not v.fall


def test_앉아서_가만히_있어도_낙상이_아니다():
    """모델이 앉기라고 말하면, 충격과 정지가 이어져도 낙상이 아니다."""
    r = FallRule()
    t = warm(r)
    seated = {"sit": 0.7, "lie": 0.05, "fall": 0.1, "still": 0.15}
    v, t = feed(r, 2, BUSY, 6.0, p=seated, t0=t)              # 앉는 동작
    v, t = feed(r, 60, QUIET, 0.9, p=seated, t0=t)            # 30초 앉아 있기
    assert not v.fall, v.reason


def test_모델이_낙상을_계속_확신해도_시계가_되감기지_않는다():
    """옛 버그: p[fall]>=0.5 가 홉마다 충격을 다시 접수해 경보가 안 풀렸다."""
    r = FallRule()
    t = warm(r)
    blind = {"fall": 0.9, "sit": 0.02, "lie": 0.02, "still": 0.06}
    feed(r, 200, QUIET, 0.9, p=blind, t0=t)
    # 충격은 처음 올라가는 순간 한 번만 접수되므로 그때보다 뒤로 밀리지 않는다
    assert r.impulse_t is None or r.impulse_t <= t + HOP


def test_움직이면_걸린_낙상이_풀린다():
    r = FallRule()
    t = warm(r)
    fell = {"fall": 0.8, "sit": 0.05, "lie": 0.05, "still": 0.1}
    v, t = feed(r, 2, BUSY, 8.0, p=fell, t0=t)
    v, t = feed(r, int((FALL_WINDOW_S + FALL_STILL_S) / HOP) + 6, QUIET, 0.9, p=fell, t0=t)
    assert v.fall, v.reason
    first = r.update(t, BUSY * 2, 3.0, True, fell)            # 일어나서 걷는 첫 홉
    assert not first.fall and first.reason == "움직임 재개"


def test_정지_구간의_홉_하나가_튀어도_확인이_처음부터_다시_시작되지_않는다():
    """옛 규칙은 max() 를 써서 한 홉만 흔들려도 낙상 확인이 무너졌다."""
    r = FallRule()
    t = warm(r)
    fell = {"fall": 0.8, "sit": 0.05, "lie": 0.05, "still": 0.1}
    v, t = feed(r, 2, BUSY, 8.0, p=fell, t0=t)
    for k in range(int((FALL_WINDOW_S + FALL_STILL_S) / HOP) + 6):
        spike = BUSY if k == 8 else QUIET                     # 한 홉만 튄다
        v = r.update(t + k * HOP, spike, 0.9, True, fell)
    assert v.fall, v.reason


def test_레이더가_사람을_못_보면_낙상이_아니다():
    """충격 뒤 조용한 것은 걸어 나간 것일 수도 있다."""
    r = FallRule()
    t = warm(r)
    fell = {"fall": 0.8, "sit": 0.05, "lie": 0.05, "still": 0.1}
    v, t = feed(r, 2, BUSY, 8.0, p=fell, t0=t)
    v, t = feed(r, int((FALL_WINDOW_S + FALL_STILL_S) / HOP) + 6, QUIET, 0.9, present=False, p=fell, t0=t)
    assert not v.fall, v.reason


def test_평활기_낙상_fast_path_는_앉기가_따라붙으면_안_탄다():
    """옛 버그: 직전 라벨이 sit/lie 일 때만 보호가 걸려서, **앉는 순간**(직전
    라벨이 아직 walk)에는 보호가 없었다. 이제 앉기와의 격차로 건다.

    fast-path 만 떼어 보려고 EMA 는 앉기 쪽으로 기울여 둔다. 그래야 평범한
    argmax 경로가 아니라 fast-path 만이 라벨을 낙상으로 바꿀 수 있다.
    """
    labels = ["empty", "fall", "lie", "run", "sit", "still", "walk"]

    def once(p_fall, p_sit):
        sm = ActivitySmoother()
        sm.act = "walk"                                        # 앉기 직전의 상태
        sm.p_ema = np.zeros(len(labels))
        sm.p_ema[labels.index("sit")] = 0.95                   # 이력은 앉기 쪽
        p = np.zeros(len(labels))
        p[labels.index("fall")] = p_fall
        p[labels.index("sit")] = p_sit
        return sm.update(p, labels)[0]

    # 둘 다 fast-path 문턱(0.6)은 넘는다. 갈리는 것은 앉기와의 격차뿐이다.
    assert once(0.65, 0.55) != "fall"      # 앉기가 바짝 따라붙는다 -> 건너뛰지 않는다
    assert once(0.65, 0.05) == "fall"      # 앉기가 없다 -> 낙상은 기다리지 않는다
