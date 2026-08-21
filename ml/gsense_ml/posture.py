"""Keypoints -> posture / activity labels.  Pure numpy, unit-tested.

COCO-17 keypoint order (Ultralytics pose models):
 0 nose 1 l_eye 2 r_eye 3 l_ear 4 r_ear 5 l_shoulder 6 r_shoulder 7 l_elbow
 8 r_elbow 9 l_wrist 10 r_wrist 11 l_hip 12 r_hip 13 l_knee 14 r_knee 15 l_ankle 16 r_ankle

Labels produced
    posture  : standing | sitting | lying | bending | unknown
    activity : empty | walking | standing | sitting | lying | fall | transition
The fall rule is temporal: torso goes from upright to horizontal fast (hip drop
velocity + angle change within FALL_WINDOW_S) and then stays low/lying.
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field

import numpy as np

L_SH, R_SH, L_HIP, R_HIP, L_KNEE, R_KNEE, L_ANK, R_ANK = 5, 6, 11, 12, 13, 14, 15, 16
NOSE = 0

CONF_MIN = 0.3


def _mid(kp: np.ndarray, a: int, b: int):
    """Midpoint of two keypoints if both are confident, else None.  kp: [17, 3] (x, y, conf)."""
    if kp[a, 2] >= CONF_MIN and kp[b, 2] >= CONF_MIN:
        return (kp[a, :2] + kp[b, :2]) / 2.0
    if kp[a, 2] >= CONF_MIN:
        return kp[a, :2].copy()
    if kp[b, 2] >= CONF_MIN:
        return kp[b, :2].copy()
    return None


def torso_angle_deg(kp: np.ndarray) -> float | None:
    """Angle of the shoulder-mid -> hip-mid vector from vertical (0 = upright, 90 = horizontal)."""
    sh, hp = _mid(kp, L_SH, R_SH), _mid(kp, L_HIP, R_HIP)
    if sh is None or hp is None:
        return None
    v = hp - sh
    n = np.linalg.norm(v)
    if n < 1e-3:
        return None
    return float(np.degrees(np.arccos(np.clip(abs(v[1]) / n, 0, 1))))


def knee_angle_deg(kp: np.ndarray) -> float | None:
    """Mean hip-knee-ankle angle (180 = straight leg, ~90 = sitting)."""
    angles = []
    for hip, knee, ank in ((L_HIP, L_KNEE, L_ANK), (R_HIP, R_KNEE, R_ANK)):
        if min(kp[hip, 2], kp[knee, 2], kp[ank, 2]) < CONF_MIN:
            continue
        a = kp[hip, :2] - kp[knee, :2]; b = kp[ank, :2] - kp[knee, :2]
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        if na < 1e-3 or nb < 1e-3:
            continue
        angles.append(np.degrees(np.arccos(np.clip(np.dot(a, b) / (na * nb), -1, 1))))
    return float(np.mean(angles)) if angles else None


def posture_from_keypoints(kp: np.ndarray, box_wh: tuple[float, float] | None = None) -> str:
    """Single-frame posture."""
    ta = torso_angle_deg(kp)
    ka = knee_angle_deg(kp)
    aspect = (box_wh[0] / box_wh[1]) if box_wh and box_wh[1] > 0 else None
    if ta is None:
        if aspect is not None:
            return "lying" if aspect > 1.4 else "unknown"
        return "unknown"
    if ta >= 60 or (aspect is not None and aspect > 1.6 and ta >= 40):
        return "lying"
    if 35 <= ta < 60:
        return "bending"
    if ka is not None and ka < 130:
        return "sitting"
    # sitting with legs hidden: hips close to bottom of a short box
    if aspect is not None and aspect > 0.75 and ka is None:
        return "sitting"
    return "standing"


@dataclass
class Track:
    """Temporal smoothing + activity rules for one person (or the most confident person)."""
    fps_hint: float = 15.0
    hist: deque = field(default_factory=lambda: deque(maxlen=300))   # (t, posture, hip_y_norm, torso_angle)
    fall_t: float = 0.0
    FALL_WINDOW_S: float = 1.2
    FALL_DROP: float = 0.18          # hip y drop as a fraction of frame height within the window
    FALL_LATCH_S: float = 10.0
    WALK_SPEED: float = 0.06         # hip x/y displacement per second, fraction of frame

    def update(self, t: float, posture: str, hip_xy_norm: np.ndarray | None, torso_angle: float | None) -> dict:
        self.hist.append((t, posture, hip_xy_norm, torso_angle))
        recent = [h for h in self.hist if t - h[0] <= 1.0]
        short = [h[1] for h in recent if t - h[0] <= 0.6 and h[1] != "unknown"]
        smooth = max(set(short), key=short.count) if short else "unknown"
        # speed of hip point over the last second
        pts = [(h[0], h[2]) for h in recent if h[2] is not None]
        speed = 0.0
        if len(pts) >= 2 and pts[-1][0] > pts[0][0]:
            d = np.linalg.norm(pts[-1][1] - pts[0][1])
            speed = float(d / (pts[-1][0] - pts[0][0]))
        # fall: rapid hip drop + torso becoming horizontal
        win = [h for h in self.hist if t - h[0] <= self.FALL_WINDOW_S and h[2] is not None]
        if len(win) >= 2:
            drop = float(win[-1][2][1] - win[0][2][1])          # y grows downward in images
            ta0 = win[0][3] if win[0][3] is not None else 0.0
            ta1 = win[-1][3] if win[-1][3] is not None else 0.0
            if drop >= self.FALL_DROP and ta1 >= 55 and ta1 - ta0 >= 30:
                self.fall_t = t
        activity = "transition"
        if self.fall_t and t - self.fall_t <= self.FALL_LATCH_S and smooth != "standing":
            activity = "fall"                      # latched until the person is clearly up again
        elif smooth == "standing":
            activity = "walking" if speed >= self.WALK_SPEED else "standing"
        elif smooth in ("sitting", "lying"):
            activity = smooth
        elif smooth == "bending":
            activity = "transition"
        return {"posture": smooth, "activity": activity, "speed": round(speed, 4),
                "fall_latched": bool(self.fall_t and t - self.fall_t <= self.FALL_LATCH_S)}


def hip_norm(kp: np.ndarray, frame_wh: tuple[int, int]) -> np.ndarray | None:
    hp = _mid(kp, L_HIP, R_HIP)
    if hp is None:
        return None
    return np.array([hp[0] / frame_wh[0], hp[1] / frame_wh[1]], dtype=np.float32)
