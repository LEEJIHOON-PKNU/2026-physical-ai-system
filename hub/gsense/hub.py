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
from .collect import Collector, canon_label

QUICK_WAIT_S = 4.0        # how long a quick capture waits for the raw stream after asking the hub to record
QUICK_IDLE_STOP_S = 20.0  # a session opened by quick capture closes itself this long after the last clip
CLIENT_IDLE_STOP_S = 120.0  # any browser-started session closes when its page has been silent this long
STREAM_RETRY_S = 5.0      # while recording with no data, re-send the record command this often
QUICK_MIN_S, QUICK_MAX_S = 2.0, 60.0   # clip length bounds for quick capture
SESSION_WAIT_S = 8.0      # how long a page-started session waits for the first CSI link before giving up
PAUSE_AFTER_S = 2.0       # a protocol pauses once the signal has been gone this long (blips do not pause)
from .collector import local_ip, start_beacon, start_udp
from .cloud import CloudLink
from .db import DB
from .inference import Engine, RoomState
from .mqtt_bridge import Bridge
from .progress import report as progress_report
from .signal_health import SignalMonitor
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
        self.signal = SignalMonitor(self.store, C.HOP_S)
        self.collector.signal = self.signal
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
        self._last_record_cmd = 0.0
        self._stream_warned = False
        self._camera_warned = False
        self._quick_last_t1 = 0.0
        self._quick_lock = threading.Lock()
        # 라우터를 통해 케어 사이트로 상태를 올린다 (GS_CLOUD_URL / GS_CLOUD_KEY).
        self.cloud = CloudLink(fw="lab")
        self.events_path = Path(C.DATA_DIR) / "events.jsonl"
        self.events_path.parent.mkdir(parents=True, exist_ok=True)
        self._load_events()

    # ---------------------------------------------------------------- lifecycle
    async def start(self) -> None:
        closed = self.db.close_open_sessions()
        if closed:
            print(f"[hub] closed {len(closed)} session(s) left open by an earlier run: {', '.join(closed[:3])}{' …' if len(closed) > 3 else ''}")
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
        if self.cloud.enabled and severity in ("warning", "critical"):
            self.cloud.push_event(kind, severity, message, self.last_state.state, self._nodes_online())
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

    def _nodes_online(self) -> int:
        return sum(1 for n in self.store.nodes.values() if time.time() - n.last_seen < 5)

    def _after_step(self, st: RoomState) -> None:
        self.last_state = st
        self.cloud.push_state(st.state, self._nodes_online(), float(st.extras.get("still_s", 0) or 0))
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
        if self.store.recording:
            self._watch_signal(now, d)
            self._watch_stream(now, st)
            self._watch_idle(now)
        else:
            self.collector.hop_quality = 1.0
            if int(now * 2) % 2 == 0:                     # idle: a 1 Hz look at the boards is enough for the page
                self.signal.check(now, recording=False)
            if self.store.hub_snapshot and self.store.hub_snapshot.get("raw_streaming") and now - self.store.hub_snapshot_time < 3 \
                    and now - self._last_record_cmd > STREAM_RETRY_S:
                # the ESP hub remembers "stream" across its reboots; if it is still streaming to us
                # after we stopped (or after our own restart) tell it to stop -- raw CSI outside a
                # session is dropped anyway and only loads the Wi-Fi
                self._last_record_cmd = now
                self._hub_record(False)
        # per-hop window -> DB while a session is open (labels fused by the collector)
        if self.store.session_id and self.engine.last_x is not None:
            try:
                self.collector.on_hop(now, self.engine.last_x, self.engine.last_names, st.n_links, st.n_radars, d)
            except Exception as e:  # noqa: BLE001
                print(f"[hub] db write error: {e}")
        if self.bridge and int(now * 2) % 2 == 0:
            self.bridge.publish_state(d)
        self._broadcast({"type": "state", "state": d})

    # ---------------------------------------------------------------- collection guards
    def _watch_signal(self, now: float, d: dict) -> None:
        """Grade this hop's signal, tally it for the session, pause/resume the protocol across
        real gaps and say what happened -- so a dropout mid-protocol costs seconds, not the step."""
        c = self.collector
        health = self.signal.check(now, recording=True, camera=c.camera, pose_age_s=c.pose_age_s(now),
                                   session_started=self.store.session_meta.get("started"))
        c.hop_quality = health["quality"]
        d["signal"] = {k: health[k] for k in ("grade", "quality", "links_alive", "links_expected", "loss", "radars_alive", "camera_ok")}
        change = self.signal.note(now, health)
        if "gap_started" in change:
            self._emit("signal_gap", "warning", "CSI 신호가 끊겼습니다. 허브에 녹화 시작을 다시 요청합니다 (보드 전원·허브 Wi-Fi 확인)"
                       + (" · 프로토콜은 멈추고 기다립니다" if c.protocol is not None else ""), t0=change["gap_started"])
        if "gap_ended" in change:
            self._emit("signal_ok", "info", f"CSI 신호가 {change['gap_ended']:.0f}초 만에 돌아왔습니다", gap_s=change["gap_ended"])
        # protocol pause: only for a sustained gap, and only while a protocol is running
        p = c.protocol
        if p is not None:
            gap_s = self.signal.gap_open_s(now)
            if health["grade"] == "bad" and gap_s >= PAUSE_AFTER_S:
                if p.pause_since is None:
                    p.pause(now); self.signal.paused_since = now
            elif p.pause_since is not None and health["grade"] != "bad":
                p.resume(now); self.signal.paused_since = None
        # camera promised but silent: say it once per outage
        if c.camera:
            if health.get("camera_ok") is False and not health.get("warming") and not self._camera_warned:
                self._camera_warned = True
                self._emit("camera_stale", "warning", "카메라 포즈가 들어오지 않습니다. 폰 화면을 켜 두고 수집 페이지를 앞에 두세요")
            elif health.get("camera_ok") and self._camera_warned:
                self._camera_warned = False
                self._emit("camera_ok", "info", "카메라 포즈 수신 재개")

    def _watch_stream(self, now: float, st: RoomState) -> None:
        """Recording but nothing arrives: 21 sessions (374 windows) were stored that way, all
        zeros, labelled fall/still.  Ask the ESP hub again instead of storing silence.  The
        saying-so is `_watch_signal`'s job (signal_gap / signal_ok), so one outage is one pair
        of events, not two."""
        silent = st.n_links == 0 and now - self.store.last_csi_t > 3.0 and now - self.store.session_meta.get("started", now) > 3.0
        if silent:
            if now - self._last_record_cmd >= STREAM_RETRY_S:
                self._last_record_cmd = now
                self._stream_warned = True
                self._hub_record(True)
                if self.bridge:
                    self.bridge.command_all({"record": True, "lab": self.advertise, "source": "lab"})
        elif self._stream_warned and st.n_links:
            self._stream_warned = False

    def _watch_idle(self, now: float) -> None:
        """Sessions nobody is looking at do not stay open: a quick-capture session closes 20 s after
        its last clip, a browser-started session 2 min after the page went silent (two sessions in
        the first dataset never got their stop button and one collected 2301 unlabelled windows)."""
        meta = self.store.session_meta
        c = self.collector
        if c.quick:
            return
        if meta.get("quick"):
            if self._quick_last_t1 and now - self._quick_last_t1 > QUICK_IDLE_STOP_S:
                self._auto_stop("빠른 캡처 뒤 20초 동안 다음 캡처가 없어 세션을 닫았습니다")
            return
        if meta.get("device") and c.last_client_t and now - c.last_client_t > CLIENT_IDLE_STOP_S \
                and not (c.protocol and c.protocol_status(now).get("running")):
            self._auto_stop("수집 페이지가 2분 동안 응답이 없어 세션을 닫았습니다")

    def _auto_stop(self, why: str) -> None:
        sid = self.store.session_id
        self._emit("session_auto_stop", "info", why, session_id=sid)
        self.set_recording(False)

    def quick_capture(self, label: str, seconds: float = 8.0, name: str = "", meta: Optional[dict] = None,
                      wait_s: float = QUICK_WAIT_S) -> dict:
        """One labelled clip with the raw stream verified alive.  Opens a session if none is open
        (and reuses it for the next clips, so only the first pays the link warm-up), waits for CSI
        links, applies the label, closes it after `seconds`.  Refuses instead of storing silence."""
        lab = canon_label(label)
        if not lab:
            return {"ok": False, "error": f"unknown label {label!r}"}
        seconds = float(min(QUICK_MAX_S, max(QUICK_MIN_S, seconds)))
        with self._quick_lock:
            if self.collector.quick:
                return {"ok": False, "error": "이미 캡처 중입니다", "quick": self.collector.quick}
            started_here = not self.store.recording
            if started_here:
                self.collector.dead_hops = 0
                self.set_recording(True, name or "quick", {**(meta or {}), "quick": True})
            deadline = time.time() + wait_s
            while time.time() < deadline and self.store.alive_links() == 0:
                time.sleep(0.2)
            links = self.store.alive_links()
            if links == 0 and self.store.alive_radars() == 0:
                if started_here:
                    self._discard_session(self.store.session_id)
                return {"ok": False, "links": 0, "radars": 0,
                        "error": "노드에서 데이터가 오지 않아 캡처하지 않았습니다. 보드 전원, 허브 Wi-Fi, 노트북 방화벽(UDP 5005)을 확인하세요"}
            t0 = time.time()
            self.add_label(t0, lab, "manual")
            self.collector.quick = {"label": lab, "t0": t0, "t1": t0 + seconds, "started_here": started_here}
            threading.Timer(seconds, self._quick_close, args=(t0 + seconds,)).start()
            return {"ok": True, "session_id": self.store.session_id, "label": lab, "t0": t0, "t1": t0 + seconds,
                    "links": links, "radars": self.store.alive_radars(), "started_here": started_here}

    def start_collection(self, name: str = "", meta: Optional[dict] = None, protocol: str = "",
                         wait_s: float = SESSION_WAIT_S) -> dict:
        """A page-started session: open it, wait until the nodes really stream, only then start the
        protocol clock.  With no data at all the session is discarded and the page told why, the
        same way quick capture refuses -- a 6-minute protocol run against silence teaches nothing."""
        meta = dict(meta or {})
        with self._quick_lock:
            if self.store.recording:
                return {"ok": False, "error": "이미 녹화 중입니다", "session_id": self.store.session_id}
            self.collector.manual.clear()
            self.collector.camera = bool(meta.get("camera"))
            self.set_recording(True, name, meta)
            deadline = time.time() + wait_s
            while time.time() < deadline and self.store.alive_links() == 0:
                time.sleep(0.2)
            links = self.store.alive_links(); radars = self.store.alive_radars()
            if links == 0 and radars == 0:
                self._discard_session(self.store.session_id)
                return {"ok": False, "links": 0, "radars": 0,
                        "error": f"{wait_s:.0f}초를 기다려도 노드에서 데이터가 오지 않아 시작하지 않았습니다. 보드 전원, 허브 Wi-Fi, 노트북 방화벽(UDP 5005)을 확인하세요"}
            out = {"ok": True, "session_id": self.store.session_id, "links": links, "radars": radars, "camera": self.collector.camera}
            if protocol:
                try:
                    out["protocol"] = self.collector.start_protocol(protocol)
                except KeyError:
                    out["protocol"] = {"running": False, "error": f"unknown protocol {protocol!r}"}
            if links == 0:
                out["warning"] = "레이더만 들어오고 CSI 링크는 아직 없습니다. 몇 초 더 기다리면 링크가 잡히는지 보세요"
            return out

    def _quick_close(self, t1: float) -> None:
        with self._quick_lock:
            q = self.collector.quick
            self.collector.quick = None
            if q is None or not self.store.recording:
                return
            self.add_label(t1, "", "manual")     # walking back to the phone stays unlabelled
            self._quick_last_t1 = t1

    def _discard_session(self, sid: Optional[str]) -> None:
        """A session that never received data: nothing to keep."""
        self.set_recording(False, _quiet=True)
        if not sid:
            return
        try:
            self.db.delete_session(sid)
            d = Path(C.DATA_DIR) / "sessions" / sid
            if d.is_dir():
                import shutil
                shutil.rmtree(d, ignore_errors=True)
        except Exception as e:  # noqa: BLE001
            print(f"[hub] discard {sid} failed: {e}")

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

    def set_recording(self, on: bool, name: str = "", meta: Optional[dict] = None, _quiet: bool = False):
        """Start/stop a session (files + DB) AND tell every node to stream raw CSI to this lab station."""
        if on:
            if self.store.recording:
                return self.store.session_id
            sid = self.store.start_session(name, meta)
            self.db.start_session(sid, name, self.store.session_meta, str(self.store.session_dir))
            self.collector.dead_hops = 0
            self.collector.quick = None
            self.collector.camera = bool(meta and meta.get("camera")) if meta is not None else self.collector.camera
            self.signal.reset()
            self._quick_last_t1 = 0.0
            self._stream_warned = False
            self._camera_warned = False
            self._last_record_cmd = time.time()
            if self.bridge:
                self.bridge.command_all({"record": True, "lab": self.advertise, "source": "lab"})
            self._hub_record(True)
            self._broadcast({"type": "session", "recording": True, "session_id": sid})
            return sid
        sid = self.store.session_id
        sdir = self.store.session_dir
        if self.collector.protocol is not None:
            self.collector.protocol.resume(time.time())
        meta_out = self.store.stop_session()
        self.collector.quick = None
        if meta_out and sid:
            meta_out["signal"] = self.signal.session.summary(meta_out.get("stopped"))
            meta_out["dead_hops"] = self.collector.dead_hops
            try:
                if sdir:
                    (sdir / "meta.json").write_text(json.dumps(meta_out, ensure_ascii=False, indent=2))
            except OSError:
                pass
            self.db.stop_session(sid, meta_out)
            try:
                row = next((r for r in self.db.sessions() if r["session_id"] == sid), None)
                # the team log gets real sessions, not every 8 s clip (the first day posted ~200 of them)
                if row and not _quiet and row["duration_s"] >= 60:
                    dist = ", ".join(f"{k} {v}" for k, v in sorted(row["label_dist"].items()))
                    sig = meta_out.get("signal") or {}
                    good = row["labelled_windows"] >= 60 and len(row["label_dist"]) >= 2 and not sig.get("gaps")
                    # 라벨이 0 이면 "적다"가 아니라 아예 못 쓰는 세션이다. 그 말을 그대로 한다.
                    # 2026-08-26 에 이 문구가 뭉뚱그려져 있어서, 6번 연속 헛수집한 것을
                    # 아무도 알아채지 못했다.
                    if row["labelled_windows"] == 0:
                        tail = (" 라벨이 하나도 없어 학습에 쓸 수 없는 세션입니다. 다음에는 카메라를 켜거나,"
                                " 프로토콜을 고르거나, 라벨 버튼을 누른 뒤에 녹화하세요")
                    elif not good:
                        tail = " 라벨이 적거나 한 종류뿐이거나 신호가 끊겼습니다(카메라/프로토콜/보드 확인)"
                    else:
                        tail = ""
                    progress_report("수집 세션 종료", "ok" if good else "warn",
                                    f"{sid}: {round(row['duration_s']/60)}분, 창 {row['counts']['windows']}개 중 라벨 {row['labelled_windows']}개, 포즈 {row['counts']['pose_frames']}, 노드 vital {row['counts']['vitals']} · 라벨 분포: {dist or '없음'}"
                                    + f" · 신호 끊김 {sig.get('gaps', 0)}회 {sig.get('gap_s', 0)}초"
                                    + tail)
            except Exception:  # noqa: BLE001
                pass
        self.collector.stop_protocol()
        self.signal.check(time.time(), recording=False)     # the page's idle verdict, not the closed session's last hop
        if self.bridge:
            self.bridge.command_all({"record": False, "source": "lab"})
        self._hub_record(False)
        self._broadcast({"type": "session", "recording": False, "session_id": None})
        return meta_out

    def add_label(self, t: float, label: str, source: str, extra: Optional[dict] = None) -> dict:
        if source in ("manual", "button", "protocol"):
            lab = canon_label(label)
            if lab is None:
                raise ValueError(f"unknown label {label!r}")
            label = lab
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
