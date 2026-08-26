"""Data collection: camera pose -> posture/activity label, guided protocols,
and the per-hop window writer that ties CSI features to labels in SQLite.

Pose sources
    browser  /api/pose batches from collect.html (MediaPipe Pose, 33 landmarks,
             normalised x,y,visibility) -- the phone/laptop camera, nothing leaves
             the LAN but keypoints
    yolo     ml/gsense_ml/labeler.py (COCO-17 pixels) posting to /api/labels with
             extra={posture, activity, kp}
Both are reduced to COCO-17 (x, y, conf) in a unit square and run through the
same posture rules (posture.py) and the same temporal Track, so labels agree.

Label priority per window (2 s, hop 0.5 s):  manual button > camera activity
(majority inside the window, ignoring 'transition') > protocol step.
"""
from __future__ import annotations

import json
import time
from collections import Counter, deque
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

from . import features as F
from .posture import Track, posture_from_keypoints, torso_angle_deg

# MediaPipe Pose (33) -> COCO-17 indices
MP_TO_COCO = [0, 2, 5, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]

# The one label vocabulary every source must end up in (buttons, camera, protocol, DB, model).
# "standing still" is `still`; the old protocol/camera word "stand" was a second spelling of it
# that became its own class at training time (and mapped to `empty` in the node's tree export).
CLASSES = ["empty", "still", "walk", "run", "sit", "lie", "fall"]
LEGACY = {"stand": "still", "standing": "still", "sitting": "sit", "walking": "walk", "lying": "lie",
          "lying_bed": "lie", "lying_floor": "fall", "running": "run", "absent": "empty", "present": "still"}


#: 누른 라벨이 유효한 시간. 이 시간이 지나면 창은 라벨 없이 저장된다.
#: 낙상은 2~3초짜리 사건이라 4초를 넘겨 붙는 라벨은 낙상이 아니라 그 뒤의 정지다.
#: 실제로 이것 때문에 버튼을 켜 둔 채 40~80초를 녹화한 638창이 "낙상"으로 학습에
#: 들어갔고, 모델이 "낙상 = 조용한 신호" 를 배웠다 (docs/FALL.md).
#: 나머지는 오래 유지되는 게 정상이지만(5분 앉아 있기), 세션을 켜 두고 잊는 것을
#: 막으려고 상한을 둔다. ml/gsense_ml/train.py 의 FALL_SPAN 과 같은 값이다.
LABEL_MAX_S = {"fall": 4.0}
LABEL_MAX_DEFAULT_S = 300.0
#: 라벨원 없이 이만큼 녹화되면 수집 페이지에 경고를 띄운다.
NO_LABEL_WARN_S = 20.0


def label_span_s(label: str) -> float:
    return LABEL_MAX_S.get(label, LABEL_MAX_DEFAULT_S)


def canon_label(label) -> str | None:
    """Any spelling -> canonical class; "" stays "" (a span closer); unknown -> None."""
    if label is None:
        return None
    lab = str(label).strip()
    if lab == "":
        return ""
    lab = LEGACY.get(lab, lab)
    return lab if lab in CLASSES else None


# camera activity -> training class (same map as ml/gsense_ml/dataset.py)
LABEL_MAP = {"empty": "empty", "standing": "still", "sitting": "sit", "walking": "walk", "lying": "lie",
             "lying_bed": "lie", "lying_floor": "fall", "fall": "fall", "transition": None,
             "stand": "still", "still": "still", "sit": "sit", "walk": "walk", "run": "run", "lie": "lie"}

