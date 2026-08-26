"""In-memory ring buffers + on-disk session recorder.

Recording format (lossless, append-only, trivially re-parsed):
    data/sessions/<session_id>/
        csi_raw.bin      records: <f8 hub_time><u16 len><bytes datagram>   (length-prefixed)
        radar.jsonl      one JSON per radar frame with hub_time
        stats.jsonl      node stats
        labels.jsonl     written by ml/label/pose_labeler.py (camera labels)
        meta.json        session metadata
"""
from __future__ import annotations

import json
import logging
import struct
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

log = logging.getLogger(__name__)
from typing import Optional

import numpy as np

from . import config as C
from . import protocol as P
from .config import DATA_DIR

REC = struct.Struct("<dH")  # hub_time(f8), datagram length(u16)


@dataclass
class LinkBuffer:
    """Ring of CSI amplitude vectors for one directional link."""
    link: str
    maxlen: int = 1500                      # 100 Hz * 15 s
    times: deque = field(default_factory=lambda: deque(maxlen=1500))
    amps: deque = field(default_factory=lambda: deque(maxlen=1500))
    rssi: deque = field(default_factory=lambda: deque(maxlen=1500))
    n_bins: int = 0
    last_header: Optional[P.Header] = None
    count: int = 0
    bad_frames: int = 0                     # NaN or all-zero amplitude vectors (a broken radio, not a quiet room)

    def push(self, t: float, h: P.Header, amp: np.ndarray) -> None:
        if self.n_bins and amp.size != self.n_bins:
            # PHY format changed (HT<->HE); restart the ring rather than mix shapes.
            self.times.clear(); self.amps.clear(); self.rssi.clear()
        self.n_bins = amp.size
        if amp.size == 0 or not np.isfinite(amp).all() or not amp.any():
            self.bad_frames += 1
        self.times.append(t); self.amps.append(amp); self.rssi.append(h.rssi)
        self.last_header = h; self.count += 1

    def window(self, seconds: float, now: Optional[float] = None) -> tuple[np.ndarray, np.ndarray]:
        """(times[T], amps[T, S]) for the last `seconds`."""
        if not self.times:
            return np.empty(0), np.empty((0, 0), dtype=np.float32)
        now = now if now is not None else self.times[-1]
        t0 = now - seconds
        ts = np.fromiter(self.times, dtype=np.float64)
        k = int(np.searchsorted(ts, t0))
        if k >= len(ts):
            return np.empty(0), np.empty((0, self.n_bins), dtype=np.float32)
        amps = np.stack(list(self.amps)[k:]) if len(self.amps) > k else np.empty((0, self.n_bins), dtype=np.float32)
        return ts[k:], amps

    def rate_hz(self, seconds: float = 2.0) -> float:
        ts, _ = self.window(seconds)
        return float(len(ts) / seconds) if len(ts) else 0.0


@dataclass
class NodeState:
    node_id: int
    last_seen: float = 0.0
    radar: Optional[P.Radar] = None
    radar_time: float = 0.0
    stats: Optional[P.Stats] = None
    stats_time: float = 0.0
    addr: Optional[tuple] = None
    radar_hist: deque = field(default_factory=lambda: deque(maxlen=600))   # (t, Radar) ~60 s at 10 Hz
    name: str = ""
    vital: Optional[P.Vital] = None          # v0.5 respiration / cadence report
    vital_time: float = 0.0
    addr_warned: Optional[tuple] = None       # peer we already complained about for this id
    csi_seq: Optional[int] = None             # last CSI header.seq (per-node u16 counter, wraps)
    csi_recv: int = 0                         # CSI datagrams received from this node
    csi_lost: int = 0                         # gaps in the CSI seq counter (datagrams that never arrived)


