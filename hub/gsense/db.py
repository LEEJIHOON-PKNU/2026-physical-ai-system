"""SQLite store for everything the team collects, so data can be downloaded as
one file and trained on later (ml/gsense_ml/train.py --db).

Tables (all times are hub wall-clock seconds):
    sessions     one row per recording session (who / where / which protocol)
    labels       manual + camera + protocol labels (t, label, source)
    pose_frames  keypoints from the browser (MediaPipe 33) or YOLO (COCO 17) + posture
    windows      the fused feature vector the hub computed every hop + its label
    vitals       gp_vital_t reports from the nodes (respiration / cadence)
    states       the room state every hop while a session is open
    events       hub events (fall, presence, ...)
    feature_sets feature-name list referenced by windows (schema evolution-proof)
Raw CSI stays in data/sessions/<id>/csi_raw.bin (hundreds of MB/h); `sessions.dir`
points there and the export zips both together.
"""
from __future__ import annotations

import io
import json
import sqlite3
import threading
import time
import zipfile
from pathlib import Path
from typing import Iterable, Optional

import numpy as np

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
  id TEXT PRIMARY KEY, name TEXT, started REAL, stopped REAL, subject TEXT, room TEXT, scenario TEXT,
  dir TEXT, meta TEXT, notes TEXT
);
CREATE TABLE IF NOT EXISTS labels (
  id INTEGER PRIMARY KEY, session TEXT, t REAL, label TEXT, source TEXT, extra TEXT
);
CREATE INDEX IF NOT EXISTS labels_session_t ON labels(session, t);
CREATE TABLE IF NOT EXISTS pose_frames (
  id INTEGER PRIMARY KEY, session TEXT, t REAL, source TEXT, n_persons INTEGER, posture TEXT, activity TEXT,
  conf REAL, torso_deg REAL, hip_x REAL, hip_y REAL, speed REAL, fall INTEGER, kp BLOB, kp_format TEXT
);
CREATE INDEX IF NOT EXISTS pose_session_t ON pose_frames(session, t);
CREATE TABLE IF NOT EXISTS feature_sets (id INTEGER PRIMARY KEY, names TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS windows (
  id INTEGER PRIMARY KEY, session TEXT, t REAL, window_s REAL, label TEXT, label_source TEXT,
  n_links INTEGER, n_radars INTEGER, feature_set INTEGER, features BLOB
);
CREATE INDEX IF NOT EXISTS windows_session_t ON windows(session, t);
CREATE TABLE IF NOT EXISTS vitals (
  id INTEGER PRIMARY KEY, session TEXT, t REAL, node INTEGER, bpm REAL, conf REAL, snr REAL,
  cadence_hz REAL, periodicity REAL, still_s INTEGER, links TEXT
);
CREATE INDEX IF NOT EXISTS vitals_session_t ON vitals(session, t);
CREATE TABLE IF NOT EXISTS states (
  id INTEGER PRIMARY KEY, session TEXT, t REAL, state TEXT, activity TEXT, motion REAL, presence REAL,
  radar_state INTEGER, radar_cm INTEGER, json TEXT
);
CREATE INDEX IF NOT EXISTS states_session_t ON states(session, t);
CREATE TABLE IF NOT EXISTS events (
  id TEXT PRIMARY KEY, session TEXT, t REAL, kind TEXT, severity TEXT, message TEXT, json TEXT
);
"""


class DB:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.conn = sqlite3.connect(str(self.path), check_same_thread=False, isolation_level=None)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.executescript(SCHEMA)
        self._migrate()
        self._fs_cache: dict[str, int] = {}
        self._pending_windows: list[tuple] = []
        self._last_flush = time.time()

    # ------------------------------------------------------------ sessions
    def _migrate(self) -> None:
        """Columns added after the first DBs were written.  CREATE TABLE IF NOT EXISTS leaves an
        old file as it was, so add what is missing; old rows read back as NULL (= unknown)."""
        cols = {r[1] for r in self.conn.execute("PRAGMA table_info(windows)").fetchall()}
        if "quality" not in cols:
            self.conn.execute("ALTER TABLE windows ADD COLUMN quality REAL")   # 0..1 signal quality of the hop
            self.conn.commit()
        self._relativise_dirs()

    def _relativise_dirs(self) -> None:
        """`sessions.dir` must not carry the recording machine's own path.

        It used to be stored absolute (`C:\\Users\\...\\hub\\data\\sessions\\<id>`), which is
        wrong twice over: this file is committed as the team's training snapshot, so a
        teammate's home path travels with it, and the path is meaningless on any other
        machine, so `export_zip` silently found no raw files.  Stored relative to the data
        directory it is both anonymous and actually resolvable wherever the files are."""
        rows = self.conn.execute(
            "SELECT id, dir FROM sessions WHERE dir IS NOT NULL AND dir!=''").fetchall()
        fixed = [(f"sessions/{sid}", sid) for sid, d in rows
                 if d.startswith("/") or d[1:3] == ":\\" or d.startswith("\\\\")]
        if fixed:
            self.conn.executemany("UPDATE sessions SET dir=? WHERE id=?", fixed)
            self.conn.commit()

    def session_dir(self, stored: str | None) -> Optional[Path]:
        """Stored value -> a real directory.  Relative values hang off this DB's own
        data directory, so the same row works on whoever's machine has the raw files."""
        if not stored:
            return None
        p = Path(stored)
        return p if p.is_absolute() else self.path.parent / p

    def start_session(self, sid: str, name: str, meta: dict, directory: str) -> None:
        with self.lock:
            directory = self._store_dir(directory)
            self.conn.execute("INSERT OR REPLACE INTO sessions(id,name,started,subject,room,scenario,dir,meta) VALUES(?,?,?,?,?,?,?,?)",
                              (sid, name, meta.get("started", time.time()), meta.get("subject", ""), meta.get("room", ""),
                               meta.get("scenario", ""), directory, json.dumps(meta, ensure_ascii=False)))

    def stop_session(self, sid: str, meta: dict) -> None:
        with self.lock:
            self.flush()
            self.conn.execute("UPDATE sessions SET stopped=?, meta=? WHERE id=?", (meta.get("stopped", time.time()), json.dumps(meta, ensure_ascii=False), sid))

    def close_open_sessions(self, now: Optional[float] = None) -> list[str]:
        """Sessions whose hub died before /api/record/stop keep stopped=NULL forever (and a
        negative duration in every report).  Close them at the next start-up at their last
        window, or at their start if nothing was written."""
        now = now or time.time()
        with self.lock:
            self.flush()
            rows = self.conn.execute("SELECT id, started FROM sessions WHERE stopped IS NULL").fetchall()
            closed = []
            for sid, started in rows:
                last = self.conn.execute("SELECT MAX(t) FROM windows WHERE session=?", (sid,)).fetchone()[0]
                stopped = float(last) if last else float(started or now)
                meta = json.loads(self.conn.execute("SELECT meta FROM sessions WHERE id=?", (sid,)).fetchone()[0] or "{}")
                meta.update({"stopped": stopped, "duration_s": round(stopped - float(started or stopped), 1), "closed_by": "startup"})
                self.conn.execute("UPDATE sessions SET stopped=?, meta=?, notes=COALESCE(notes,'') || ? WHERE id=?",
                                  (stopped, json.dumps(meta, ensure_ascii=False), " [중지 안 된 채 끝난 세션. 다음 시작 때 닫음]", sid))
                closed.append(sid)
            return closed

    def _store_dir(self, directory: str) -> str:
        """Keep only the part below the data directory, so nobody's home path is written."""
        if not directory:
            return ""
        try:
            return str(Path(directory).resolve().relative_to(self.path.parent.resolve()))
        except (ValueError, OSError):
            return f"sessions/{Path(directory).name}"

    def set_notes(self, sid: str, notes: str) -> None:
        with self.lock:
            self.conn.execute("UPDATE sessions SET notes=? WHERE id=?", (notes, sid))

    def delete_session(self, sid: str) -> None:
        with self.lock:
            for t in ("labels", "pose_frames", "windows", "vitals", "states", "events"):
                self.conn.execute(f"DELETE FROM {t} WHERE session=?", (sid,))
            self.conn.execute("DELETE FROM sessions WHERE id=?", (sid,))

    def sessions(self) -> list[dict]:
        with self.lock:
            rows = self.conn.execute("SELECT id,name,started,stopped,subject,room,scenario,dir,meta,notes FROM sessions ORDER BY started DESC").fetchall()
            out = []
            for r in rows:
                sid = r[0]
                counts = {t: self.conn.execute(f"SELECT COUNT(*) FROM {t} WHERE session=?", (sid,)).fetchone()[0]
                          for t in ("labels", "pose_frames", "windows", "vitals", "events")}
                labelled = self.conn.execute("SELECT COUNT(*) FROM windows WHERE session=? AND label IS NOT NULL AND label!=''", (sid,)).fetchone()[0]
                weak = self.conn.execute("SELECT COUNT(*) FROM windows WHERE session=? AND quality IS NOT NULL AND quality < 0.5", (sid,)).fetchone()[0]
                dist = self.conn.execute("SELECT label, COUNT(*) FROM windows WHERE session=? AND label IS NOT NULL AND label!='' GROUP BY label", (sid,)).fetchall()
                out.append({"session_id": sid, "name": r[1], "started": r[2], "stopped": r[3], "subject": r[4], "room": r[5],
                            "scenario": r[6], "dir": r[7], "meta": json.loads(r[8] or "{}"), "notes": r[9] or "",
                            "duration_s": round((r[3] or time.time()) - (r[2] or 0), 1), "counts": counts,
                            "labelled_windows": labelled, "label_dist": {k: v for k, v in dist},
                            "weak_windows": weak, "signal": (json.loads(r[8] or "{}")).get("signal")})
            return out

    # --------------------------------------------------------------- writes
    def add_label(self, sid: str, t: float, label: str, source: str, extra: Optional[dict] = None) -> None:
        with self.lock:
            self.conn.execute("INSERT INTO labels(session,t,label,source,extra) VALUES(?,?,?,?,?)",
                              (sid, t, label, source, json.dumps(extra or {}, ensure_ascii=False)))

    def add_pose(self, sid: str, rec: dict) -> None:
        kp = rec.get("kp")
        blob = np.asarray(kp, dtype=np.float32).tobytes() if kp is not None else None
        hip = rec.get("hip") or [None, None]
        with self.lock:
            self.conn.execute(
                "INSERT INTO pose_frames(session,t,source,n_persons,posture,activity,conf,torso_deg,hip_x,hip_y,speed,fall,kp,kp_format) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (sid, rec["t"], rec.get("source", "camera"), rec.get("n_persons", 0), rec.get("posture"), rec.get("activity"),
                 rec.get("conf"), rec.get("torso_deg"), hip[0], hip[1], rec.get("speed"), int(bool(rec.get("fall_latched"))), blob,
                 rec.get("kp_format", "")))

    def feature_set_id(self, names: list[str]) -> int:
        key = json.dumps(names)
        if key in self._fs_cache:
            return self._fs_cache[key]
        with self.lock:
            self.conn.execute("INSERT OR IGNORE INTO feature_sets(names) VALUES(?)", (key,))
            fid = self.conn.execute("SELECT id FROM feature_sets WHERE names=?", (key,)).fetchone()[0]
        self._fs_cache[key] = fid
        return fid

    def add_window(self, sid: str, t: float, window_s: float, x: np.ndarray, names: list[str], label: Optional[str],
                   source: str, n_links: int, n_radars: int, quality: Optional[float] = None) -> None:
        fid = self.feature_set_id(names)
        self._pending_windows.append((sid, t, window_s, label, source, n_links, n_radars, fid, np.asarray(x, dtype=np.float32).tobytes(),
                                      None if quality is None else float(quality)))
        if len(self._pending_windows) >= 20 or time.time() - self._last_flush > 2.0:
            self.flush()

    def flush(self) -> None:
        if not self._pending_windows:
            return
        with self.lock:
            self.conn.executemany("INSERT INTO windows(session,t,window_s,label,label_source,n_links,n_radars,feature_set,features,quality) VALUES(?,?,?,?,?,?,?,?,?,?)",
                                  self._pending_windows)
            self._pending_windows.clear(); self._last_flush = time.time()

    def add_vital(self, sid: str, t: float, v: dict) -> None:
        with self.lock:
            self.conn.execute("INSERT INTO vitals(session,t,node,bpm,conf,snr,cadence_hz,periodicity,still_s,links) VALUES(?,?,?,?,?,?,?,?,?,?)",
                              (sid, t, v.get("node"), v.get("bpm"), v.get("conf"), v.get("snr"), v.get("cadence_hz"), v.get("periodicity"),
                               v.get("still_s"), json.dumps(v.get("links", []))))

    def add_state(self, sid: str, st: dict) -> None:
        with self.lock:
            self.conn.execute("INSERT INTO states(session,t,state,activity,motion,presence,radar_state,radar_cm,json) VALUES(?,?,?,?,?,?,?,?,?)",
                              (sid, st.get("t"), st.get("state"), st.get("activity"), st.get("motion_index"), st.get("presence_score"),
                               st.get("radar_state"), st.get("radar_distance_cm"), json.dumps(st, ensure_ascii=False, default=str)))

    def add_event(self, sid: Optional[str], ev: dict) -> None:
        with self.lock:
            self.conn.execute("INSERT OR REPLACE INTO events(id,session,t,kind,severity,message,json) VALUES(?,?,?,?,?,?,?)",
                              (ev["id"], sid, ev["t"], ev["kind"], ev["severity"], ev["message"], json.dumps(ev, ensure_ascii=False, default=str)))

    def relabel(self, sid: str, t0: float, t1: float, label: str, source: str = "manual") -> int:
        """Overwrite the window labels in [t0, t1] (fixing an auto-label after the fact)."""
        with self.lock:
            self.flush()
            cur = self.conn.execute("UPDATE windows SET label=?, label_source=? WHERE session=? AND t BETWEEN ? AND ?", (label, source, sid, t0, t1))
            return cur.rowcount

    # -------------------------------------------------------------- queries
    def latest_pose(self, sid: str, max_age_s: float = 1.5, now: Optional[float] = None) -> Optional[dict]:
        now = now or time.time()
        with self.lock:
            r = self.conn.execute("SELECT t,activity,posture,conf,n_persons FROM pose_frames WHERE session=? ORDER BY t DESC LIMIT 1", (sid,)).fetchone()
        if not r or now - r[0] > max_age_s:
            return None
        return {"t": r[0], "activity": r[1], "posture": r[2], "conf": r[3], "n_persons": r[4]}

    def stats(self) -> dict:
        with self.lock:
            out = {t: self.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                   for t in ("sessions", "labels", "pose_frames", "windows", "vitals", "states", "events")}
            dist = self.conn.execute("SELECT label, COUNT(*) FROM windows WHERE label IS NOT NULL AND label!='' GROUP BY label").fetchall()
            out["label_dist"] = {k: v for k, v in dist}
            out["db_bytes"] = self.path.stat().st_size if self.path.exists() else 0
            out["path"] = str(self.path)
            return out

    def dataset(self, sessions: Optional[Iterable[str]] = None, min_per_class: int = 1, return_t: bool = False,
                include_unlabelled: bool = False):
        """Labelled windows -> (X, y, feature_names, groups[, t]).  Mixed feature sets are aligned by name.
        include_unlabelled=True also returns windows whose label is empty (y == "") so the
        training pipeline can rebuild labels from the manual press timeline."""
        with self.lock:
            self.flush()
            cond = [] if include_unlabelled else ["label IS NOT NULL AND label!=''"]
            args: tuple = ()
            if sessions:
                sl = list(sessions); cond.append(f"session IN ({','.join('?' * len(sl))})"); args = tuple(sl)
            q = "SELECT session, t, label, feature_set, features FROM windows"
            if cond:
                q += " WHERE " + " AND ".join(cond)
            rows = self.conn.execute(q, args).fetchall()
            fsets = {r[0]: json.loads(r[1]) for r in self.conn.execute("SELECT id, names FROM feature_sets").fetchall()}
        rows.sort(key=lambda r: (r[0], r[1]))
        if not rows:
            e = np.empty((0, 0), dtype=np.float32), np.array([]), [], np.array([])
            return (*e, np.array([])) if return_t else e
        names = fsets[max(fsets, key=lambda k: len(fsets[k]))]
        idx_by_set = {fid: {n: i for i, n in enumerate(nm)} for fid, nm in fsets.items()}
        X = np.zeros((len(rows), len(names)), dtype=np.float32); y = []; groups = []
        for r_i, (sid, t, label, fid, blob) in enumerate(rows):
            v = np.frombuffer(blob, dtype=np.float32)
            m = idx_by_set.get(fid, {})
            for j, n in enumerate(names):
                k = m.get(n)
                if k is not None and k < v.size:
                    X[r_i, j] = v[k]
            y.append(label or ""); groups.append(sid)
        y = np.array(y); groups = np.array(groups)
        t_arr = np.array([r[1] for r in rows], dtype=np.float64)
        if min_per_class > 1:
            keep_labels = {l for l in set(y.tolist()) if (y == l).sum() >= min_per_class}
            m = np.array([l in keep_labels for l in y])
            X, y, groups, t_arr = X[m], y[m], groups[m], t_arr[m]
        return (X, y, names, groups, t_arr) if return_t else (X, y, names, groups)

    # --------------------------------------------------------------- export
    def export_session_zip(self, sid: str, include_raw: bool = True) -> bytes:
        """CSV tables for the session (+ raw files from its directory) as one zip in memory."""
        import csv
        with self.lock:
            self.flush()
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for table, cols in (("labels", "t,label,source,extra"), ("pose_frames", "t,source,n_persons,posture,activity,conf,torso_deg,hip_x,hip_y,speed,fall,kp_format"),
                                    ("vitals", "t,node,bpm,conf,snr,cadence_hz,periodicity,still_s,links"), ("states", "t,state,activity,motion,presence,radar_state,radar_cm"),
                                    ("events", "t,kind,severity,message")):
                    rows = self.conn.execute(f"SELECT {cols} FROM {table} WHERE session=? ORDER BY t", (sid,)).fetchall()
                    s = io.StringIO(); w = csv.writer(s); w.writerow(cols.split(",")); w.writerows(rows)
                    z.writestr(f"{table}.csv", s.getvalue())
                # windows: features expanded by name
                rows = self.conn.execute("SELECT t,window_s,label,label_source,n_links,n_radars,feature_set,features FROM windows WHERE session=? ORDER BY t", (sid,)).fetchall()
                fsets = {r[0]: json.loads(r[1]) for r in self.conn.execute("SELECT id, names FROM feature_sets").fetchall()}
                if rows:
                    names = fsets.get(rows[0][6], [])
                    s = io.StringIO(); w = csv.writer(s); w.writerow(["t", "window_s", "label", "label_source", "n_links", "n_radars"] + names)
                    for r in rows:
                        v = np.frombuffer(r[7], dtype=np.float32).tolist()
                        w.writerow(list(r[:6]) + v)
                    z.writestr("windows.csv", s.getvalue())
                # pose keypoints as npz (float32 [N, K, 3])
                rows = self.conn.execute("SELECT t, kp, kp_format FROM pose_frames WHERE session=? AND kp IS NOT NULL ORDER BY t", (sid,)).fetchall()
                if rows:
                    kp = [np.frombuffer(r[1], dtype=np.float32) for r in rows]
                    n = max(a.size for a in kp)
                    arr = np.zeros((len(kp), n), dtype=np.float32)
                    for i, a in enumerate(kp):
                        arr[i, :a.size] = a
                    nb = io.BytesIO(); np.savez_compressed(nb, t=np.array([r[0] for r in rows]), kp=arr, kp_format=np.array(rows[0][2] or "")); z.writestr("pose_keypoints.npz", nb.getvalue())
                meta = self.conn.execute("SELECT meta, dir, notes FROM sessions WHERE id=?", (sid,)).fetchone()
                if meta:
                    z.writestr("meta.json", json.dumps({**json.loads(meta[0] or "{}"), "notes": meta[2] or ""}, ensure_ascii=False, indent=2))
                    d = self.session_dir(meta[1])
                    if include_raw and d and d.exists():
                        for f in d.iterdir():
                            if f.is_file():
                                z.write(f, f"raw/{f.name}")
            return buf.getvalue()

    def close(self) -> None:
        with self.lock:
            self.flush()
            self.conn.close()