# Guided protocols the team runs in front of the camera.  Each step: label for
# windows when no camera label is available, seconds, instruction (Korean).
PROTOCOLS = {
    "basic": {"title": "기본 6분: 서기·앉기·걷기·눕기", "steps": [
        {"label": "empty", "seconds": 30, "text": "방을 비워 주세요 (카메라 시야 밖으로)"},
        {"label": "still", "seconds": 45, "text": "노드 사이에 서 계세요 (가만히)"},
        {"label": "sit", "seconds": 45, "text": "의자에 앉아 계세요"},
        {"label": "walk", "seconds": 60, "text": "방 안을 천천히 걸어 다니세요"},
        {"label": "lie", "seconds": 60, "text": "바닥이나 매트에 누우세요"},
        {"label": "still", "seconds": 30, "text": "일어서서 제자리에 서 계세요"},
        {"label": "empty", "seconds": 30, "text": "다시 방을 비워 주세요"},
    ]},
    "fall": {"title": "낙상 5회 (매트 위에서!)", "steps": [
        {"label": "still", "seconds": 20, "text": "매트 옆에 서 계세요"},
        {"label": "fall", "seconds": 25, "text": "매트 위로 천천히 쓰러진 뒤 15초간 그대로 누워 계세요"},
        {"label": "still", "seconds": 15, "text": "일어나서 서 계세요"},
        {"label": "fall", "seconds": 25, "text": "다시 쓰러진 뒤 그대로"},
        {"label": "still", "seconds": 15, "text": "일어나서 서 계세요"},
        {"label": "fall", "seconds": 25, "text": "쓰러진 뒤 그대로"},
        {"label": "walk", "seconds": 20, "text": "방 안을 걸어 다니세요"},
        {"label": "fall", "seconds": 25, "text": "걷다가 쓰러진 뒤 그대로"},
        {"label": "still", "seconds": 15, "text": "일어나서 서 계세요"},
        {"label": "fall", "seconds": 25, "text": "마지막: 쓰러진 뒤 그대로"},
        {"label": "empty", "seconds": 20, "text": "방을 비워 주세요"},
    ]},
    "breath": {"title": "호흡 3분: 가만히 앉아/누워서", "steps": [
        {"label": "empty", "seconds": 20, "text": "방을 비워 주세요"},
        {"label": "sit", "seconds": 80, "text": "의자에 앉아 편하게 숨 쉬세요 (움직이지 않기). 호흡수를 세어 두세요"},
        {"label": "lie", "seconds": 80, "text": "누워서 편하게 숨 쉬세요 (움직이지 않기)"},
    ]},
    "daily": {"title": "일상 10분: 자유롭게", "steps": [
        {"label": "", "seconds": 600, "text": "평소처럼 생활하세요. 카메라가 라벨을 붙입니다"},
    ]},
}


def mp_to_coco(landmarks: list) -> np.ndarray:
    """[33][x,y,(z),visibility] normalised -> [17,3] (x, y, conf) in the unit square."""
    kp = np.zeros((17, 3), dtype=np.float32)
    for i, j in enumerate(MP_TO_COCO):
        if j < len(landmarks):
            l = landmarks[j]
            kp[i, 0] = float(l[0]); kp[i, 1] = float(l[1]); kp[i, 2] = float(l[-1]) if len(l) >= 3 else 1.0
    return kp


def coco_norm(kp: list, frame_wh: tuple[float, float]) -> np.ndarray:
    a = np.asarray(kp, dtype=np.float32).reshape(-1, 3)[:17]
    a = a.copy()
    if frame_wh[0] > 1 and frame_wh[1] > 1:
        a[:, 0] /= frame_wh[0]; a[:, 1] /= frame_wh[1]
    return a


@dataclass
class PoseTracker:
    """One temporal track per pose source (phone camera / laptop camera)."""
    track: Track = field(default_factory=lambda: Track(fps_hint=10.0))
    last: Optional[dict] = None
    n: int = 0

    def update(self, t: float, kp: np.ndarray, n_persons: int, box_wh: Optional[tuple[float, float]] = None) -> dict:
        if n_persons <= 0 or kp is None or (kp[:, 2] >= 0.3).sum() < 4:
            out = {"t": t, "n_persons": 0, "posture": "none", "activity": "empty", "conf": 0.0, "torso_deg": None, "hip": None, "speed": 0.0, "fall_latched": False}
        else:
            posture = posture_from_keypoints(kp, box_wh)
            hip = None
            if kp[11, 2] >= 0.3 and kp[12, 2] >= 0.3:
                hip = (kp[11, :2] + kp[12, :2]) / 2
            elif kp[11, 2] >= 0.3:
                hip = kp[11, :2]
            elif kp[12, 2] >= 0.3:
                hip = kp[12, :2]
            ta = torso_angle_deg(kp)
            o = self.track.update(t, posture, None if hip is None else hip.astype(np.float32), ta)
            conf = float(np.clip(kp[:, 2].mean(), 0, 1))
            out = {"t": t, "n_persons": n_persons, "posture": o["posture"], "activity": o["activity"], "conf": round(conf, 3),
                   "torso_deg": None if ta is None else round(ta, 1), "hip": None if hip is None else [round(float(hip[0]), 4), round(float(hip[1]), 4)],
                   "speed": o["speed"], "fall_latched": o["fall_latched"]}
        self.last = out; self.n += 1
        return out


