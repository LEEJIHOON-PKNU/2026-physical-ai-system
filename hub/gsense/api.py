"""FastAPI app: REST + WebSocket for the web dashboard, the iPhone app and the
team's data-collection page (/collect)."""
from __future__ import annotations

import asyncio
import io
import json
import shutil
import subprocess
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import numpy as np
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse, Response, StreamingResponse
from pydantic import BaseModel

from . import __version__
from . import config as C
from .certs import qr_svg
from .collect import PROTOCOLS
from .hub import Hub
from .store import load_jsonl

hub = Hub()
_agent = None


def get_agent():
    global _agent
    if _agent is None:
        from .agent import CareAgent
        _agent = CareAgent(hub)
    return _agent


@asynccontextmanager
async def lifespan(app: FastAPI):
    await hub.start()
    try:
        yield
    finally:
        await hub.stop()


app = FastAPI(title="GroundingSense Hub", version=__version__, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class RecordReq(BaseModel):
    name: str = ""
    meta: Optional[dict] = None


class LabelReq(BaseModel):
    t: Optional[float] = None
    label: str
    source: str = "manual"
    extra: Optional[dict] = None


class ChatReq(BaseModel):
    session_id: str = "default"
    text: str


class ThresholdReq(BaseModel):
    name: str
    value: float


class NodeCmdReq(BaseModel):
    cmd: dict


class PoseReq(BaseModel):
    source: str = "phone"
    frames: list[dict]


class ProtocolReq(BaseModel):
    name: str


class QuickReq(BaseModel):
    label: str
    seconds: float = 8.0
    name: str = ""
    meta: Optional[dict] = None


class RelabelReq(BaseModel):
    t0: float
    t1: float
    label: str


class NotesReq(BaseModel):
    notes: str


class TrainReq(BaseModel):
    sessions: Optional[list[str]] = None
    model: str = "rf-lite"      # any ml/gsense_ml/zoo.py name, or "auto" (races the shortlist by leave-one-person-out F1)
    export_firmware: bool = True


@app.get("/api/health")
def health():
    return {"ok": True, "kind": "lab-station", "version": __version__, "advertise": hub.advertise, "t": time.time(),
            "mqtt": hub.bridge.snapshot() if hub.bridge else None, "https_port": C.HTTPS_PORT, "lan_ip": hub.lan_ip,
            "db": hub.db.stats()}


@app.get("/api/state")
def state():
    return hub.current_state()


@app.get("/api/nodes")
def nodes():
    snap = hub.store.snapshot()
    if hub.bridge:
        snap["mqtt"] = hub.bridge.snapshot()
    return snap


@app.get("/api/hub_snapshot")
def hub_snapshot():
    """v0.7: the ESP hub's own 1 Hz summary (fused state + every node), as received over UDP type 5."""
    snap = hub.store.hub_snapshot
    age = round(time.time() - hub.store.hub_snapshot_time, 1) if snap else None
    return {"ok": snap is not None, "age_s": age, "received": hub.store.hub_snapshots, "snapshot": snap}


@app.get("/api/links")
def links():
    return hub.store.snapshot()["links"]


@app.get("/api/vitals")
def vitals():
    return hub.vitals()


@app.get("/api/timeline")
def timeline(minutes: int = 60, step_s: int = 60):
    return hub.timeline(minutes, step_s)


@app.get("/api/events")
def events(minutes: int = 1440, kinds: Optional[str] = None, limit: int = 200):
    ks = [k for k in kinds.split(",") if k] if kinds else None
    return hub.events_list(minutes, ks, limit)


@app.post("/api/events/{event_id}/ack")
def ack(event_id: str, note: str = ""):
    return hub.ack_event(event_id, note)


@app.get("/api/csi/latest")
def csi_latest(link: Optional[str] = None, seconds: float = 2.0, max_bins: int = 64):
    """Downsampled amplitude matrix for the dashboard waterfall."""
    with hub.store.lock:
        keys = [link] if link else list(hub.store.links.keys())
        out = {}
        for k in keys:
            lb = hub.store.links.get(k)
            if not lb:
                continue
            ts, amps = lb.window(seconds)
            if len(ts) == 0:
                continue
            step_b = max(1, amps.shape[1] // max_bins)
            a = amps[:, ::step_b]
            out[k] = {"t0": float(ts[0]), "t1": float(ts[-1]), "bins": int(a.shape[1]), "frames": int(a.shape[0]),
                      "amps": np.round(a[-60:], 1).tolist()}
        return out


@app.get("/api/thresholds")
def thresholds():
    return hub.engine.th.__dict__


@app.post("/api/thresholds")
def set_threshold(req: ThresholdReq):
    return hub.set_threshold(req.name, req.value)


@app.post("/api/calibrate")
def calibrate(seconds: float = 10.0):
    return hub.engine.calibrate(seconds)


# ------------------------------------------------------------------ recording / labels
@app.post("/api/record/start")
def record_start(req: RecordReq):
    hub.collector.manual.clear()          # a label pressed in the previous session must not leak into this one
    sid = hub.set_recording(True, req.name, req.meta)
    return {"ok": True, "session_id": sid, "dir": str(hub.store.session_dir)}


@app.post("/api/record/stop")
def record_stop():
    meta = hub.set_recording(False)
    return {"ok": meta is not None, "meta": meta}


@app.get("/api/record/status")
def record_status():
    return {"recording": hub.store.recording, "session_id": hub.store.session_id,
            "dir": str(hub.store.session_dir) if hub.store.session_dir else None}


@app.post("/api/labels")
def add_label(req: LabelReq):
    """Append a label (camera labeler, manual button) to the open session; manual labels win for their window."""
    if not hub.store.recording or not hub.store.session_dir:
        raise HTTPException(409, "no session is recording")
    hub.collector.touch()
    try:
        rec = hub.add_label(req.t or time.time(), req.label, req.source, req.extra)
    except ValueError as e:
        raise HTTPException(400, str(e))
    return {"ok": True, "label": rec}


@app.get("/api/sessions")
def sessions():
    db_rows = {s["session_id"]: s for s in hub.db.sessions()}
    root = Path(C.DATA_DIR) / "sessions"
    out = []
    seen = set()
    if root.exists():
        for d in sorted(root.iterdir(), reverse=True):
            meta_p = d / "meta.json"
            try:
                meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {"session_id": d.name}
            except (UnicodeDecodeError, json.JSONDecodeError):
                # 2026-08-24 이전 세션 일부가 CP949로 저장돼 있음 -- 하나가 깨졌다고
                # 목록 전체가 500 나면 안 되니 이름만이라도 보여준다.
                meta = {"session_id": d.name}
            meta["csi_bytes"] = (d / "csi_raw.bin").stat().st_size if (d / "csi_raw.bin").exists() else 0
            meta["labels"] = len(load_jsonl(d / "labels.jsonl"))
            if d.name in db_rows:
                meta.update({k: v for k, v in db_rows[d.name].items() if k in ("counts", "labelled_windows", "label_dist", "notes", "subject", "room", "scenario", "weak_windows", "signal", "meta")})
            seen.add(d.name); out.append(meta)
    for sid, row in db_rows.items():
        if sid not in seen:
            out.append(row)
    return out


@app.get("/api/sessions/{sid}/export.zip")
def export_session(sid: str, raw: int = 1):
    try:
        data = hub.db.export_session_zip(sid, include_raw=bool(raw))
    except Exception as e:  # noqa: BLE001
        raise HTTPException(404, str(e))
    return Response(data, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{sid}.zip"'})


@app.delete("/api/sessions/{sid}")
def delete_session(sid: str):
    if hub.store.session_id == sid:
        raise HTTPException(409, "session is recording")
    hub.db.delete_session(sid)
    # the sessions list is disk directories merged with DB rows (see sessions() below) --
    # without this the row survives as a ghost entry with no counts after "deleting" it.
    d = Path(C.DATA_DIR) / "sessions" / sid
    if d.is_dir() and d.resolve().parent == (Path(C.DATA_DIR) / "sessions").resolve():
        shutil.rmtree(d, ignore_errors=True)
    return {"ok": True}


@app.post("/api/sessions/{sid}/relabel")
def relabel(sid: str, req: RelabelReq):
    n = hub.db.relabel(sid, req.t0, req.t1, req.label)
    return {"ok": True, "windows": n}


@app.post("/api/sessions/{sid}/notes")
def notes(sid: str, req: NotesReq):
    hub.db.set_notes(sid, req.notes)
    return {"ok": True}


# ------------------------------------------------------------------ collection (camera pose, protocols)
@app.post("/api/pose")
def pose(req: PoseReq):
    hub.collector.touch()
    out = hub.collector.ingest_pose(req.source, req.frames)
    st = hub.collector.status()
    return {"ok": True, "n": len(out), "latest": out[-1] if out else None, "current_label": st["current_label"],
            "label_source": st["label_source"], "recording": hub.store.recording, "session_id": hub.store.session_id}


@app.get("/api/collect/status")
def collect_status():
    hub.collector.touch()
    st = hub.collector.status()
    st["recording"] = hub.store.recording
    st["state"] = hub.current_state()
    st["db"] = hub.db.stats()
    st["nodes_online"] = sum(1 for n in hub.store.nodes.values() if time.time() - n.last_seen < 5)
    st["links"] = st["links_alive"]                   # live links only (len(store.links) counted dead ones)
    st["links_seen"] = len(hub.store.links)
    st["self_links_dropped"] = hub.store.self_links
    st["id_conflicts"] = hub.store.id_conflicts
    return st


class StartReq(BaseModel):
    name: str = ""
    meta: dict = {}
    protocol: str = ""
    wait_s: float = 8.0


@app.post("/api/collect/start")
def collect_start(req: StartReq):
    """The page's start button: opens the session, waits until the nodes stream (up to wait_s),
    then starts the protocol clock.  409 + reason when nothing arrives (session discarded)."""
    hub.collector.touch()
    r = hub.start_collection(req.name, req.meta, req.protocol, float(min(30.0, max(1.0, req.wait_s))))
    if not r.get("ok"):
        raise HTTPException(409, r.get("error", "start failed"))
    return r


@app.post("/api/collect/quick")
def collect_quick(req: QuickReq):
    """One labelled clip, stream verified: opens a session if needed, waits for CSI links, labels,
    closes the label after `seconds`; the session closes itself 20 s after the last clip."""
    hub.collector.touch()
    r = hub.quick_capture(req.label, req.seconds, req.name, req.meta)
    if not r.get("ok"):
        raise HTTPException(409 if "links" in r else 400, r.get("error", "quick capture failed"))
    return r


@app.get("/api/collect/protocols")
def protocols():
    return {k: {"title": v["title"], "seconds": sum(s["seconds"] for s in v["steps"]), "steps": v["steps"]} for k, v in PROTOCOLS.items()}


@app.post("/api/collect/protocol/start")
def protocol_start(req: ProtocolReq):
    try:
        return hub.collector.start_protocol(req.name)
    except KeyError:
        raise HTTPException(404, "unknown protocol")


@app.post("/api/collect/protocol/stop")
def protocol_stop():
    hub.collector.stop_protocol()
    return {"ok": True}


@app.get("/api/qr")
def qr():
    ip = hub.lan_ip
    https_url = f"https://{ip}:{C.HTTPS_PORT}/collect" if C.HTTPS_PORT else ""
    http_url = f"http://{ip}:{C.API_PORT}/collect"
    return {"https": https_url, "http": http_url, "svg": qr_svg(https_url or http_url)}


# ------------------------------------------------------------------ database / dataset / training
@app.get("/api/db/stats")
def db_stats():
    return hub.db.stats()


@app.get("/api/db/download")
def db_download():
    hub.db.flush()
    with hub.db.lock:
        hub.db.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    return FileResponse(str(C.DB_PATH), media_type="application/octet-stream", filename="gsense.db")


@app.get("/api/dataset.npz")
def dataset(sessions: Optional[str] = None):
    sl = [s for s in sessions.split(",") if s] if sessions else None
    X, y, names, groups = hub.db.dataset(sl)
    if X.size == 0:
        raise HTTPException(404, "no labelled windows yet")
    buf = io.BytesIO()
    np.savez_compressed(buf, X=X, y=y, feature_names=np.array(names), meta=np.array([json.dumps({"session": g}) for g in groups]))
    return Response(buf.getvalue(), media_type="application/octet-stream", headers={"Content-Disposition": 'attachment; filename="dataset.npz"'})


_train = {"running": False, "log": "", "report": None, "started": 0.0, "finished": 0.0, "cmd": ""}


def _report_path() -> Path:
    """Metrics JSON next to the model the hub actually loads (GS_MODEL): models/latest.pkl -> models/latest_report.json."""
    m = Path(C.MODEL_PATH)
    return m.with_name(m.stem + "_report.json")


def _train_worker(cmd: list[str]):
    _train.update(running=True, log="", report=None, started=time.time(), finished=0.0, cmd=" ".join(cmd))
    try:
        p = subprocess.Popen(cmd, cwd=str(C.ML_DIR), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in p.stdout:
            _train["log"] = (_train["log"] + line)[-20000:]
        p.wait()
        rep = _report_path()
        if rep.exists():
            _train["report"] = json.loads(rep.read_text(encoding="utf-8"))
        _train["log"] += f"\n[exit {p.returncode}]"
        try:
            from .progress import report as progress_report
            r = _train["report"] or {}
            cv = r.get("cv") or {}
            progress_report("모델 학습", "ok" if p.returncode == 0 else "fail",
                            f"창 {r.get('n')}개, 클래스 {list((r.get('classes') or {}).keys())}, CV 정확도 {cv.get('accuracy', '-')}, 엣지 트리 {r.get('edge_nodes')}노드" if p.returncode == 0 else "학습 실패 (로그 확인)")
        except Exception:  # noqa: BLE001
            pass
    except Exception as e:  # noqa: BLE001
        _train["log"] += f"\n[error] {e}"
    finally:
        _train.update(running=False, finished=time.time())
        # reload the model for live inference
        try:
            from .inference import ModelBundle
            if Path(C.MODEL_PATH).exists():
                hub.engine.model = ModelBundle(C.MODEL_PATH)
        except Exception as e:  # noqa: BLE001
            _train["log"] += f"\n[model reload failed] {e}"


@app.post("/api/train")
def train(req: TrainReq):
    if _train["running"]:
        raise HTTPException(409, "training already running")
    py = C.ML_DIR / ".venv" / "bin" / "python"
    if not py.exists():
        py = C.ML_DIR / ".venv" / "Scripts" / "python.exe"  # Windows venv layout
    if not py.exists():
        py = Path("python3")
    hub.db.flush()
    # write where this hub loads from (GS_MODEL). The e2e smoke runs a throwaway hub with its own
    # GS_MODEL so a test train never overwrites the real ml/models/latest.pkl
    cmd = [str(py), "-m", "gsense_ml.train", "--db", str(C.DB_PATH), "-o", str(C.MODEL_PATH), "--model", req.model,
           "--report", str(_report_path())]
    if req.sessions:
        cmd += ["--sessions", ",".join(req.sessions)]
    if req.export_firmware:
        cmd += ["--export-c", str(C.FIRMWARE_DIR / "model_params.h")]
    threading.Thread(target=_train_worker, args=(cmd,), daemon=True).start()
    return {"ok": True, "cmd": " ".join(cmd)}


@app.get("/api/train/status")
def train_status():
    return _train


@app.get("/api/model")
def model_info():
    m = hub.engine.model
    return {"loaded": m is not None, "name": m.meta.get("name") if m else None, "labels": m.labels if m else None,
            "meta": m.meta if m else None, "path": C.MODEL_PATH}


# ------------------------------------------------------------------ nodes / commands
@app.post("/api/nodes/{node}/cmd")
def node_cmd(node: str, req: NodeCmdReq):
    return hub.node_command(node, req.cmd)


@app.post("/api/nodes/all/cmd")
def all_cmd(req: NodeCmdReq):
    if not hub.bridge:
        raise HTTPException(503, "mqtt disabled")
    hub.bridge.command_all(req.cmd)
    return {"ok": True}


# ------------------------------------------------------------------ LLM agent (optional)
@app.post("/api/agent/chat")
async def agent_chat(req: ChatReq):
    agent = get_agent()
    if not agent.available:
        return {"text": "Claude API 키가 설정되지 않았습니다 (ANTHROPIC_API_KEY). 데이터 조회는 /api/* 로 가능합니다.",
                "tools_used": [], "error": "no_credentials"}
    return await asyncio.to_thread(agent.chat, req.session_id, req.text)


@app.post("/api/agent/summary")
async def agent_summary(minutes: int = 1440):
    agent = get_agent()
    if not agent.available:
        return {"text": "Claude API 키가 설정되지 않았습니다.", "error": "no_credentials"}
    return await asyncio.to_thread(agent.daily_summary, minutes)


# ------------------------------------------------------------------ pages
@app.get("/")
def root():
    return RedirectResponse("/collect")


@app.get("/room")
def room_page():
    """Just the current room state, big enough to read across the room."""
    p = C.STATIC_DIR / "room.html"
    if not p.exists():
        raise HTTPException(404, "static/room.html missing")
    return HTMLResponse(p.read_text(encoding="utf-8"))


@app.get("/test")
def test_page():
    """Live view of the trained model's activity prediction, with a change log for sanity-checking."""
    p = C.STATIC_DIR / "test.html"
    if not p.exists():
        raise HTTPException(404, "static/test.html missing")
    return HTMLResponse(p.read_text(encoding="utf-8"))


@app.get("/collect")
def collect_page():
    p = C.STATIC_DIR / "collect.html"
    if not p.exists():
        raise HTTPException(404, "static/collect.html missing")
    return HTMLResponse(p.read_text(encoding="utf-8"))


@app.get("/static/{name}")
def static_file(name: str):
    p = (C.STATIC_DIR / name).resolve()
    if not str(p).startswith(str(C.STATIC_DIR.resolve())) or not p.exists():
        raise HTTPException(404)
    return FileResponse(str(p))


# ------------------------------------------------------------------ websocket
@app.websocket("/ws")
async def ws(sock: WebSocket):
    await sock.accept()
    q = hub.subscribe()
    try:
        await sock.send_text(json.dumps({"type": "hello", "state": hub.current_state(), "nodes": hub.store.snapshot()["nodes"]}))
        last_nodes = 0.0
        while True:
            try:
                msg = await asyncio.wait_for(q.get(), timeout=2.0)
                await sock.send_text(json.dumps(msg, default=str))
            except asyncio.TimeoutError:
                await sock.send_text(json.dumps({"type": "ping", "t": time.time()}))
            now = time.time()
            if now - last_nodes > 2.0:
                last_nodes = now
                await sock.send_text(json.dumps({"type": "nodes", "nodes": hub.store.snapshot()["nodes"],
                                                 "links": hub.store.snapshot()["links"]}, default=str))
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        hub.unsubscribe(q)
