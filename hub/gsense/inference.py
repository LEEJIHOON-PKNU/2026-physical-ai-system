"""Room-state inference: rule engine (works on day one) + optional trained model.

States
    absent        nobody in the sensing volume
    present_still someone present, not moving (sitting / lying / standing still)
    moving        someone moving / walking
    fall_suspect  impulsive motion followed by prolonged stillness near floor level
Activity (when a model is loaded): empty / still / walk / run / lie / sit / fall.
"""
from __future__ import annotations

import pickle
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np

from . import features as F
from .context import ContextBuffer, augment_names, sequence_names
from .smoother import ActivitySmoother
from .store import Store

STATES = ("absent", "present_still", "moving", "fall_suspect")


@dataclass
class Thresholds:
    # CSI motion index (normalised std over selected bins); calibrated per room
    # by `calibrate()` from an empty-room baseline.  Defaults work for 2-5 m links.
    motion_on: float = 0.06
    motion_off: float = 0.035
    impulse_jerk: float = 0.25        # peak frame-to-frame delta -> "impulsive"
    radar_presence_energy: int = 25   # static energy that counts as presence
    fall_still_s: float = 8.0         # stillness after impulse to raise fall_suspect
    fall_window_s: float = 3.0        # impulse must precede stillness within this


@dataclass
class RoomState:
    state: str = "absent"
    activity: str = "empty"
    confidence: float = 0.0
    motion_index: float = 0.0
    presence_score: float = 0.0
    radar_state: int = 0
    radar_distance_cm: int = 0
    n_links: int = 0
    n_radars: int = 0
    t: float = 0.0
    model: str = "rules"
    extras: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        d = {k: getattr(self, k) for k in ("state", "activity", "confidence", "motion_index", "presence_score",
                                           "radar_state", "radar_distance_cm", "n_links", "n_radars", "t", "model")}
        d.update(self.extras)
        return d


class ModelBundle:
    """A pickled sklearn-style classifier with feature names & label names."""
    def __init__(self, path: str | Path):
        with open(path, "rb") as f:
            obj = pickle.load(f)
        self.clf = obj["clf"]
        self.feature_names: list[str] = obj["feature_names"]
        self.labels: list[str] = obj["labels"]
        self.meta: dict = obj.get("meta", {})
        self.wants_context: bool = bool(self.meta.get("context"))
        # sequence models (numpy nets from zoo "tcn") take the last N raw rows instead of the lag/rolling vector
        self.seq_len: int = int(self.meta.get("sequence") or 0)
        # a bundle trained on CSI features must not judge from a dead stream
        # (zero-filled CSI looks like the sensor-dead fall windows of old data)
        self.needs_csi: bool = any(n.split("~")[0].startswith("csi_") for n in self.feature_names)
        self.merge4: dict = self.meta.get("merge4") or {}

    def _align(self, x: np.ndarray, names: list[str]) -> np.ndarray:
        idx = {n: i for i, n in enumerate(names)}
        return np.array([x[idx[n]] if n in idx else 0.0 for n in self.feature_names], dtype=np.float32)[None, :]

    def predict_proba(self, x: np.ndarray, names: list[str]) -> np.ndarray:
        """Class probabilities in self.labels order (requires a proba-capable clf)."""
        return self.clf.predict_proba(self._align(x, names))[0]

    def predict(self, x: np.ndarray, names: list[str]) -> tuple[str, float]:
        # align features by name (robust to added/removed columns)
        idx = {n: i for i, n in enumerate(names)}
        v = np.array([x[idx[n]] if n in idx else 0.0 for n in self.feature_names], dtype=np.float32)[None, :]
        if hasattr(self.clf, "predict_proba"):
            p = self.clf.predict_proba(v)[0]
            k = int(np.argmax(p))
            return self.labels[k], float(p[k])
        k = int(self.clf.predict(v)[0])
        return self.labels[k], 1.0