@dataclass
class ProtocolRun:
    name: str
    started: float
    steps: list
    idx: int = 0
    paused_s: float = 0.0                 # time spent paused so far (signal gaps)
    pause_since: Optional[float] = None   # set while paused: the step clock stands still

    def pause(self, now: float) -> None:
        if self.pause_since is None:
            self.pause_since = now

    def resume(self, now: float) -> None:
        if self.pause_since is not None:
            self.paused_s += max(0.0, now - self.pause_since)
            self.pause_since = None

    def elapsed(self, now: float) -> float:
        """Step time that actually counted: wall time minus the paused stretches."""
        paused = self.paused_s + (max(0.0, now - self.pause_since) if self.pause_since is not None else 0.0)
        return max(0.0, now - self.started - paused)

    def current(self, now: float) -> Optional[dict]:
        e = self.elapsed(now)
        t = 0.0
        for i, s in enumerate(self.steps):
            if e < t + s["seconds"]:
                self.idx = i
                return {"index": i, "label": s["label"], "text": s["text"], "remaining_s": round(t + s["seconds"] - e, 1),
                        "total": len(self.steps), "elapsed_s": round(e, 1), "paused": self.pause_since is not None,
                        "paused_s": round(self.paused_s + (now - self.pause_since if self.pause_since is not None else 0.0), 1)}
            t += s["seconds"]
        return None

    def total_s(self) -> float:
        return float(sum(s["seconds"] for s in self.steps))


