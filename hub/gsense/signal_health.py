"""Continuous signal check while a session records.

Every hop the hub asks `SignalMonitor.check()` what the nodes are actually delivering and
gets a grade the collection page can show as a traffic light:

    ok    enough live CSI links, little packet loss, radar present, camera (if the session
          asked for one) still posting poses
    warn  something is degraded (few links, loss, a silent radar, stale camera) -- the
          windows are still stored, with a lower `quality`
    bad   no CSI link at all -- the protocol pauses, nothing useful is stored

Grades are also folded into per-session bookkeeping (gaps, seconds lost, hops per grade)
that ends up in the session meta, so a session that looks long in the list but was half
silence can be told apart from a good one.
"""
from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Optional

GRADES = ("ok", "warn", "bad")
GRADE_KO = {"ok": "신호 좋음", "warn": "신호 약함", "bad": "신호 끊김"}

LINK_RATE_MIN_HZ = 10.0     # a live link below this is limping (nodes probe at ~50 Hz)
LOSS_WARN = 0.20            # CSI datagrams lost over the last few seconds
POSE_STALE_S = 4.0          # camera session, no pose batch for this long -> warn
GAP_MIN_S = 1.5             # a "bad" stretch shorter than this is a blip, not a gap
HISTORY_S = 120.0           # how much grade history the page strip shows


@dataclass
class _Gap:
    t0: float
    t1: Optional[float] = None

    @property
    def seconds(self) -> float:
        return round((self.t1 if self.t1 is not None else time.time()) - self.t0, 1)


@dataclass
class SessionSignal:
    """Per-session tally, reset when a session opens."""
    hops: dict = field(default_factory=lambda: {"ok": 0, "warn": 0, "bad": 0})
    gaps: list = field(default_factory=list)          # closed and open _Gap
    blips: int = 0                                    # bad stretches shorter than GAP_MIN_S
    open_gap: Optional[_Gap] = None
    quality_sum: float = 0.0
    quality_n: int = 0
    loss_max: float = 0.0
    links_min: Optional[int] = None
    links_max: int = 0
    camera_stale_s: float = 0.0

    def summary(self, now: Optional[float] = None) -> dict:
        now = now or time.time()
        gaps = [g for g in self.gaps if g.t1 is not None] + ([self.open_gap] if self.open_gap else [])
        gap_s = round(sum((g.t1 if g.t1 is not None else now) - g.t0 for g in gaps), 1)
        total = sum(self.hops.values())
        return {"hops": dict(self.hops), "gaps": len(gaps), "gap_s": gap_s, "blips": self.blips,
                "ok_ratio": round(self.hops["ok"] / total, 3) if total else None,
                "quality_mean": round(self.quality_sum / self.quality_n, 3) if self.quality_n else None,
                "loss_max": round(self.loss_max, 3), "links_min": self.links_min, "links_max": self.links_max,
                "camera_stale_s": round(self.camera_stale_s, 1)}