class Engine:
    def __init__(self, store: Store, window_s: float = 2.0, thresholds: Optional[Thresholds] = None,
                 model_path: Optional[str] = None):
        self.store = store
        self.window_s = window_s
        self.th = thresholds or Thresholds()
        self.model: Optional[ModelBundle] = None
        self.model_path = model_path
        self.history: deque = deque(maxlen=600)       # (t, motion_index, jerk, present)
        self.last_impulse_t: float = 0.0
        self.state = RoomState()
        self.baseline: Optional[float] = None
        self.ctx = ContextBuffer()                    # temporal-context features for the lab model
        self._names_a: tuple[list[str], list[str]] = ([], [])   # cache: raw names -> augmented / sequence names
        self.smoother = ActivitySmoother()            # EMA + 히스테리시스 + 전이 개연성 + 낙상 fast-path
        self._quiet: deque = deque(maxlen=240)        # radar-absent motion samples for auto-calibration
        self.last_x: Optional[np.ndarray] = None
        self.last_names: list[str] = []
        self.still_since: float = 0.0
        if model_path and Path(model_path).exists():
            try:
                self.model = ModelBundle(model_path)
            except Exception as e:  # noqa: BLE001
                print(f"[inference] model load failed: {e}")

    # --------------------------------------------------------------- helpers
    def _link_feats(self, now: float) -> dict[str, np.ndarray]:
        out = {}
        with self.store.lock:
            for k, lb in self.store.links.items():
                if not lb.times or now - lb.times[-1] > 2.0:
                    continue                       # stale link
                ts, amps = lb.window(self.window_s, now)
                if len(ts) < 8:
                    continue
                rs = np.fromiter(lb.rssi, dtype=np.float32)[-len(ts):]
                out[k] = F.link_features(ts, amps, rs, self.window_s)
        return out

    def _radar_feats(self, now: float) -> dict[int, np.ndarray]:
        out = {}
        with self.store.lock:
            for nid, n in self.store.nodes.items():
                if not n.radar or now - n.radar_time > 3.0:
                    continue
                frames = [r.as_dict() for (t, r) in n.radar_hist if now - t <= self.window_s]
                if frames:
                    out[nid] = F.radar_features(frames)
        return out

    def _auto_calibrate(self) -> None:
        """Firmware feature 12, lab-side: when the radar has said "nobody here"
        long enough, this room's own quiet motion floor sets the thresholds.
        Without it the defaults (tuned for quiet homes) sit far below the floor
        of a busy classroom and the rule engine can never see "stillness"."""
        base = float(np.percentile(self._quiet, 90))
        self.baseline = base
        self.th.motion_on = max(0.02, base * 2.2)
        self.th.motion_off = max(0.012, base * 1.4)
        print(f"[inference] auto-calibrated from {len(self._quiet)} quiet windows: "
              f"floor {base:.3f} -> on {self.th.motion_on:.3f} / off {self.th.motion_off:.3f}")

    def calibrate(self, seconds: float = 10.0) -> dict:
        """Empty-room baseline: set motion thresholds relative to the quiet floor."""
        vals = [m for (t, m, j, p) in self.history if time.time() - t <= seconds]
        if len(vals) < 5:
            return {"ok": False, "reason": "not enough history"}
        base = float(np.percentile(vals, 90))
        self.baseline = base
        self.th.motion_on = max(0.02, base * 2.2)
        self.th.motion_off = max(0.012, base * 1.4)
        return {"ok": True, "baseline": base, "motion_on": self.th.motion_on, "motion_off": self.th.motion_off}

    # ------------------------------------------------------------------ step
    def step(self, now: Optional[float] = None) -> RoomState:
        now = now or time.time()
        lf = self._link_feats(now)
        rf = self._radar_feats(now)
        x, names = F.fuse(lf, rf)
        fi = {n: i for i, n in enumerate(names)}

        motion = float(x[fi["csi_motion_index_max"]]) if lf else 0.0
        jerk = float(x[fi["csi_peak_jerk_max"]]) if lf else 0.0
        r_state = int(x[fi["r_state_max"]]) if rf else 0
        r_stat_e = float(x[fi["r_stat_e_max"]]) if rf else 0.0
        r_mov_e = float(x[fi["r_mov_e_max"]]) if rf else 0.0
        r_dist = int(x[fi["r_det_cm_max"]]) if rf else 0

        # presence: radar static/moving energy OR CSI motion
        radar_present = r_state in (1, 2, 3) and (r_stat_e >= self.th.radar_presence_energy or r_mov_e >= 30)
        # auto-calibration: the radar (threshold-independent) vouches the room is
        # empty; those windows teach us this room's CSI motion floor
        if rf and not radar_present and lf:
            self._quiet.append(motion)
            if self.baseline is None and len(self._quiet) >= 60:      # ~30 s of radar-quiet
                self._auto_calibrate()
        prev = self.state.state
        csi_moving = motion >= self.th.motion_on or (prev in ("moving",) and motion >= self.th.motion_off)
        present = radar_present or csi_moving

        if jerk >= self.th.impulse_jerk and csi_moving:
            self.last_impulse_t = now
        self.history.append((now, motion, jerk, present))

        state = "absent"
        if present:
            state = "moving" if (csi_moving or r_mov_e >= 40) else "present_still"
        # fall heuristic: impulse, then still for fall_still_s while still present (radar static)
        if self.last_impulse_t and now - self.last_impulse_t <= self.th.fall_window_s + self.th.fall_still_s:
            since = now - self.last_impulse_t
            recent = [m for (t, m, j, p) in self.history if t > self.last_impulse_t + self.th.fall_window_s]
            if since >= self.th.fall_window_s + self.th.fall_still_s and recent and max(recent) < self.th.motion_off and radar_present:
                state = "fall_suspect"
        if prev == "fall_suspect" and state != "moving" and now - self.last_impulse_t < 60:
            state = "fall_suspect"        # latch until motion resumes or 60 s

        activity, conf, model_name = {"absent": "empty", "present_still": "still", "moving": "walk",
                                      "fall_suspect": "fall"}[state], 0.6, "rules"
        state4 = {"absent": "부재", "present_still": "재실", "moving": "움직임", "fall_suspect": "낙상"}[state]
        model_ready = self.model is not None and (lf or rf) and (lf or not self.model.needs_csi)
        if model_ready:
            try:
                x_in, names_in = x, names
                if self.model.wants_context or self.model.seq_len:
                    x_in = self.ctx.push(now, x)             # one push per hop; history shared by both views
                    if self._names_a[0] != names:
                        self._names_a = (list(names), sequence_names(names, self.model.seq_len) if self.model.seq_len
                                         else augment_names(names))
                    names_in = self._names_a[1]
                    if self.model.seq_len:
                        x_in = self.ctx.sequence(self.model.seq_len)
                if hasattr(self.model.clf, "predict_proba"):
                    labs = self.model.labels
                    p = self.model.predict_proba(x_in, names_in)
                    activity, conf = self.smoother.update(p, labs)
                    # 2단계 낙상: 모델의 순간 의심(확신 낮아도)은 경보를 직접 울리지
                    # 않고 규칙 엔진의 확인 장치(임펄스 -> 정지 지속)에 접수된다.
                    # 이후 정말 쓰러져 있으면 fall_suspect 로 확정되고, 일어나서
                    # 걸으면 자동 해제된다 -- 문턱을 낮추지 않고 재현율을 올리는 길
                    if "fall" in labs and float(p[labs.index("fall")]) >= 0.5:
                        self.last_impulse_t = now
                    if self.model.merge4:
                        agg: dict[str, float] = {}
                        for j, l in enumerate(labs):
                            m4 = self.model.merge4.get(l, l)
                            agg[m4] = agg.get(m4, 0.0) + float(self.smoother.p_ema[j])
                        state4 = max(agg, key=agg.get)
                else:
                    activity, conf = self.model.predict(x_in, names_in)
                model_name = self.model.meta.get("name", "model")
                # smoother.act already required FALL_STREAK_MIN consecutive high-confidence
                # frames to become "fall" -- that IS the confirmation. conf here is the lagging
                # EMA value (can undershoot right as act flips), so this is just a sanity floor,
                # not a second independent gate (2026-08-26: was 0.7, double-gating suppressed
                # real falls on the retrained radar-window model).
                if activity == "fall" and conf > 0.2:
                    state = "fall_suspect"
                    state4 = "낙상"
            except Exception as e:  # noqa: BLE001
                model_name = f"rules (model error: {e})"

        # v0.5: node vital reports (respiration / cadence), only meaningful while still
        vit = {"bpm": 0.0, "conf": 0.0, "node": 0}; cadence = 0.0; periodicity = 0.0; still_s = 0
        with self.store.lock:
            for nid, n in self.store.nodes.items():
                if not n.vital or now - n.vital_time > 8.0:
                    continue
                v = n.vital
                if v.bpm > 0 and v.conf > vit["conf"] and state == "present_still":
                    vit = {"bpm": v.bpm, "conf": v.conf, "node": nid}
                if v.cadence_hz > 0 and v.periodicity > periodicity:
                    periodicity, cadence = v.periodicity, v.cadence_hz
        if state == "moving" or state == "absent":
            self.still_since = 0.0
        elif not self.still_since:
            self.still_since = now
        still_s = int(now - self.still_since) if self.still_since else 0
        # "still" is its own trained class now (not guessed from stillness duration into sit/lie --
        # sit/lie are the brief transition motions the model should classify directly).
        self.last_x, self.last_names = x, names
        presence_score = min(1.0, 0.5 * float(radar_present) + min(0.5, motion / max(self.th.motion_on, 1e-6) * 0.5))
        self.state = RoomState(state=state, activity=activity, confidence=round(conf, 3),
                               motion_index=round(motion, 4), presence_score=round(presence_score, 3),
                               radar_state=r_state, radar_distance_cm=r_dist, n_links=len(lf), n_radars=len(rf),
                               t=now, model=model_name,
                               extras={"state4": state4,
                                       "jerk": round(jerk, 4), "radar_static_e": r_stat_e, "radar_moving_e": r_mov_e,
                                       "thresholds": {"on": round(self.th.motion_on, 4), "off": round(self.th.motion_off, 4)},
                                       "links": {k: round(float(v[0]), 4) for k, v in lf.items()},
                                       "vitals": {"bpm": round(vit["bpm"], 1), "conf": round(vit["conf"], 2), "node": vit["node"]},
                                       "cadence_hz": round(cadence, 2), "periodicity": round(periodicity, 2), "still_s": still_s})
        return self.state
