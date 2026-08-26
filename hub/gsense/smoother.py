"""활동 라벨 평활기: Engine(라이브)과 compare.py(재생)가 같은 코드를 쓴다.

사람의 동작은 연속적이다. 그 사실을 세 층으로 쓴다.

 1. 전이 개연성. 빈방에서 걷지 않고 "가만히"가 나타날 수 없고, 앉는·눕는
    동작 도중의 신호는 낙상과 닮았다. 현재 상태를 조건으로 비개연적 전환의
    확률을 깎는다. 0으로 만들지는 않는다 -- 증거가 충분히 강하면 어떤 전환도
    항상 일어날 수 있어야 한다(개연성은 사전확률이지 금지 목록이 아니다).
 2. (2026-08-26 제거) 원래 EMA 평활 + 히스테리시스로 화면 깜빡임을 막았으나,
    사용자 요청으로 없앰 -- 매 순간 확률의 1등을 그대로 활동으로 씀.
 3. 낙상 fast-path. 낙상은 순간 사건이라 평활을 기다리지 않는다. 단, 앉는·
    눕는 동작 중에는 문턱을 올려 닮은꼴 오경보를 억제하고, 창 한 번의 튐이
    아니라 FALL_STREAK_MIN번 연속으로 문턱을 넘어야 확정한다 (사람 기준
    검증 정확도가 아직 낮아 순간 오분류가 잦기 때문 -- 2026-08-25).
"""
from __future__ import annotations

from typing import Optional

import numpy as np

FALL_FAST = 0.3          # 낙상 fast-path 문턱 (순간 확률). 2026-08-26: 앉기/눕기 중 문턱을
                         # 따로 안 두고 통일 (사용자 요청), 0.4->0.3으로 더 낮춤.
FALL_FAST_GUARDED = 0.3
FALL_STREAK_MIN = 1      # 팀원 원본엔 이 개념이 없음(사실상 1과 동일) -- 그대로 둠

# (지금 상태, 후보) -> 확률 배수.  1.0 은 생략, 값이 작을수록 비개연적 전환.
PRIOR = {
    # 사람은 걸어 들어오고 걸어 나간다: 빈방과 정지 계열의 직접 왕래를 억제
    ("empty", "still"): 0.35, ("empty", "sit"): 0.35, ("empty", "lie"): 0.35,
    ("still", "empty"): 0.35, ("sit", "empty"): 0.35, ("lie", "empty"): 0.35,
    # 동작 직후 전력 질주, 쓰러진 직후 정상 주행 재개는 드물다
    ("sit", "run"): 0.5, ("lie", "run"): 0.5,
    ("fall", "run"): 0.5, ("fall", "walk"): 0.7,
}


class ActivitySmoother:
    def __init__(self) -> None:
        self.p_ema: Optional[np.ndarray] = None
        self.act: Optional[str] = None
        self._fall_streak: int = 0

    def reset(self) -> None:
        self.p_ema, self.act = None, None
        self._fall_streak = 0

    def update(self, p: np.ndarray, labels: list[str]) -> tuple[str, float]:
        """순간 클래스 확률 p (labels 순서) -> (활동, 신뢰도)."""
        prev = self.act if self.act in labels else None
        q = np.asarray(p, dtype=np.float64).copy()
        if prev is not None:
            for j, l in enumerate(labels):
                q[j] *= PRIOR.get((prev, l), 1.0)
            s = q.sum()
            q = q / s if s > 1e-9 else np.asarray(p, dtype=np.float64)
        self.p_ema = q  # 2026-08-26: EMA/히스테리시스 스무딩 제거 (사용자 요청) -- 매 순간 값 그대로 반영
        self.act = labels[int(np.argmax(q))]
        if "fall" in labels:
            thr = FALL_FAST_GUARDED if prev in ("sit", "lie") else FALL_FAST
            if q[labels.index("fall")] >= thr:
                self._fall_streak += 1
            else:
                self._fall_streak = 0
            if self._fall_streak >= FALL_STREAK_MIN:
                self.act = "fall"
        return self.act, float(self.p_ema[labels.index(self.act)])
