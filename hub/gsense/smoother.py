"""활동 라벨 평활기: Engine(라이브)과 compare.py(재생)가 같은 코드를 쓴다.

사람의 동작은 연속적이다. 그 사실을 세 층으로 쓴다.

 1. 전이 개연성. 빈방에서 걷지 않고 "가만히"가 나타날 수 없고, 앉는·눕는
    동작 도중의 신호는 낙상과 닮았다. 현재 상태를 조건으로 비개연적 전환의
    확률을 깎는다. 0으로 만들지는 않는다 -- 증거가 충분히 강하면 어떤 전환도
    항상 일어날 수 있어야 한다(개연성은 사전확률이지 금지 목록이 아니다).
 2. EMA 평활 + 히스테리시스. 도전 클래스가 현 클래스를 여유 있게 이길 때만
    라벨을 바꾼다. 화면 깜빡임과 순간 오분류를 막는다.
 3. 낙상 fast-path. 낙상은 순간 사건이라 평활을 기다리지 않는다. 단, 앉는·
    눕는 동작 중에는 문턱을 올려 닮은꼴 오경보를 억제한다.
"""
from __future__ import annotations

from typing import Optional

import numpy as np

EMA_A = 0.5              # 순간 확률과 이력의 혼합비
MARGIN = 0.08            # 히스테리시스: 도전자가 이만큼 이겨야 전환
FALL_FAST = 0.6          # 낙상 fast-path 기본 문턱 (순간 확률)
FALL_FAST_GUARDED = 0.75 # 앉기·눕기 동작 중의 낙상 문턱 (닮은꼴 구간)
FALL_OVER_SEAT = 0.15    # 낙상이 앉기+눕기 합을 이만큼 앞서야 fast-path 를 탄다

# (지금 상태, 후보) -> 확률 배수.  1.0 은 생략, 값이 작을수록 비개연적 전환.
PRIOR = {
    # 사람은 걸어 들어오고 걸어 나간다: 빈방과 정지 계열의 직접 왕래를 억제
    ("empty", "still"): 0.35, ("empty", "sit"): 0.35, ("empty", "lie"): 0.35,
    ("still", "empty"): 0.35, ("sit", "empty"): 0.35, ("lie", "empty"): 0.35,
    # 앉는·눕는 동작은 낙상과 신호가 닮았다: 사전확률로 한 번 더 누른다
    ("sit", "fall"): 0.5, ("lie", "fall"): 0.5,
    # 동작 직후 전력 질주, 쓰러진 직후 정상 주행 재개는 드물다
    ("sit", "run"): 0.5, ("lie", "run"): 0.5,
    ("fall", "run"): 0.5, ("fall", "walk"): 0.7,
}


class ActivitySmoother:
    def __init__(self) -> None:
        self.p_ema: Optional[np.ndarray] = None
        self.act: Optional[str] = None

    def reset(self) -> None:
        self.p_ema, self.act = None, None

    def update(self, p: np.ndarray, labels: list[str]) -> tuple[str, float]:
        """순간 클래스 확률 p (labels 순서) -> (활동, 신뢰도)."""
        prev = self.act if self.act in labels else None
        q = np.asarray(p, dtype=np.float64).copy()
        if prev is not None:
            for j, l in enumerate(labels):
                q[j] *= PRIOR.get((prev, l), 1.0)
            s = q.sum()
            q = q / s if s > 1e-9 else np.asarray(p, dtype=np.float64)
        if self.p_ema is None or len(self.p_ema) != len(q):
            self.p_ema = q
        else:
            self.p_ema = EMA_A * q + (1 - EMA_A) * self.p_ema
        k = int(np.argmax(self.p_ema))
        if prev is None or labels[k] == prev or self.p_ema[k] >= self.p_ema[labels.index(prev)] + MARGIN:
            self.act = labels[k]
        if "fall" in labels:
            # 전에는 **직전 라벨**이 sit/lie 일 때만 문턱을 올렸다. 그런데 위험한
            # 구간은 앉아 있는 동안이 아니라 **앉는 순간**이고, 그때 직전 라벨은
            # 아직 walk/still 이라 보호가 걸리지 않았다. 그래서 절대 문턱 대신
            # 앉기·눕기를 얼마나 앞서는지로 건다. 앉기가 따라붙는 한 낙상으로
            # 건너뛰지 않는다.
            f = q[labels.index("fall")]
            seat = sum(q[labels.index(l)] for l in ("sit", "lie") if l in labels)
            thr = FALL_FAST_GUARDED if prev in ("sit", "lie") else FALL_FAST
            if f >= thr and f >= seat + FALL_OVER_SEAT:
                self.act = "fall"
        return self.act, float(self.p_ema[labels.index(self.act)])