class SignalMonitor:
    def __init__(self, store, hop_s: float = 0.5) -> None:
        self.store = store
        self.hop_s = hop_s
        self._loss_hist: dict[int, deque] = {}        # node -> (t, recv, lost) samples, ~5 s
        self.history: deque = deque(maxlen=int(HISTORY_S / hop_s) + 1)   # (t, grade)
        self.session = SessionSignal()
        self.last: Optional[dict] = None
        self.paused_since: Optional[float] = None    # when the protocol was paused for a gap

    # ----------------------------------------------------------------- session bookkeeping
    def reset(self) -> None:
        self.session = SessionSignal()
        self.paused_since = None

    # ----------------------------------------------------------------- the check itself
    @staticmethod
    def expected_links(nodes_online: int) -> int:
        """Every board hears every other board: n*(n-1) directional links."""
        return max(0, nodes_online * (nodes_online - 1))

    def _loss(self, now: float, nodes: dict) -> float:
        """Fraction of CSI datagrams lost over roughly the last 5 s, all nodes together."""
        recv = lost = 0
        for nid, n in nodes.items():
            h = self._loss_hist.setdefault(nid, deque(maxlen=int(5.0 / self.hop_s) + 1))
            h.append((now, n["csi_recv"], n["csi_lost"]))
            if len(h) >= 2:
                recv += h[-1][1] - h[0][1]; lost += h[-1][2] - h[0][2]
        return lost / (recv + lost) if (recv + lost) > 0 else 0.0

    def check(self, now: Optional[float] = None, recording: bool = False, camera: bool = False,
              pose_age_s: Optional[float] = None, session_started: Optional[float] = None) -> dict:
        now = now or time.time()
        rep = self.store.signal_report(now)
        links = rep["links"]
        n_links = len(links)
        n_nodes = rep["nodes_online"]
        expected = self.expected_links(n_nodes)
        loss = self._loss(now, rep["nodes"])
        slow = [k for k, l in links.items() if l["rate_hz"] < LINK_RATE_MIN_HZ]
        bad_frames = sum(l["bad_frames"] for l in links.values())
        reasons: list[str] = []
        grade = "ok"
        warming = session_started is not None and now - session_started < 3.0   # links take 1-3 s to appear

        if not recording:
            # outside a session raw CSI does not flow (v0.7), so only the boards themselves can be judged
            if n_nodes == 0:
                grade = "bad"; reasons.append("보드가 한 대도 안 보입니다. 보드 전원과 허브 Wi-Fi 를 확인하세요")
            elif n_nodes < 4:
                grade = "warn"; reasons.append(f"보드 {n_nodes}대만 켜져 있습니다 (4대가 기본)")
        elif n_links == 0:
            grade = "warn" if warming else "bad"
            reasons.append("링크 예열 중입니다" if warming else "CSI 링크가 하나도 없습니다"
                           + ("" if n_nodes else ". 보드 전원과 허브 Wi-Fi 를 확인하세요"))
        else:
            if expected and n_links < expected * 0.5:
                grade = "warn"; reasons.append(f"CSI 링크가 {n_links}개뿐입니다 (보드 {n_nodes}대면 {expected}개)")
            if loss >= LOSS_WARN:
                grade = "warn"; reasons.append(f"패킷 손실 {loss * 100:.0f}% (노트북과 허브 사이 Wi-Fi 가 불안정)")
            if slow:
                grade = "warn"; reasons.append(f"느린 링크 {len(slow)}개 ({', '.join(slow[:3])})")
            if rep["radars_alive"] == 0:
                grade = "warn"; reasons.append("레이더 데이터가 없습니다")
        if recording and bad_frames and self.last and bad_frames > self.last.get("bad_frames", 0):
            grade = "warn" if grade == "ok" else grade
            reasons.append("값이 비어 있는 CSI 프레임이 들어옵니다 (보드 재부팅 권장)")
        camera_ok = None
        if camera and recording:
            camera_ok = pose_age_s is not None and pose_age_s <= POSE_STALE_S
            if not camera_ok and not warming:
                grade = "warn" if grade == "ok" else grade
                reasons.append("카메라 포즈가 안 들어옵니다 (폰 화면이 꺼졌거나 페이지가 뒤로 갔나요?)"
                               if pose_age_s is None else f"카메라 포즈가 {pose_age_s:.0f}초째 안 들어옵니다 (폰 화면을 켜 두세요)")

        # 0..1: how much of the expected CSI arrived, discounted by loss
        if n_links == 0:
            quality = 0.0
        else:
            quality = min(1.0, n_links / expected) if expected else 1.0
            quality *= (1.0 - min(1.0, loss))
        out = {"grade": grade, "grade_ko": GRADE_KO[grade], "reasons": reasons, "quality": round(quality, 3),
               "links_alive": n_links, "links_expected": expected, "nodes_online": n_nodes,
               "radars_alive": rep["radars_alive"], "loss": round(loss, 3), "slow_links": slow,
               "bad_frames": bad_frames, "camera": camera, "camera_ok": camera_ok, "pose_age_s": pose_age_s,
               "warming": warming, "t": now}
        self.last = out
        return out

    # ----------------------------------------------------------------- per-hop tally while recording
    def note(self, now: float, health: dict) -> dict:
        """Fold one hop's grade into the session tally.  Returns what changed this hop:
        {"gap_started": t0} / {"gap_ended": seconds} / {} so the hub can emit events."""
        s = self.session
        g = health["grade"]
        s.hops[g] += 1
        self.history.append((now, g))
        q = health["quality"]
        s.quality_sum += q; s.quality_n += 1
        s.loss_max = max(s.loss_max, health["loss"])
        n = health["links_alive"]
        s.links_min = n if s.links_min is None else min(s.links_min, n)
        s.links_max = max(s.links_max, n)
        if health.get("camera") and health.get("camera_ok") is False and not health.get("warming"):
            s.camera_stale_s += self.hop_s
        changed: dict = {}
        if g == "bad" and not health.get("warming"):
            if s.open_gap is None:
                s.open_gap = _Gap(now)
            elif now - s.open_gap.t0 >= GAP_MIN_S and not getattr(s.open_gap, "_announced", False):
                s.open_gap._announced = True          # type: ignore[attr-defined]
                changed["gap_started"] = s.open_gap.t0
        elif s.open_gap is not None:
            s.open_gap.t1 = now
            if now - s.open_gap.t0 >= GAP_MIN_S:
                s.gaps.append(s.open_gap)
                changed["gap_ended"] = s.open_gap.seconds
            else:
                s.blips += 1
            s.open_gap = None
        return changed

    def gap_open_s(self, now: float) -> float:
        g = self.session.open_gap
        return round(now - g.t0, 1) if g else 0.0

    def strip(self, now: Optional[float] = None, seconds: float = HISTORY_S, step_s: float = 1.0) -> list[str]:
        """One letter per `step_s` for the page's signal strip: the worst grade in each slot
        ('o' ok, 'w' warn, 'b' bad, '.' no data)."""
        now = now or time.time()
        n = int(seconds / step_s)
        rank = {"ok": 0, "warn": 1, "bad": 2}
        worst = [-1] * n
        for t, g in self.history:
            i = n - 1 - int((now - t) / step_s)
            if 0 <= i < n:
                worst[i] = max(worst[i], rank[g])
        return ["." if w < 0 else "owb"[w] for w in worst]

    def status(self, now: Optional[float] = None) -> dict:
        now = now or time.time()
        return {**(self.last or {"grade": "ok", "grade_ko": GRADE_KO["ok"], "reasons": [], "quality": None}),
                "session": self.session.summary(now), "gap_open_s": self.gap_open_s(now),
                "paused": self.paused_since is not None, "strip": "".join(self.strip(now))}
