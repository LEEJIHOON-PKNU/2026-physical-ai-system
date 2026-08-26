"""낙상 판정. Engine(라이브) · compare.py(재생) · fusion.cpp(펌웨어)가 같은 정의를 쓴다.

왜 따로 떼어냈나
----------------
전에는 이 판정이 inference.py 의 step() 한가운데 흩어져 있었고, 같은 규칙이
fusion.cpp 에 손으로 옮겨져 있었다. 두 벌이 조용히 어긋났고, 규칙 자체를
시험할 방법이 없었다. 여기 한 곳에 모아 두면 기록된 세션으로 재생해서
"앉기가 낙상으로 튀는가"를 숫자로 잴 수 있다 (ml/gsense_ml/fallcheck.py).

절대 문턱을 버린 이유
---------------------
CSI 움직임 지수의 절대값은 방·안테나 배치·링크 수마다 다르다. 실제로 기록된
데이터에서 빈 방의 움직임 지수 중앙값은 0.216 인데, 코드의 문턱은
motion_on 0.06 · motion_off 0.035 이었다. 즉 "움직임 있음"은 빈 방에서도
항상 참이었고, "정지"는 어떤 경우에도 도달할 수 없었다. 자동 보정은 반대로
문턱을 0.9 근처까지 올려 이번에는 "움직임 있음"이 영원히 거짓이 됐다.
문턱을 다시 손으로 고르는 대신, 이 방이 최근에 보여 준 값의 분포에 대한
상대값으로 바꾼다. 그러면 방이 달라져도 같은 뜻을 가진다.

낙상의 정의
-----------
    ① 이 방 기준으로 튀는 충격이 있고
    ② 그 뒤 잠깐의 전이 구간을 지나
    ③ 충분히 오래 진짜로 정지해 있고
    ④ 레이더가 사람이 아직 거기 있다고 하고
    ⑤ 모델이 그걸 앉기·눕기라고 부르지 않을 때

⑤ 가 이번에 새로 들어간 조건이다. 전에는 모델이 낙상 쪽으로 올려 줄 수만
있었고 내려 줄 수는 없었다. 앉기는 ①~④ 를 그대로 만족한다 -- 앉는 순간의
충격, 그 뒤의 정지, 레이더가 보는 사람. 규칙만으로는 앉기와 낙상을 가를
방법이 없으므로, sit/lie 클래스를 배운 모델에게 거부권을 준다.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

#: 이 방의 분포를 재는 창. 홉 0.5 초 기준 60 초.
BASELINE_HOPS = 120
#: 분포를 믿기 시작하는 최소 표본. 그 전에는 아래의 보수적 기본값을 쓴다.
BASELINE_MIN = 20
#: 상대 움직임: (motion - 하위20%) / (상위80% - 하위20%)
#: 1.0 을 넘으면 이 방의 평소보다 확실히 크게 움직인 것.
REL_MOVING = 1.00
#: 0.35 아래면 이 방의 조용한 수준. "정지"는 여기서만 인정한다.
REL_STILL = 0.35
#: 충격: 저크가 이 방 저크 분포의 상위 꼬리를 이만큼 넘어야 한다.
JERK_OUTLIER_K = 1.5
#: 정지 판정에 쓰는 분위수. 홉 하나가 튀어도 무너지지 않게 "모든 홉"이 아니라
#: "대부분의 홉"으로 본다. 옛 규칙은 max() 를 썼고, 그래서 한 홉만 흔들려도
#: 낙상 확인이 처음부터 다시 시작됐다.
STILL_Q = 75
#: 정지 구간에서 레이더가 사람을 본 홉의 비율이 이만큼은 돼야 한다.
#: 한 홉 끊겼다고 "걸어 나갔다"로 보지 않는다.
PRESENT_FRAC = 0.5
#: 표본이 모자랄 때 쓰는 최소 폭. 0 으로 나누는 것을 막는다.
SPREAD_MIN = 1e-3

FALL_WINDOW_S = 3.0        # 충격 뒤 전이로 보고 넘기는 시간
FALL_STILL_S = 8.0         # 그 뒤 정지가 이만큼 이어져야 낙상
FALL_LATCH_S = 60.0        # 확정 뒤 유지 상한. 이 시계는 절대 되감기지 않는다.
#: 모델 거부권: sit + lie 확률 합이 fall 확률보다 이만큼 크면 낙상으로 보지 않는다.
VETO_MARGIN = 0.05
#: 단, 모델이 실제로 앉기·눕기 쪽 의견을 가질 때만이다. 쓰러진 뒤 오래 정지해
#: 있으면 모든 확률이 함께 낮아지는데, 그때 sit 0.05 > fall 0.01 을 "앉기다"로
#: 읽으면 진짜 낙상을 놓친다. 의견이라고 부를 만한 최소 질량을 요구한다.
VETO_MIN_MASS = 0.35
#: 해제: 모델이 "앉아 있다"를 이 확률 이상으로 부르면 걸린 낙상을 푼다.
RELEASE_P = 0.60
#: 모델이 낙상을 이만큼 의심하면 그것도 충격으로 접수한다. 단 **올라가는 순간
#: 한 번만**이다. 전에는 홉마다 다시 접수해서, 앉아 있는 동안 낙상 시계가 계속
#: 되감기고 걸린 경보가 영원히 안 풀렸다.
MODEL_IMPULSE_P = 0.50


@dataclass
class RoomScale:
    """이 방이 최근에 보여 준 움직임·저크의 분포. 절대 문턱 대신 쓴다."""
    motion: deque = field(default_factory=lambda: deque(maxlen=BASELINE_HOPS))
    jerk: deque = field(default_factory=lambda: deque(maxlen=BASELINE_HOPS))

    def push(self, motion: float, jerk: float) -> None:
        self.motion.append(float(motion))
        self.jerk.append(float(jerk))

    @property
    def ready(self) -> bool:
        return len(self.motion) >= BASELINE_MIN

    def rel_motion(self, motion: float) -> float:
        """이 방 기준 상대 움직임. 표본이 모자라면 0.5(중립)."""
        if not self.ready:
            return 0.5
        lo, hi = np.percentile(self.motion, [20, 80])
        return float((motion - lo) / max(hi - lo, SPREAD_MIN))

    def jerk_outlier(self, jerk: float) -> bool:
        """이 방의 평소 저크에서 위로 튀는가."""
        if not self.ready:
            return False
        lo, hi = np.percentile(self.jerk, [20, 80])
        return bool(jerk >= hi + JERK_OUTLIER_K * max(hi - lo, SPREAD_MIN))


@dataclass
class FallVerdict:
    fall: bool = False
    reason: str = ""            # 왜 그렇게 판정했는지. 화면과 로그에 그대로 쓴다.
    impulse_t: Optional[float] = None
    still_s: float = 0.0
    rel_motion: float = 0.0


class FallRule:
    """충격 -> 정지 지속 -> (모델 거부권) 순서로 낙상을 판정한다.

    입력은 홉마다 여섯 개의 스칼라와, 있으면 모델의 클래스 확률이다.
    모델이 없으면 ①~④ 만으로 판정하되, 그때는 문턱을 올려 잡는다
    (거부권이 없는 상태에서 앉기를 낙상으로 부르는 쪽이 훨씬 나쁘다).
    """

    def __init__(self, window_s: float = 0.5) -> None:
        self.hop_s = window_s
        self.scale = RoomScale()
        self.hist: deque = deque(maxlen=BASELINE_HOPS)   # (t, rel, radar_present)
        self.opinion: deque = deque(maxlen=BASELINE_HOPS)  # (t, p_seat, p_fall)
        # 시각 자리에는 0.0 이 아니라 None 을 쓴다. 재생·시험에서 t 가 0 부터
        # 시작하면 0.0 을 "없음"으로 읽어 충격을 통째로 잃어버린다.
        self.impulse_t: Optional[float] = None
        self.still_since: Optional[float] = None
        self.latched_t: Optional[float] = None
        self.prev_p_fall: float = 0.0
        self.last: FallVerdict = FallVerdict()

    def reset(self) -> None:
        self.impulse_t = self.still_since = self.latched_t = None
        self.prev_p_fall = 0.0
        self.hist.clear()
        self.opinion.clear()
        self.last = FallVerdict()

    def _descent_opinion(self) -> tuple[float, float]:
        """내려앉는 순간에 모델이 무슨 말을 했는가 -> (앉기·눕기 최대, 낙상 최대).

        앉기와 낙상을 가르는 정보는 **내려가는 그 순간**에 있다. 그 뒤 오래
        정지해 있는 구간의 확률은 둘 다 낮아져서 아무것도 말해 주지 않는다.
        """
        if self.impulse_t is None:
            return 0.0, 0.0
        w = [(s, f) for (t, s, f) in self.opinion
             if self.impulse_t - 1.0 <= t <= self.impulse_t + FALL_WINDOW_S]
        if not w:
            return 0.0, 0.0
        return max(s for s, _ in w), max(f for _, f in w)

    def _window(self, t0: float, t1: float) -> tuple[list[float], float]:
        """(t0, t1] 구간의 상대 움직임들과, 그 구간에서 레이더가 사람을 본 비율."""
        w = [(rel, pr) for (t, rel, pr) in self.hist if t0 < t <= t1]
        if not w:
            return [], 0.0
        return [r for r, _ in w], sum(1 for _, pr in w if pr) / len(w)

    # ----------------------------------------------------------------- 판정
    def update(self, now: float, motion: float, jerk: float, radar_present: bool,
               p: Optional[dict[str, float]] = None) -> FallVerdict:
        """홉 하나를 넣고 지금의 낙상 판정을 돌려준다.

        p 는 {클래스: 확률}. 모델이 아직 없거나 CSI 가 죽어 모델을 못 쓰면 None.
        """
        self.scale.push(motion, jerk)
        rel = self.scale.rel_motion(motion)
        self.hist.append((now, rel, bool(radar_present)))
        moving = rel >= REL_MOVING
        still = rel <= REL_STILL

        # ① 충격: 이 방 기준으로 튀는 저크. 사람이 있는 동안에만 의미가 있다.
        p_fall = float(p.get("fall", 0.0)) if p else 0.0
        rising = p_fall >= MODEL_IMPULSE_P > self.prev_p_fall     # 올라가는 순간 한 번만
        self.prev_p_fall = p_fall
        if radar_present and (self.scale.jerk_outlier(jerk) or rising):
            self.impulse_t = now

        # ③ 정지 지속: 상대 움직임이 조용한 수준으로 내려간 시점부터 센다.
        if still:
            if self.still_since is None:
                self.still_since = now
        else:
            self.still_since = None
        still_s = (now - self.still_since) if self.still_since is not None else 0.0

        # ⑤ 모델 거부권. 내려앉던 순간에 sit + lie 가 fall 을 앞섰으면 낙상이 아니다.
        p_seat = (float(p.get("sit", 0.0)) + float(p.get("lie", 0.0))) if p else 0.0
        self.opinion.append((now, p_seat, p_fall))
        seat_peak, fall_peak = self._descent_opinion()
        vetoed = bool(p) and seat_peak >= VETO_MIN_MASS and seat_peak >= fall_peak + VETO_MARGIN

        # 걸려 있던 낙상의 해제 조건을 먼저 본다.
        if self.latched_t is not None:
            if moving:
                return self._clear(now, rel, still_s, "움직임 재개")
            # 해제는 "앉아 있다"로만 한다. still 과 lie 는 바닥에 쓰러진 사람의
            # 모습 그 자체라서, 그걸 해제 조건에 넣으면 경보가 즉시 꺼진다.
            if p and p.get("sit", 0.0) >= RELEASE_P:
                return self._clear(now, rel, still_s, "모델이 앉기로 정정")
            if now - self.latched_t >= FALL_LATCH_S:
                return self._clear(now, rel, still_s, "유지 시간 초과")
            self.last = FallVerdict(True, self.last.reason, self.impulse_t, still_s, rel)
            return self.last

        # 아직 안 걸렸을 때의 확정 조건
        if self.impulse_t is None:
            return self._no(now, rel, still_s, "충격 없음")
        since = now - self.impulse_t
        if since > FALL_WINDOW_S + FALL_STILL_S + FALL_LATCH_S:
            self.impulse_t = None
            return self._no(now, rel, still_s, "충격이 오래되어 만료")
        if since < FALL_WINDOW_S + FALL_STILL_S:
            return self._no(now, rel, still_s, "정지 지속 확인 중")

        # ②③④ 는 홉 하나가 아니라 **직전 FALL_STILL_S 초**를 통째로 보고 판단한다.
        # 충격 이후 전부가 아니라 최근 구간이어야 한다. 충격 이후로 잡으면 창이
        # 계속 길어져서, 오래전 값이 지금 정지해 있다는 판단을 계속 가로막는다.
        rels, present_frac = self._window(now - FALL_STILL_S, now)
        if len(rels) < FALL_STILL_S / max(self.hop_s, 1e-3) * 0.6:
            return self._no(now, rel, still_s, "정지 구간 표본 부족")
        if present_frac < PRESENT_FRAC:
            return self._no(now, rel, still_s, "레이더에 사람 없음")           # ④ 걸어 나갔다
        if float(np.percentile(rels, STILL_Q)) > REL_STILL:
            return self._no(now, rel, still_s, "정지가 끊김")
        if vetoed:
            return self._no(now, rel, still_s, "모델이 앉기·눕기로 판단")      # ⑤
        if not self.scale.ready:
            return self._no(now, rel, still_s, "이 방의 기준이 아직 안 잡힘")

        self.latched_t = now
        self.last = FallVerdict(True, "충격 뒤 정지 지속", self.impulse_t, still_s, rel)
        return self.last

    # ----------------------------------------------------------------- 내부
    def _no(self, now: float, rel: float, still_s: float, why: str) -> FallVerdict:
        self.last = FallVerdict(False, why, self.impulse_t, still_s, rel)
        return self.last

    def _clear(self, now: float, rel: float, still_s: float, why: str) -> FallVerdict:
        self.latched_t = None
        self.impulse_t = None
        self.last = FallVerdict(False, why, None, still_s, rel)
        return self.last