class Collector:
    """Glue between the hub loop, the pose sources and the DB."""

    def __init__(self, db, store, window_s: float = 2.0):
        self.db = db
        self.store = store
        self.window_s = window_s
        self.trackers: dict[str, PoseTracker] = {}
        self.cam_labels: deque = deque(maxlen=600)      # (t, source, activity)
        self.manual: deque = deque(maxlen=200)          # (t, label)
        self.protocol: Optional[ProtocolRun] = None
        self.last_pose_t = 0.0
        self.pose_fps = 0.0
        self._pose_times: deque = deque(maxlen=30)
        self.windows_written = 0
        self.dead_hops = 0                              # hops with no CSI and no radar while recording (not stored)
        self.last_client_t = 0.0                        # last request from a collection page (idle auto-stop)
        self.quick: Optional[dict] = None               # active quick capture {label, t0, t1}
        self.camera = False                             # this session promised camera poses (asked up front on the page)
        self.signal = None                              # SignalMonitor, attached by the hub
        self.hop_quality = 1.0                          # the current hop's signal quality (0..1), set by the hub

    def touch(self, now: Optional[float] = None) -> None:
        """A collection page is alive (status poll, pose batch, label press)."""
        self.last_client_t = now or time.time()

    # --------------------------------------------------------------- pose in
    def ingest_pose(self, source: str, frames: list[dict]) -> list[dict]:
        """frames: [{t, landmarks (33x[x,y,z,vis]) | kp17 [[x,y,c]...], frame_w, frame_h, n_persons, box_wh}]"""
        tr = self.trackers.setdefault(source, PoseTracker())
        out = []
        sid = self.store.session_id
        for fr in frames:
            t = float(fr.get("t") or time.time())
            n_persons = int(fr.get("n_persons", 1 if (fr.get("landmarks") or fr.get("kp17")) else 0))
            kp = None; fmt = ""
            if fr.get("landmarks"):
                kp = mp_to_coco(fr["landmarks"]); fmt = "mp33->coco17"
            elif fr.get("kp17"):
                kp = coco_norm(fr["kp17"], (fr.get("frame_w", 1), fr.get("frame_h", 1))); fmt = "coco17"
            box = tuple(fr["box_wh"]) if fr.get("box_wh") else None
            rec = tr.update(t, kp, n_persons, box)
            rec["source"] = source
            if sid:
                self.db.add_pose(sid, {**rec, "kp": kp, "kp_format": fmt})
            self.cam_labels.append((t, source, rec["activity"]))
            self._pose_times.append(t); self.last_pose_t = t
            out.append(rec)
        if len(self._pose_times) >= 2 and self._pose_times[-1] > self._pose_times[0]:
            self.pose_fps = round((len(self._pose_times) - 1) / (self._pose_times[-1] - self._pose_times[0]), 1)
        return out

    def add_manual(self, t: float, label: str) -> None:
        lab = canon_label(label)
        if lab is None:
            raise ValueError(f"unknown label {label!r} (use one of {', '.join(CLASSES)})")
        self.manual.append((t, lab))

    # ------------------------------------------------------------- protocol
    def start_protocol(self, name: str, now: Optional[float] = None) -> dict:
        p = PROTOCOLS.get(name)
        if not p:
            raise KeyError(name)
        self.protocol = ProtocolRun(name, now or time.time(), p["steps"])
        return self.protocol_status(now)

    def stop_protocol(self) -> None:
        self.protocol = None

    def protocol_status(self, now: Optional[float] = None) -> dict:
        now = now or time.time()
        if not self.protocol:
            return {"running": False}
        cur = self.protocol.current(now)
        if cur is None:
            self.protocol = None
            return {"running": False, "finished": True}
        return {"running": True, "name": self.protocol.name, "title": PROTOCOLS[self.protocol.name]["title"],
                "step": cur, "total_s": self.protocol.total_s()}

    # --------------------------------------------------------- label fusion
    def window_label(self, t0: float, t1: float) -> tuple[Optional[str], str]:
        # a pressed label stays active until the next button or session stop --
        # matching what the UI says (the old 3 s expiry silently unlabelled the
        # rest of manual sessions; /api/record/start clears the deque)
        m = [(tt, l) for (tt, l) in self.manual if tt <= t1]
        if m:
            tp, lab = max(m)
            # 누른 라벨은 영원히 붙어 있지 않는다. 유효 시간이 지나면 라벨 없이
            # 저장하고, 다른 라벨원(카메라·프로토콜)이 있으면 그쪽으로 넘긴다.
            if t1 <= tp + label_span_s(lab):
                return lab, "manual"
        cams = [LABEL_MAP.get(a) for (tt, s, a) in self.cam_labels if t0 <= tt <= t1]
        cams = [c for c in cams if c]
        if cams:
            return Counter(cams).most_common(1)[0][0], "camera"
        if self.protocol:
            cur = self.protocol.current(t1)
            if cur and cur["label"]:
                return cur["label"], "protocol"
        return None, ""

    # ---------------------------------------------------------- per-hop write
    def on_hop(self, now: float, x: np.ndarray, names: list[str], n_links: int, n_radars: int, state: dict) -> None:
        sid = self.store.session_id
        if not sid:
            return
        if n_links == 0 and n_radars == 0:
            # nothing arrived from the nodes this hop: an all-zero feature row teaches nothing and
            # 374 such rows were labelled "fall"/"still" in the first dataset.  Count it for the page,
            # let the hub's stream watchdog complain, but keep the DB clean.
            self.dead_hops += 1
            return
        label, source = self.window_label(now - self.window_s, now)
        # v0.5: vital-derived columns so the on-device tree (edge_model.h) can be trained from the same rows
        vit = state.get("vitals") or {}
        extra = np.array([state.get("cadence_hz", 0.0), state.get("periodicity", 0.0), vit.get("conf", 0.0), state.get("still_s", 0)], dtype=np.float32)
        x = np.concatenate([np.asarray(x, dtype=np.float32), extra]); names = list(names) + ["v_cadence_hz", "v_periodicity", "v_breath_conf", "v_still_s"]
        self.db.add_window(sid, now, self.window_s, x, names, label, source, n_links, n_radars, quality=self.hop_quality)
        self.windows_written += 1
        if int(now * 2) % 2 == 0:                         # 1 Hz state rows are plenty
            self.db.add_state(sid, state)

    def stream_status(self, now: Optional[float] = None) -> dict:
        """What the nodes are actually delivering right now, and the warnings the page should show."""
        now = now or time.time()
        links = self.store.alive_links(now)
        radars = self.store.alive_radars(now)
        rate = self.store.csi_rate_hz()
        recording = self.store.recording
        warnings = []
        if recording and links == 0 and radars == 0:
            warnings.append("노드에서 데이터가 오지 않습니다. 보드 전원과 허브 Wi-Fi 를 확인하세요 (녹화 시작을 다시 요청 중)")
        elif recording and links == 0:
            warnings.append("CSI 링크가 없습니다. 레이더만 들어오고 있습니다")
        elif recording and links < 6:
            warnings.append(f"CSI 링크가 {links}개뿐입니다 (보드 4대면 12개). 링크 예열 중이거나 센서 일부가 꺼져 있습니다")
        if recording and radars == 0 and links:
            warnings.append("레이더 데이터가 없습니다")
        if self.dead_hops and recording:
            warnings.append(f"이 세션에서 무신호 {self.dead_hops * 0.5:.0f}초는 저장하지 않았습니다")
        # 라벨원이 하나도 없는 채로 녹화되고 있는가. 창만 쌓이고 학습에는 못 쓴다.
        # 2026-08-26 에 팀원이 이 상태로 6번(창 3천여 개, 라벨 0) 수집했다.
        if recording and self.windows_written and not self.window_label(now - self.window_s, now)[0]:
            started = (getattr(self.store, "session_meta", None) or {}).get("started") or now
            if now - started >= NO_LABEL_WARN_S:
                warnings.append("라벨이 하나도 붙지 않고 있습니다. 카메라를 켜거나, 프로토콜을 고르거나, "
                                "아래 라벨 버튼을 누르세요. 지금 이대로는 창만 쌓이고 학습에 쓸 수 없습니다")
        out = {"links_alive": links, "radars_alive": radars, "csi_rate_hz": round(rate, 1),
               "stream_ok": bool(links or radars), "dead_hops": self.dead_hops, "warnings": warnings}
        if self.signal is not None:
            if self.signal.last is None or now - self.signal.last.get("t", 0) > 2.0:
                # the hub loop refreshes this every hop; a page asking before the first hop (or a
                # test without the loop) still gets a current verdict
                self.signal.check(now, recording=recording, camera=self.camera, pose_age_s=self.pose_age_s(now),
                                  session_started=(getattr(self.store, "session_meta", None) or {}).get("started"))
            sig = self.signal.status(now)
            # the monitor's reasons are the same facts in one place; the page shows those and keeps
            # the legacy warnings for anything the monitor does not cover (dead hops)
            out["signal"] = sig
            out["warnings"] = list(sig.get("reasons") or []) + [w for w in warnings if "무신호" in w]
        return out

    def status(self, now: Optional[float] = None) -> dict:
        now = now or time.time()
        latest = {}
        for s, tr in self.trackers.items():
            if tr.last:
                latest[s] = {**tr.last, "age_s": round(now - tr.last["t"], 1)}
        label, source = self.window_label(now - self.window_s, now)
        q = None
        if self.quick:
            q = {**self.quick, "remaining_s": round(max(0.0, self.quick["t1"] - now), 1)}
        return {"pose_sources": latest, "pose_fps": self.pose_fps, "pose_age_s": self.pose_age_s(now),
                "current_label": label, "label_source": source, "protocol": self.protocol_status(now),
                "windows_written": self.windows_written, "session_id": self.store.session_id,
                "camera": self.camera, "quick": q, **self.stream_status(now)}

    def pose_age_s(self, now: Optional[float] = None) -> Optional[float]:
        now = now or time.time()
        return round(now - self.last_pose_t, 1) if self.last_pose_t else None
