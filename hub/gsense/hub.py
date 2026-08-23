"""Hub orchestrator: owns Store, Engine, Bridge, DB, Collector and the event log;
runs the inference loop and exposes the query API used by the REST layer."""
from __future__ import annotations

import asyncio
import threading
import json
import time
import uuid
from collections import deque
from pathlib import Path
from typing import Optional

from . import config as C
from .collect import Collector
from .collector import local_ip, start_beacon, start_udp
from .db import DB
from .inference import Engine, RoomState
from .mqtt_bridge import Bridge
from .progress import report as progress_report
from .store import Store


class Hub:
    def __init__(self) -> None:
        self.store = Store()
        self.engine = Engine(self.store, window_s=C.WINDOW_S, model_path=C.MODEL_PATH)
        adv_ip = C.HUB_ADVERTISE_IP or local_ip()
        self.advertise = f"{adv_ip}:{C.UDP_PORT}"
        self.lan_ip = adv_ip
        self.bridge = Bridge(self.store, C.MQTT_HOST, C.MQTT_PORT, C.MQTT_BASE, self.advertise) if C.MQTT_ENABLED else None
        self.db = DB(C.DB_PATH)
        self.collector = Collector(self.db, self.store, C.WINDOW_S)
        self.store.on_vital = self._on_vital
        self.events: deque = deque(maxlen=5000)
        self.state_hist: deque = deque(maxlen=86400 // max(1, int(C.HOP_S)) * 2)   # ~1 day at 0.5 s
        self.subscribers: set[asyncio.Queue] = set()
        self.last_state: RoomState = RoomState()
        self._prev_state = "absent"
        self._still_since: float = 0.0
        self._long_still_fired = False
        self._udp = None
        self._task: Optional[asyncio.Task] = None
        self.events_path = Path(C.DATA_DIR) / "events.jsonl"
        self.events_path.parent.mkdir(parents=True, exist_ok=True)
        self._load_events()

    # ---------------------------------------------------------------- lifecycle
    async def start(self) -> None:
        self._udp = await start_udp(self.store, C.UDP_HOST, C.UDP_PORT)
        if self.bridge:
            self.bridge.on_command = self._on_mqtt_command
            self.bridge.start()
        self._task = asyncio.create_task(self._loop())
        self._beacon = asyncio.create_task(start_beacon(C.UDP_PORT, C.BEACON_PORT, C.BEACON_INTERVAL_S, C.HUB_ADVERTISE_IP)) if C.BEACON_ENABLED else None
        print(f"[hub] advertising {self.advertise}; api on :{C.API_PORT}" + (f" + https :{C.HTTPS_PORT}" if C.HTTPS_PORT else "") + f"; db {C.DB_PATH}")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
        if getattr(self, "_beacon", None):
            self._beacon.cancel()
        if self.bridge:
            self.bridge.stop()
        if self._udp:
            self._udp.close()
        self.set_recording(False)
        self.db.close()

    async def _loop(self) -> None:
        hop = C.HOP_S
        while True:
            t0 = time.time()
            try:
                st = self.engine.step(t0)
                self._after_step(st)
            except Exception as e:  # noqa: BLE001
                print(f"[hub] step error: {e}")
            await asyncio.sleep(max(0.05, hop - (time.time() - t0)))

    # ---------------------------------------------------------------- events
    def _emit(self, kind: str, severity: str, message: str, **data) -> dict:
        ev = {"id": uuid.uuid4().hex[:10], "t": time.time(), "iso": time.strftime("%Y-%m-%dT%H:%M:%S"),
              "kind": kind, "severity": severity, "message": message, "ack": False, **data}
        self.events.append(ev)
        try:
            with open(self.events_path, "a") as f:
                f.write(json.dumps(ev, ensure_ascii=False) + "\n")
        except OSError:
            pass
        try:
            self.db.add_event(self.store.session_id, ev)
        except Exception:  # noqa: BLE001
            pass
        if self.bridge:
            self.bridge.publish_event(ev)
        self._broadcast({"type": "event", "event": ev})
        return ev

    def _load_events(self) -> None:
        if self.events_path.exists():
            cutoff = time.time() - 7 * 86400
            with open(self.events_path) as f:
                for line in f:
                    try:
                        ev = json.loads(line)
                        if ev.get("t", 0) >= cutoff:
                            self.events.append(ev)
                    except json.JSONDecodeError:
                        pass

    def _on_vital(self, t: float, node_id: int, v) -> None:
        sid = self.store.session_id
        if sid:
            self.db.add_vital(sid, t, v.as_dict())
        self._broadcast({"type": "vital", "t": t, "node": node_id, "vital": v.as_dict()})

    def _after_step(self, st: RoomState) -> None:
        self.last_state = st
        d = st.as_dict()
        self.state_hist.append((st.t, st.state, st.activity, st.motion_index))
        if st.state != self._prev_state:
            if st.state == "fall_suspect":
                self._emit("fall_suspect", "critical", "낙상 의심: 급격한 움직임 후 장시간 정지가 감지되었습니다.",
                           radar_distance_cm=st.radar_distance_cm, motion_index=st.motion_index)
            elif self._prev_state == "absent" and st.state != "absent":
                self._emit("presence", "info", "재실 감지", state=st.state)
            elif st.state == "absent":
                self._emit("presence", "info", "부재 전환", state=st.state)
            self._prev_state = st.state
        # long stillness (e.g. > 2 h without motion while present) -> warning
        if st.state == "present_still":
            if not self._still_since:
                self._still_since = st.t; self._long_still_fired = False
            elif st.t - self._still_since > 2 * 3600 and not self._long_still_fired:
                self._emit("long_stillness", "warning", "2시간 이상 움직임이 없습니다.", since=self._still_since)
                self._long_still_fired = True
        else:
            self._still_since = 0.0
        # node offline watchdog
        now = st.t
        with self.store.lock:
            for nid, n in self.store.nodes.items():
                off = now - n.last_seen > 10
                flag = getattr(n, "_offline_flag", False)
                if off and not flag:
                    n._offline_flag = True
                    self._emit("node_offline", "warning", f"노드 {n.name or nid} 오프라인", node_id=nid)
                elif not off and flag:
                    n._offline_flag = False
                    self._emit("node_online", "info", f"노드 {n.name or nid} 복구", node_id=nid)
        # per-hop window -> DB while a session is open (labels fused by the collector)
        if self.store.session_id and self.engine.last_x is not None:
            try:
                self.collector.on_hop(now, self.engine.last_x, self.engine.last_names, st.n_links, st.n_radars, d)
            except Exception as e:  # noqa: BLE001
                print(f"[hub] db write error: {e}")
        if self.bridge and int(now * 2) % 2 == 0:
            self.bridge.publish_state(d)
        self._broadcast({"type": "state", "state": d})

    # ---------------------------------------------------------------- websocket fan-out
    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=200)
        self.subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self.subscribers.discard(q)

    def _broadcast(self, msg: dict) -> None:
        dead = []
        for q in self.subscribers:
            try:
                q.put_nowait(msg)
            except asyncio.QueueFull:
                dead.append(q)
        for q in dead:
            self.subscribers.discard(q)

    # ---------------------------------------------------------------- queries (REST + agent + MCP)
    def current_state(self) -> dict:
        d = self.last_state.as_dict()
        d["recording"] = self.store.recording
        d["session_id"] = self.store.session_id
        d["nodes_online"] = sum(1 for n in self.store.nodes.values() if time.time() - n.last_seen < 5)
        return d

    def vitals(self) -> dict:
        now = time.time()
        nodes = []
        with self.store.lock:
            for nid, n in self.store.nodes.items():
                if n.vital:
                    nodes.append({"node_id": nid, **n.vital.as_dict(), "age_s": round(now - n.vital_time, 1)})
        d = self.last_state.as_dict()
        return {"t": now, "room": {**d.get("vitals", {}), "cadence_hz": d.get("cadence_hz", 0), "periodicity": d.get("periodicity", 0),
                                   "still_s": d.get("still_s", 0)}, "nodes": nodes}

    def timeline(self, minutes: int = 60, step_s: int = 60) -> list[dict]:
        now = time.time(); t0 = now - minutes * 60
        buckets: dict[int, dict] = {}
        for (t, state, act, mi) in self.state_hist:
            if t < t0:
                continue
            b = int((t - t0) // step_s)
            d = buckets.setdefault(b, {"t": t0 + b * step_s, "n": 0, "absent": 0, "present_still": 0, "moving": 0,
                                       "fall_suspect": 0, "motion": 0.0})
            d["n"] += 1; d[state] += 1; d["motion"] += mi
        out = []
        for b in sorted(buckets):
            d = buckets[b]; n = max(1, d["n"])
            out.append({"t": d["t"], "iso": time.strftime("%H:%M", time.localtime(d["t"])),
                        "absent": round(d["absent"] / n, 3), "present_still": round(d["present_still"] / n, 3),
                        "moving": round(d["moving"] / n, 3), "fall_suspect": round(d["fall_suspect"] / n, 3),
                        "motion": round(d["motion"] / n, 4), "samples": d["n"]})
        return out

    def events_list(self, minutes: int = 1440, kinds: Optional[list[str]] = None, limit: int = 200) -> list[dict]:
        t0 = time.time() - minutes * 60
        out = [e for e in self.events if e["t"] >= t0 and (not kinds or e["kind"] in kinds)]
        return out[-limit:][::-1]

    # alias used by agent tools
    def events(self, minutes: int = 1440, kinds: Optional[list[str]] = None) -> list[dict]:
        return self.events_list(minutes, kinds)

    def ack_event(self, event_id: str, note: str = "") -> dict:
        for e in self.events:
            if e["id"] == event_id:
                e["ack"] = True; e["ack_note"] = note; e["ack_t"] = time.time()
                self._broadcast({"type": "event", "event": e})
                return {"ok": True, "event": e}
        return {"ok": False, "error": "not found"}

    def set_threshold(self, name: str, value: float) -> dict:
        if not hasattr(self.engine.th, name):
            return {"ok": False, "error": f"unknown threshold {name}"}
        setattr(self.engine.th, name, type(getattr(self.engine.th, name))(value))
        return {"ok": True, "thresholds": self.engine.th.__dict__}

    def _on_mqtt_command(self, cmd: dict) -> None:
        if "record" in cmd and cmd.get("source") != "lab":
            if cmd["record"]:
                self.set_recording(True, str(cmd.get("name", "mqtt")))
            else:
                self.set_recording(False)

    def _hub_record(self, on: bool) -> None:
        """v0.7: raw CSI is streamed only while a session records.  The ESP hub's address is known
        from its 1 Hz snapshot, so tell it directly over HTTP (no broker needed)."""
        snap = self.store.hub_snapshot or {}
        addr = snap.get("hub_addr")
        if not addr:
            return
        def _go():
            try:
                import httpx
                if on:
                    httpx.post(f"http://{addr}/api/record/start", json={"lab": self.advertise, "name": "lab"}, timeout=8)
                else:
                    httpx.post(f"http://{addr}/api/record/stop", json={}, timeout=8)
            except Exception as e:  # noqa: BLE001
                print(f"[hub] esp hub record {'start' if on else 'stop'} failed: {e}")
        threading.Thread(target=_go, daemon=True).start()

    def set_recording(self, on: bool, name: str = "", meta: Optional[dict] = None):
        """Start/stop a session (files + DB) AND tell every node to stream raw CSI to this lab station."""
        if on:
            if self.store.recording:
                return self.store.session_id
            sid = self.store.start_session(name, meta)
            self.db.start_session(sid, name, self.store.session_meta, str(self.store.session_dir))
            if self.bridge:
                self.bridge.command_all({"record": True, "lab": self.advertise, "source": "lab"})
            self._hub_record(True)
            self._broadcast({"type": "session", "recording": True, "session_id": sid})
            return sid
        sid = self.store.session_id
        meta_out = self.store.stop_session()
        if meta_out and sid:
            self.db.stop_session(sid, meta_out)
            try:
                row = next((r for r in self.db.sessions() if r["session_id"] == sid), None)
                if row:
                    dist = ", ".join(f"{k} {v}" for k, v in sorted(row["label_dist"].items()))
                    good = row["labelled_windows"] >= 60 and len(row["label_dist"]) >= 2
                    progress_report("수집 세션 종료", "ok" if good else "warn",
                                    f"{sid}: {round(row['duration_s']/60)}분, 창 {row['counts']['windows']}개 중 라벨 {row['labelled_windows']}개, 포즈 {row['counts']['pose_frames']}, 노드 vital {row['counts']['vitals']} · 라벨 분포: {dist or '없음'}"
                                    + ("" if good else " — 라벨이 적거나 한 종류뿐입니다(카메라/프로토콜 확인)"))
            except Exception:  # noqa: BLE001
                pass
        self.collector.stop_protocol()
        if self.bridge:
            self.bridge.command_all({"record": False, "source": "lab"})
        self._hub_record(False)
        self._broadcast({"type": "session", "recording": False, "session_id": None})
        return meta_out

    def add_label(self, t: float, label: str, source: str, extra: Optional[dict] = None) -> dict:
        rec = {"t": t, "label": label, "source": source, **(extra or {})}
        sid = self.store.session_id
        if sid and self.store.session_dir:
            with open(self.store.session_dir / "labels.jsonl", "a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            self.db.add_label(sid, t, label, source, extra)
        if source in ("manual", "button"):
            self.collector.add_manual(t, label)
        elif extra and extra.get("kp17"):
            # YOLO labeller posting keypoints: run it through the shared tracker too
            self.collector.ingest_pose(source, [{"t": t, "kp17": extra["kp17"], "frame_w": extra.get("frame_w", 1), "frame_h": extra.get("frame_h", 1), "n_persons": extra.get("n_persons", 1)}])
        else:
            self.collector.cam_labels.append((t, source, label))
        self._broadcast({"type": "label", "label": rec})
        return rec

    def node_command(self, name_or_id, cmd: dict) -> dict:
        if not self.bridge:
            return {"ok": False, "error": "mqtt disabled"}
        name = name_or_id
        if isinstance(name_or_id, int) or str(name_or_id).isdigit():
            name = self.bridge.node_names.get(int(name_or_id)) or f"node-{name_or_id}"
        self.bridge.command_node(str(name), cmd)
        return {"ok": True, "node": name, "cmd": cmd}
