"""Event-level fall training: one row per labelled action (button press -> next press),
not one row per 0.5 s window. A single fall recording produces dozens of highly-correlated
windows (all describing the same event); training on windows overstates the sample count
and lets the leave-one-out CV leak the same event across train/test. This treats each
press-to-press span as ONE example, summarising its radar signal shape instead of slicing it.

    .venv/bin/python -m gsense_ml.train_events --db ../hub/data/gsense.db \
        --fall-sessions <comma-separated session ids> -o models/radar_events.pkl \
        --report models/radar_events_report.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HUB = Path(__file__).resolve().parents[2] / "hub"

FEATURE_NAMES = [
    "dur", "mov_peak", "mov_mean", "mov_median",
    "t_to_peak", "t_peak_to_end", "post_peak_mean", "post_peak_max",
    "frac_quiet_after_peak", "gate_spread", "stat_peak", "stat_mean",
]
QUIET_MOV = 30.0     # below this = "quiet" (matches the sit/lie/still baseline seen in data)
ACTIVE_GATE = 40.0   # per-gate energy counted as "this gate saw someone"


def event_features(rows_by_node: dict[int, list[dict]], t0: float, t1: float) -> np.ndarray:
    """rows_by_node: node -> time-sorted radar dicts for the WHOLE session.
    t0/t1: absolute epoch span of this one event."""
    mov, stat, ts, gates_seen = [], [], [], set()
    for nid, rows in rows_by_node.items():
        for r in rows:
            if t0 <= r["t"] <= t1:
                mov.append(r.get("mov_e", 0)); stat.append(r.get("stat_e", 0)); ts.append(r["t"] - t0)
                for g, v in enumerate(r.get("gates_m", [0] * 9)):
                    if v > ACTIVE_GATE:
                        gates_seen.add((nid, g))
    f = np.zeros(len(FEATURE_NAMES), dtype=np.float32)
    f[0] = t1 - t0
    if not mov:
        return f
    mov = np.array(mov, dtype=np.float32); stat = np.array(stat, dtype=np.float32); ts = np.array(ts, dtype=np.float32)
    order = np.argsort(ts); mov, stat, ts = mov[order], stat[order], ts[order]
    i_peak = int(np.argmax(mov))
    f[1] = mov.max(); f[2] = mov.mean(); f[3] = float(np.median(mov))
    f[4] = ts[i_peak]
    f[5] = ts[-1] - ts[i_peak]
    after = mov[i_peak:]
    f[6] = after.mean() if after.size else 0.0
    f[7] = after.max() if after.size else 0.0
    f[8] = float((after < QUIET_MOV).mean()) if after.size else 0.0
    f[9] = float(len(gates_seen))
    f[10] = stat.max(); f[11] = stat.mean()
    return f


def build(db_path: str, sessions: list[str] | None) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    sys.path.insert(0, str(HUB))
    from gsense.db import DB          # noqa: E402
    from gsense.store import load_jsonl  # noqa: E402
    db = DB(db_path)
    subj = {sid: (sub or "").strip() for sid, sub in db.conn.execute("SELECT id, subject FROM sessions")}
    q = "SELECT session, t, label FROM labels WHERE source IN ('manual','button')"
    args: tuple = ()
    if sessions:
        q += f" AND session IN ({','.join('?' * len(sessions))})"
        args = tuple(sessions)
    q += " ORDER BY session, t"
    rows = db.conn.execute(q, args).fetchall()
    db.close()
    by_sess: dict[str, list] = {}
    for sid, t, lab in rows:
        by_sess.setdefault(sid, []).append((float(t), lab))

    X, y, groups, people = [], [], [], []
    for sid, presses in by_sess.items():
        radar_rows = load_jsonl(HUB / "data" / "sessions" / sid / "radar.jsonl")
        if not radar_rows:
            continue
        by_node: dict[int, list] = {}
        for r in radar_rows:
            by_node.setdefault(int(r["node"]), []).append(r)
        for nid in by_node:
            by_node[nid].sort(key=lambda r: r["t"])
        session_end = max(r["t"] for r in radar_rows)
        for i, (tp, lab) in enumerate(presses):
            t_end = presses[i + 1][0] if i + 1 < len(presses) else session_end
            if t_end <= tp:
                continue
            f = event_features(by_node, tp, t_end)
            X.append(f); y.append(lab); groups.append(sid)
            people.append(subj.get(sid) or sid)
    return np.stack(X), np.array(y, dtype=object), np.array(groups, dtype=object), np.array(people, dtype=object)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--sessions", help="comma-separated session ids to draw events from (default: all)")
    ap.add_argument("--fall-sessions", help="comma-separated session ids allowed to contribute 'fall' events "
                     "(other sessions' fall events are dropped; 'other' events are unaffected)")
    ap.add_argument("-o", "--out", default="models/radar_events.pkl")
    ap.add_argument("--model", default="auto", choices=["auto", "hgb", "rf"])
    ap.add_argument("--report", help="write metrics JSON here")
    ap.add_argument("--name", default="GroundingSun-Events")
    ap.add_argument("--person-map", help="JSON file {session_id: real_person_name} overriding the DB subject field "
                     "-- some sessions were recorded under a shared placeholder name by different real people, "
                     "which would otherwise silently corrupt leave-one-person-out into a near-degenerate split.")
    a = ap.parse_args(argv)

    sessions = [s for s in a.sessions.split(",") if s] if a.sessions else None
    X, y, groups, people = build(a.db, sessions)
    if a.person_map:
        override = json.loads(Path(a.person_map).read_text(encoding="utf-8"))
        people = np.array([override.get(g, p) for g, p in zip(groups, people)], dtype=object)
    if a.fall_sessions:
        allowed = set(s for s in a.fall_sessions.split(",") if s)
        drop = (y == "fall") & ~np.isin(groups, list(allowed))
        if drop.any():
            print(f"[train_events] dropped {int(drop.sum())} 'fall' events outside --fall-sessions")
            keep = ~drop
            X, y, groups, people = X[keep], y[keep], groups[keep], people[keep]
    y = np.array(["fall" if v == "fall" else "other" for v in y])
    print(f"[train_events] X={X.shape} classes={dict(Counter(y.tolist()))} sessions={len(set(groups.tolist()))} "
          f"people={sorted(set(people.tolist()))}")

    labels = sorted(set(y.tolist()))
    yi = np.array([labels.index(v) for v in y])

    def make(kind: str):
        if kind == "hgb":
            return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.06, max_leaf_nodes=15,
                                                  l2_regularization=0.5, class_weight="balanced", random_state=0)
        return make_pipeline(StandardScaler(), RandomForestClassifier(300, class_weight="balanced", random_state=0, n_jobs=-1))

    n_people = len(set(people.tolist()))
    chosen = a.model
    report: dict = {"n": int(len(y)), "classes": dict(Counter(y.tolist())), "features": FEATURE_NAMES, "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
    if a.model == "auto" and n_people >= 2:
        scores = {}
        for kind in ("hgb", "rf"):
            pk = cross_val_predict(make(kind), X, yi, groups=people, cv=LeaveOneGroupOut())
            scores[kind] = f1_score(yi, pk, average="macro")
        chosen = max(scores, key=scores.get)
        print(f"[train_events] model auto-selection (leave-one-person-out macro-F1): {scores} -> {chosen}")
    elif a.model == "auto":
        chosen = "rf"
    clf = make(chosen)

    n_groups = len(set(groups.tolist()))
    if n_groups >= 2:
        cv = GroupKFold(n_splits=min(5, n_groups))
        pred = cross_val_predict(clf, X, yi, groups=groups, cv=cv)
        print("[train_events] leave-session-out CV")
        print(classification_report(yi, pred, labels=list(range(len(labels))), target_names=labels, zero_division=0))
        cm = confusion_matrix(yi, pred, labels=list(range(len(labels))))
        print(cm)
        report["cv"] = {"accuracy": float(accuracy_score(yi, pred)), "confusion": cm.tolist(), "labels": labels,
                        "report": classification_report(yi, pred, labels=list(range(len(labels))), target_names=labels, zero_division=0, output_dict=True)}
    if n_people >= 2:
        pred_p = cross_val_predict(clf, X, yi, groups=people, cv=LeaveOneGroupOut())
        print("[train_events] leave-one-PERSON-out (honest)")
        print(classification_report(yi, pred_p, labels=list(range(len(labels))), target_names=labels, zero_division=0))
        cm_p = confusion_matrix(yi, pred_p, labels=list(range(len(labels))))
        print(cm_p)
        report["cv_person"] = {"accuracy": float(accuracy_score(yi, pred_p)), "confusion": cm_p.tolist(), "labels": labels,
                               "people": sorted(set(people.tolist())),
                               "report": classification_report(yi, pred_p, labels=list(range(len(labels))), target_names=labels, zero_division=0, output_dict=True)}

    clf.fit(X, yi)
    report["train_accuracy"] = float(accuracy_score(yi, clf.predict(X)))
    name = f"{a.name}-{time.strftime('%Y%m%d-%H%M')}"
    bundle = {"clf": clf, "feature_names": FEATURE_NAMES, "labels": labels,
              "meta": {"name": name, "n": int(len(y)), "kind": "event-level"}}
    import pickle
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "wb") as f:
        pickle.dump(bundle, f)
    print(f"[train_events] saved {a.out}")
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    main()