class Store:
    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.links: dict[str, LinkBuffer] = {}
        self.nodes: dict[int, NodeState] = {}
        self.events: deque = deque(maxlen=2000)          # inference events
        self.state_hist: deque = deque(maxlen=20000)     # (t, state dict) every hop
        self.datagrams = 0
        self.bytes = 0
        self.started = time.time()
        # recording
        self._rec_lock = threading.Lock()
        self._rec_file = None
        self._rec_radar = None
        self._rec_stats = None
        self.session_id: Optional[str] = None
        self.session_dir: Optional[Path] = None
        self.ignored = 0
        self.self_links = 0
        self.id_conflicts = 0                      # datagrams dropped by GS_IGNORE_MACS
        self.session_meta: dict = {}
        self._rec_vitals = None
        self._rec_snap = None
        self.on_vital = None                  # callback(t, node_id, Vital) set by the hub
        self.hub_snapshot: Optional[dict] = None   # v0.7: the ESP hub's own 1 Hz summary of every node
        self.hub_snapshot_time = 0.0
        self.hub_snapshots = 0
        self.last_csi_t = 0.0                  # when the last raw CSI datagram arrived (stream watchdog)

    # ------------------------------------------------------------------ ingest
    def ingest(self, data: bytes, addr: tuple, t: Optional[float] = None) -> Optional[P.Header]:
        t = t if t is not None else time.time()
        h = P.parse_header(data)
        if h is None:
            return None
        if C.IGNORE_MACS and h.src_mac.lower() in C.IGNORE_MACS:
            self.ignored += 1                      # foreign board claiming one of our node ids
            return None
        payload = data[P.HEADER.size:P.HEADER.size + h.payload_len]
        with self.lock:
            self.datagrams += 1; self.bytes += len(data)
            node = self.nodes.get(h.node_id)
            if node is None:
                node = self.nodes[h.node_id] = NodeState(h.node_id)
            # One node id must come from one board.  If the same id starts arriving from a
            # second peer (a simulator left running beside real boards, or two boards that ended
            # up with the same id), their frames interleave into one link table and produce
            # impossible pairs.  Say so once instead of silently mixing them.
            if node.addr is not None and addr is not None and node.addr != addr:
                if getattr(node, "addr_warned", None) != addr:
                    node.addr_warned = addr
                    self.id_conflicts += 1
                    log.warning("node %d is being fed from two sources (%s and %s); "
                                "stop one of them or the links will be mixed",
                                h.node_id, node.addr[0], addr[0])
            node.last_seen = t; node.addr = addr
            if h.type == P.TYPE_CSI:
                # A node cannot hear its own transmission, so src == receiver is never real
                # data.  Drop it rather than let it widen the link table and the feature vector.
                if (h.flags & P.FLAG_SRC_IS_NODE) and h.src_node_id == h.node_id:
                    self.self_links += 1
                    return None
                # the node numbers its CSI datagrams; a jump in the counter is a datagram lost on
                # the way here (Wi-Fi, UDP).  A jump of many hundreds is a node reboot, not loss.
                if node.csi_seq is not None:
                    gap = (h.seq - node.csi_seq - 1) & 0xFFFF
                    if 0 < gap < 1000:
                        node.csi_lost += gap
                node.csi_seq = h.seq; node.csi_recv += 1
                amp = np.abs(P.csi_complex(payload, bool(h.flags & P.FLAG_FIRST_WORD_INVALID)))
                lb = self.links.get(h.link)
                if lb is None:
                    lb = self.links[h.link] = LinkBuffer(h.link)
                lb.push(t, h, amp)
                self.last_csi_t = t
            elif h.type == P.TYPE_RADAR:
                r = P.parse_radar(payload)
                if r is not None:
                    node.radar = r; node.radar_time = t
                    node.radar_hist.append((t, r))
            elif h.type == P.TYPE_STATS:
                st = P.parse_stats(payload)
                if st is not None:
                    node.stats = st; node.stats_time = t
            elif h.type == P.TYPE_SNAPSHOT:
                snap = P.parse_snapshot(payload)
                if snap is not None:
                    snap["t"] = t; snap["hub_node"] = h.node_id; snap["hub_addr"] = addr[0] if addr else None
                    self.hub_snapshot = snap; self.hub_snapshot_time = t; self.hub_snapshots += 1
            elif h.type == P.TYPE_VITAL:
                v = P.parse_vital(payload)
                if v is not None:
                    node.vital = v; node.vital_time = t
                    if self.on_vital:
                        try:
                            self.on_vital(t, h.node_id, v)
                        except Exception:  # noqa: BLE001
                            pass
        self._record(t, data, h, payload)
        return h

    # --------------------------------------------------------------- recording
    def start_session(self, name: str = "", meta: Optional[dict] = None) -> str:
        with self._rec_lock:
            if self._rec_file:
                return self.session_id  # already recording
            sid = time.strftime("%Y%m%d-%H%M%S") + (f"-{name}" if name else "")
            d = DATA_DIR / "sessions" / sid
            d.mkdir(parents=True, exist_ok=True)
            self._rec_file = open(d / "csi_raw.bin", "ab", buffering=1 << 16)
            self._rec_radar = open(d / "radar.jsonl", "a", buffering=1 << 14)
            self._rec_stats = open(d / "stats.jsonl", "a", buffering=1 << 12)
            self._rec_vitals = open(d / "vitals.jsonl", "a", buffering=1 << 12)
            self._rec_snap = open(d / "snapshots.jsonl", "a", buffering=1 << 12)
            self.session_id, self.session_dir = sid, d
            self.session_meta = {"session_id": sid, "name": name, "started": time.time(),
                                 "started_iso": time.strftime("%Y-%m-%dT%H:%M:%S"), **(meta or {})}
            (d / "meta.json").write_text(json.dumps(self.session_meta, ensure_ascii=False, indent=2), encoding="utf-8")
            return sid

    def stop_session(self) -> Optional[dict]:
        with self._rec_lock:
            if not self._rec_file:
                return None
            for f in (self._rec_file, self._rec_radar, self._rec_stats, self._rec_vitals, self._rec_snap):
                try:
                    f.close()
                except Exception:
                    pass
            self._rec_file = self._rec_radar = self._rec_stats = self._rec_vitals = self._rec_snap = None
            meta = dict(self.session_meta)
            meta["stopped"] = time.time()
            meta["duration_s"] = round(meta["stopped"] - meta["started"], 1)
            (self.session_dir / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
            self.session_id = None; self.session_dir = None
            return meta

    @property
    def recording(self) -> bool:
        return self._rec_file is not None

    def _record(self, t: float, data: bytes, h: P.Header, payload: bytes) -> None:
        if not self._rec_file:
            return
        with self._rec_lock:
            if not self._rec_file:
                return
            if h.type == P.TYPE_CSI:
                self._rec_file.write(REC.pack(t, len(data))); self._rec_file.write(data)
            elif h.type == P.TYPE_RADAR:
                rr = P.parse_radar(payload)
                if rr is not None:
                    r = rr.as_dict(); r["t"] = t; r["node"] = h.node_id
                    self._rec_radar.write(json.dumps(r, separators=(",", ":")) + "\n")
            elif h.type == P.TYPE_STATS:
                ss = P.parse_stats(payload)
                if ss is not None:
                    s = ss.as_dict(); s["t"] = t; s["node"] = h.node_id
                    self._rec_stats.write(json.dumps(s, separators=(",", ":")) + "\n")
            elif h.type == P.TYPE_SNAPSHOT and self._rec_snap:
                snap = P.parse_snapshot(payload)
                if snap is not None:
                    snap["t"] = t
                    self._rec_snap.write(json.dumps(snap, separators=(",", ":")) + "\n")
            elif h.type == P.TYPE_VITAL and self._rec_vitals:
                v = P.parse_vital(payload)
                if v is not None:
                    d = v.as_dict(); d["t"] = t
                    self._rec_vitals.write(json.dumps(d, separators=(",", ":")) + "\n")

    # ----------------------------------------------------------------- queries
    def alive_links(self, now: Optional[float] = None, max_age: float = 2.0) -> int:
        """Links that delivered CSI within max_age (what the engine will actually use this hop).
        len(self.links) also counts links that died minutes ago, which is how the collection
        page kept saying "링크 12" through a dead stream."""
        now = now if now is not None else time.time()
        with self.lock:
            return sum(1 for lb in self.links.values() if lb.times and now - lb.times[-1] <= max_age)

    def alive_radars(self, now: Optional[float] = None, max_age: float = 3.0) -> int:
        now = now if now is not None else time.time()
        with self.lock:
            return sum(1 for n in self.nodes.values() if n.radar and now - n.radar_time <= max_age)

    def csi_rate_hz(self, seconds: float = 2.0) -> float:
        with self.lock:
            return float(sum(lb.rate_hz(seconds) for lb in self.links.values()))

    def signal_report(self, now: Optional[float] = None, max_age: float = 2.0) -> dict:
        """What the signal monitor needs each hop: live links with their rate, the nodes with
        their CSI loss counters, and how many boards are online at all."""
        now = now if now is not None else time.time()
        with self.lock:
            links = {}
            for k, lb in self.links.items():
                if not lb.times or now - lb.times[-1] > max_age:
                    continue
                links[k] = {"rate_hz": lb.rate_hz(2.0), "rssi": lb.rssi[-1] if lb.rssi else None,
                            "bad_frames": lb.bad_frames, "age_s": now - lb.times[-1]}
            nodes = {nid: {"online": now - n.last_seen < 5.0, "csi_recv": n.csi_recv, "csi_lost": n.csi_lost,
                           "radar_alive": bool(n.radar) and now - n.radar_time <= 3.0}
                     for nid, n in self.nodes.items()}
            return {"links": links, "nodes": nodes,
                    "nodes_online": sum(1 for n in nodes.values() if n["online"]),
                    "radars_alive": sum(1 for n in nodes.values() if n["radar_alive"]),
                    "last_csi_age_s": (now - self.last_csi_t) if self.last_csi_t else None}

    def snapshot(self) -> dict:
        now = time.time()
        with self.lock:
            links = {}
            for k, lb in self.links.items():
                links[k] = {"bins": lb.n_bins, "rate_hz": round(lb.rate_hz(), 1), "count": lb.count,
                            "rssi": lb.rssi[-1] if lb.rssi else None,
                            "age_s": round(now - lb.times[-1], 2) if lb.times else None,
                            "fmt": P.BB_FORMAT_NAMES.get(lb.last_header.bb_format, "?") if lb.last_header else "?"}
            nodes = {}
            for nid, n in self.nodes.items():
                nodes[nid] = {"node_id": nid, "name": n.name or f"node-{nid}", "age_s": round(now - n.last_seen, 2),
                              "online": (now - n.last_seen) < 5.0,
                              "addr": f"{n.addr[0]}:{n.addr[1]}" if n.addr else None,
                              "radar": n.radar.as_dict() if n.radar else None,
                              "radar_age_s": round(now - n.radar_time, 2) if n.radar else None,
                              "stats": n.stats.as_dict() if n.stats else None,
                              "vital": n.vital.as_dict() if n.vital else None,
                              "vital_age_s": round(now - n.vital_time, 2) if n.vital else None}
            return {"t": now, "uptime_s": round(now - self.started, 1), "datagrams": self.datagrams,
                    "bytes": self.bytes, "links": links, "nodes": nodes,
                    "recording": self.recording, "session_id": self.session_id}


# ------------------------------------------------------------------ readers
def iter_session_csi(session_dir: Path):
    """Yield (hub_time, Header, payload_bytes) from csi_raw.bin."""
    p = Path(session_dir) / "csi_raw.bin"
    with open(p, "rb") as f:
        while True:
            rec = f.read(REC.size)
            if len(rec) < REC.size:
                return
            t, n = REC.unpack(rec)
            data = f.read(n)
            if len(data) < n:
                return
            h = P.parse_header(data)
            if h is None:
                continue
            yield t, h, data[P.HEADER.size:P.HEADER.size + h.payload_len]


def load_jsonl(path: Path) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    with open(p, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return out
