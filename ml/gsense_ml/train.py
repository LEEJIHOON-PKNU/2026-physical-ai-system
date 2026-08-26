"""Train the room-state / activity classifiers and export them.

    # from the lab-station database (what the team collects with the camera):
    .venv/bin/python -m gsense_ml.train --db ../hub/data/gsense.db -o models/latest.pkl \
        --export-c ../firmware/csi-node/model_params.h --report models/latest_report.json
    # or from a windowed .npz (gsense_ml.dataset / GET /api/dataset.npz):
    .venv/bin/python -m gsense_ml.train data/dataset.npz -o models/latest.pkl

Two models come out of one run:
  * lab model   gradient boosting (or RF) on the full fused feature vector; the
                lab station loads models/latest.pkl for live inference
  * edge model  a small decision tree on the 10 features the node computes
                itself (EDGE_FEATURES), exported as C arrays the firmware
                compiles (firmware/csi-node/model_params.h -> edge_model.h)
Leave-one-session-out CV gives the honest estimate when >= 2 sessions exist;
with several people in the data the leave-one-PERSON-out numbers in the report
are the honest ones (a person's own windows must never train their test).

Lab-model composition (hub/gsense/context.py):
  * temporal context: each window is extended with 1/2/4-hop lags and 4 s
    rolling mean/max of the fused features -- a lone 2 s window cannot tell a
    pause in walking from sitting still, its recent history can
  * model auto-selection (--model auto): gradient boosting vs random forest,
    picked by leave-one-person-out macro-F1 on this very dataset
  * 4-state view: the 7-class probabilities also merge into the product's
    부재/재실/움직임/낙상 decision (meta.merge4), reported alongside
The board's edge tree keeps the raw 10 features (no context buffer there).
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.tree import DecisionTreeClassifier

HUB = Path(__file__).resolve().parents[2] / "hub"

# firmware edge_model.h feature order  ->  (fused feature name, scale)
EDGE_FEATURES = [
    ("motion", "csi_motion_index_max", 1.0),
    ("jerk", "csi_peak_jerk_max", 1.0),
    ("cadence_hz", "v_cadence_hz", 1.0),
    ("periodicity", "v_periodicity", 1.0),
    ("radar_state", "r_state_max", 1.0),
    ("radar_mov_e", "r_mov_e_max", 1.0),
    ("radar_stat_e", "r_stat_e_max", 1.0),
    ("radar_m", "r_det_cm_max", 0.01),
    ("breath_conf", "v_breath_conf", 1.0),
    ("still_min", "v_still_s", 1.0 / 60.0),
]
EDGE_CLASSES = ["empty", "still", "walk", "run", "lie", "sit", "fall"]      # edge::CLS_* order (CSI-era 7-class boards)

# radar-only edge feature order for the new binary fall/other boards (--radar-raw --binary-fall).
# No context buffer or CSI on the board -- same "raw features only" rule as EDGE_FEATURES above.
RADAR_EDGE_FEATURES = [
    ("radar_state", "r_state_max", 1.0),
    ("radar_mov_e", "r_mov_e_max", 1.0),
    ("radar_stat_e", "r_stat_e_max", 1.0),
    ("radar_m", "r_det_cm_max", 0.01),
    ("radar_gate_spread", "r_gate_spread_max", 1.0),
    ("radar_mov_e_decay", "r_mov_e_decay_max", 1.0),
    ("radar_presence_frac", "r_presence_frac_max", 1.0),
]
RADAR_EDGE_CLASSES = ["other", "fall"]      # new binary boards: CLS_OTHER=0, CLS_FALL=1

# Feature-level augmentation: physically meaningful scalings drawn once per
# augmented row and applied consistently to a feature AND its temporal-context
# columns (~l/~m/~x share the base name).  Raw-CSI augmentations (link dropout,
# subcarrier masking) need the raw tensors; these are their tabular cousins.
AUG_GROUPS = [
    (("csi_mean_amp",), (0.80, 1.25)),                       # link gain / another room
    (("csi_motion_index", "csi_motion_p90", "csi_spec_", "csi_peak_jerk",
      "csi_rssi_std", "csi_amp_trend", "csi_corr"), (0.70, 1.40)),   # how vigorously a person moves
    (("r_mov_e", "r_stat_e", "r_gm", "r_gs", "r_presence"), (0.70, 1.40)),   # radar reflectivity
    (("r_mov_cm", "r_stat_cm", "r_det_cm"), (0.90, 1.10)),   # radar geometry jitter
]


class AugmentedClassifier(BaseEstimator, ClassifierMixin):
    """Wraps a classifier; fit() adds `copies` augmented duplicates of the
    TRAINING rows only, so cross-validation stays honest (test folds are
    never augmented)."""

    def __init__(self, base=None, names=None, copies=2, seed=0):
        self.base = base
        self.names = names
        self.copies = copies
        self.seed = seed

    def _masks(self):
        idx = []
        for prefixes, rng_ in AUG_GROUPS:
            m = [i for i, n in enumerate(self.names) if any(n.split("~")[0].startswith(p) for p in prefixes)]
            idx.append((np.array(m, dtype=int), rng_))
        return idx

    def fit(self, X, y):
        rng = np.random.default_rng(self.seed)
        Xs, ys = [X], [y]
        std = X.std(axis=0)
        masks = self._masks()
        for _ in range(int(self.copies)):
            Xa = X.copy()
            for m, (lo, hi) in masks:
                if m.size:
                    Xa[:, m] *= rng.uniform(lo, hi, size=(len(X), 1)).astype(np.float32)
            Xa += (rng.normal(0, 0.02, X.shape) * std).astype(np.float32)
            Xs.append(Xa); ys.append(y)
        self.base_ = clone(self.base).fit(np.vstack(Xs), np.concatenate(ys))
        self.classes_ = self.base_.classes_
        return self

    def predict(self, X):
        return self.base_.predict(X)

    def predict_proba(self, X):
        return self.base_.predict_proba(X)


def load_db(path: str, sessions: list[str] | None, trim_lead: float = 2.5, fall_min_jerk: float | None = 0.25):
    """Load windows and, for manually labelled sessions, REBUILD the labels from
    the button-press timeline (stored rows in gsense.db stay untouched):
      * a press labels every window from press+trim_lead until the next press or
        the session end -- recovering the tails the old 3 s expiry dropped
        (incl. the unlabelled empty-room windows of the 빈방 sessions)
      * the first trim_lead seconds after a press are unlabelled: with no
        countdown they contain "getting into position", not the labelled action
    Sessions without manual presses (camera-labelled) keep their stored labels."""
    sys.path.insert(0, str(HUB))
    from gsense.db import DB   # noqa: E402
    db = DB(path)
    X, y, names, groups, t = db.dataset(sessions, return_t=True, include_unlabelled=True)
    subj = {sid: (sub or "").strip() for sid, sub in db.conn.execute("SELECT id, subject FROM sessions")}
    presses: dict[str, list] = {}
    for sid, tp, lab in db.conn.execute("SELECT session, t, label FROM labels WHERE source IN ('manual','button') ORDER BY session, t"):
        presses.setdefault(sid, []).append((float(tp), lab))
    db.close()
    if X.size == 0:
        raise SystemExit("no labelled windows in the database yet (record a session with the camera or a protocol first)")
    y = np.array([str(v) for v in y], dtype=object)
    recovered = trimmed = 0
    for sid, ev in presses.items():
        for i in np.flatnonzero(groups == sid):
            ti = float(t[i])
            prev = None
            for tp, lab in ev:
                if tp <= ti:
                    prev = (tp, lab)
                else:
                    break
            new = prev[1] if prev is not None and ti >= prev[0] + trim_lead else ""
            old = y[i]
            if new and not old:
                recovered += 1
            elif old and not new:
                trimmed += 1
            y[i] = new
    if recovered or trimmed:
        print(f"[train] manual-label rebuild (lead trim {trim_lead}s): +{recovered} tail windows recovered, -{trimmed} lead windows trimmed")
    # a manual "fall" press stays in effect until the next press or session end, so a clip
    # recorded as still -> fall -> still (stand there, fall, lie still, stop) labels the
    # stillness before/after the fall as "fall" too.  A real fall is an impulsive motion
    # (rules.py uses the same 0.25 jerk threshold for "impulsive"); anything calmer than
    # that within a fall span is the surrounding stillness, not the fall itself.
    if fall_min_jerk is not None and "csi_peak_jerk_max" in names:
        j = X[:, names.index("csi_peak_jerk_max")]
        weak = (y == "fall") & (j < fall_min_jerk)
        if weak.any():
            print(f"[train] dropped {int(weak.sum())} low-motion 'fall' windows (jerk < {fall_min_jerk} -- "
                  f"pre/post-fall stillness caught by the sticky label, not the fall itself)")
            y = y.copy(); y[weak] = ""
    people = np.array([subj.get(g) or g for g in groups])   # person for honest CV; falls back to session id
    return X, y, names, groups, people, t


def load_db_radar(path: str, sessions: list[str] | None, trim_lead: float = 2.5,
                   fall_min_mov: float | None = 60.0, window_s: float = 2.0):
    """Like load_db(), but rebuilds X from the raw per-session radar.jsonl instead of the
    DB's frozen feature blobs -- the blobs were computed by whatever features.py existed
    at recording time, so a radar feature added since (r_gate_spread, r_mov_e_decay) is
    missing from them.  CSI is dropped entirely (recompute radar only); label/session
    handling (manual-press timeline, trim_lead, honest per-person groups) is identical
    to load_db()."""
    sys.path.insert(0, str(HUB))
    from gsense.db import DB          # noqa: E402
    from gsense.store import load_jsonl  # noqa: E402
    from gsense import features as F  # noqa: E402
    db = DB(path)
    _, y, _, groups, t = db.dataset(sessions, return_t=True, include_unlabelled=True)
    subj = {sid: (sub or "").strip() for sid, sub in db.conn.execute("SELECT id, subject FROM sessions")}
    presses: dict[str, list] = {}
    for sid, tp, lab in db.conn.execute("SELECT session, t, label FROM labels WHERE source IN ('manual','button') ORDER BY session, t"):
        presses.setdefault(sid, []).append((float(tp), lab))
    db.close()
    if len(y) == 0:
        raise SystemExit("no labelled windows in the database yet")
    y = np.array([str(v) for v in y], dtype=object)

    cache: dict[str, dict[int, list]] = {}
    names: list[str] = []
    X_rows = []
    for i in range(len(y)):
        sid = str(groups[i]); ti = float(t[i])
        if sid not in cache:
            by_node: dict[int, list] = {}
            for r in load_jsonl(HUB / "data" / "sessions" / sid / "radar.jsonl"):
                by_node.setdefault(int(r["node"]), []).append(r)
            for nid in by_node:
                by_node[nid].sort(key=lambda r: r["t"])
            cache[sid] = by_node
        radar_feats = {}
        for nid, rows in cache[sid].items():
            frames = [r for r in rows if ti - window_s <= r["t"] <= ti]
            if frames:
                radar_feats[nid] = F.radar_features(frames)
        x, names = F.fuse({}, radar_feats)
        X_rows.append(x)
    X = np.stack(X_rows) if X_rows else np.zeros((0, len(names)), dtype=np.float32)

    recovered = trimmed = 0
    for sid, ev in presses.items():
        for i in np.flatnonzero(groups == sid):
            ti = float(t[i])
            prev = None
            for tp, lab in ev:
                if tp <= ti:
                    prev = (tp, lab)
                else:
                    break
            new = prev[1] if prev is not None and ti >= prev[0] + trim_lead else ""
            old = y[i]
            if new and not old:
                recovered += 1
            elif old and not new:
                trimmed += 1
            y[i] = new
    if recovered or trimmed:
        print(f"[train] manual-label rebuild (lead trim {trim_lead}s): +{recovered} tail windows recovered, -{trimmed} lead windows trimmed")

    if fall_min_mov is not None and "r_mov_e_max" in names:
        j = X[:, names.index("r_mov_e_max")]
        weak = (y == "fall") & (j < fall_min_mov)
        if weak.any():
            print(f"[train] dropped {int(weak.sum())} low-motion 'fall' windows (r_mov_e_max < {fall_min_mov} -- "
                  f"pre/post-fall stillness caught by the sticky label, not the fall itself)")
            y = y.copy(); y[weak] = ""

    people = np.array([subj.get(g) or g for g in groups])
    return X, y, names, groups, people, t


def load_npz(path: str):
    z = np.load(path, allow_pickle=False)
    X, y, names = z["X"], z["y"], list(z["feature_names"])
    meta = [json.loads(m) for m in z["meta"]]
    groups = np.array([m["session"] for m in meta])
    t = np.array([float(m.get("t", i)) for i, m in enumerate(meta)])
    return X, y, names, groups, groups.copy(), t


def edge_matrix(X: np.ndarray, names: list[str], features=None) -> np.ndarray:
    features = features or EDGE_FEATURES
    idx = {n: i for i, n in enumerate(names)}
    E = np.zeros((X.shape[0], len(features)), dtype=np.float32)
    for j, (_, src, scale) in enumerate(features):
        if src in idx:
            E[:, j] = X[:, idx[src]] * scale
    return E


def export_c(tree: DecisionTreeClassifier, classes: list[str], path: Path, name: str, acc: float, n: int,
             class_order: list[str] | None = None, feature_names: list[str] | None = None) -> None:
    order = class_order or EDGE_CLASSES
    t = tree.tree_
    feat_comment = ("// Feature order: " + ", ".join(feature_names)) if feature_names else ""
    lines = [f"#pragma once", f"// Generated by ml/gsense_ml/train.py on {time.strftime('%Y-%m-%d %H:%M')} -- do not edit.",
             f"// Decision tree on {len(feature_names) if feature_names else 10} node-side features, {n} windows, acc {acc:.3f}.",
             feat_comment,
             f"// Classes (MODEL_CLASS index order): {order}",
             f"#include <stdint.h>", f'#define MODEL_NAME "{name}"', f"#define MODEL_N_NODES {t.node_count}"]
    feat, thr, left, right, cls, pur = [], [], [], [], [], []
    for i in range(t.node_count):
        leaf = t.children_left[i] == -1
        feat.append(-1 if leaf else int(t.feature[i]))
        thr.append(0.0 if leaf else float(t.threshold[i]))
        left.append(-1 if leaf else int(t.children_left[i]))
        right.append(-1 if leaf else int(t.children_right[i]))
        counts = t.value[i][0]
        k = int(np.argmax(counts))
        label = classes[k]
        cls.append(order.index(label) if label in order else 0)
        pur.append(int(round(255 * counts[k] / max(1e-9, counts.sum()))))
    lines.append("static const int8_t  MODEL_FEAT[MODEL_N_NODES]  = { " + ", ".join(map(str, feat)) + " };")
    def cf(v: float) -> str:
        t = f"{float(v):.7g}"
        if "." not in t and "e" not in t and "inf" not in t and "nan" not in t:
            t += ".0"
        return t + "f"
    lines.append("static const float   MODEL_THR[MODEL_N_NODES]   = { " + ", ".join(cf(v) for v in thr) + " };")
    lines.append("static const int16_t MODEL_LEFT[MODEL_N_NODES]  = { " + ", ".join(map(str, left)) + " };")
    lines.append("static const int16_t MODEL_RIGHT[MODEL_N_NODES] = { " + ", ".join(map(str, right)) + " };")
    lines.append("static const uint8_t MODEL_CLASS[MODEL_N_NODES] = { " + ", ".join(map(str, cls)) + " };")
    lines.append("static const uint8_t MODEL_PURITY[MODEL_N_NODES]= { " + ", ".join(map(str, pur)) + " };")
    path.write_text("\n".join(lines) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset", nargs="?", help=".npz from gsense_ml.dataset (or use --db)")
    ap.add_argument("--db", help="lab-station SQLite database (hub/data/gsense.db)")
    ap.add_argument("--sessions", help="comma-separated session ids to use (default all)")
    ap.add_argument("-o", "--out", default="models/latest.pkl")
    ap.add_argument("--model", default="auto", choices=["auto", "hgb", "rf"])
    ap.add_argument("--export-c", help="write the edge decision tree to this header (firmware/csi-node/model_params.h)")
    ap.add_argument("--edge-depth", type=int, default=6)
    ap.add_argument("--report", help="write metrics JSON here")
    ap.add_argument("--name", default="GroundingSun", help="model display name (shown by the hub as meta.name)")
    ap.add_argument("--states4", action="store_true",
                    help="train directly on the 4 product states (absent/present/moving/fall) instead of 7 activities")
    ap.add_argument("--features", default="all", choices=["all", "radar"],
                    help="radar: radar-only feature set (immune to CSI stream warm-up)")
    ap.add_argument("--augment", type=int, default=1,
                    help="augmented copies of every training row (0 = off); fold-internal, test rows untouched. "
                         "1 chosen by sweep: fall recall 0.32->0.38, 4-state macro-F1 +0.013, more copies add nothing")
    ap.add_argument("--trim-lead", type=float, default=2.5,
                    help="seconds after a manual button press to leave unlabelled (getting-into-position time; "
                         "2.5 chosen by sweep: best person-transfer macro-F1, fall recall 0.20->0.32)")
    ap.add_argument("--fall-min-jerk", type=float, default=0.25,
                    help="drop 'fall'-labelled windows below this peak-jerk (same threshold rules.py uses for "
                         "'impulsive') -- a sticky fall label also covers the still seconds before/after the "
                         "fall itself; 0 or negative disables this filter")
    ap.add_argument("--radar-raw", action="store_true",
                    help="rebuild X from raw radar.jsonl per session instead of the DB's frozen feature blobs -- "
                         "needed to pick up radar features added after these sessions were recorded "
                         "(r_gate_spread, r_mov_e_decay). Drops CSI entirely; use with --features radar.")
    ap.add_argument("--fall-min-mov", type=float, default=60.0,
                    help="--radar-raw analogue of --fall-min-jerk: drop 'fall'-labelled windows whose peak radar "
                         "moving energy (r_mov_e_max, 0-100) is below this -- sticky-label stillness, not the fall "
                         "itself; 0 or negative disables this filter")
    ap.add_argument("--binary-fall", action="store_true",
                    help="collapse the target to fall vs other -- presence/absence is left to the rule engine "
                         "(inference.py radar_present), this model only judges fall vs not while someone's present")
    ap.add_argument("--person-map", help="JSON file {session_id: real_person_name} overriding the DB subject field "
                     "-- some sessions share a placeholder subject name despite being different real people, which "
                     "would silently corrupt leave-one-person-out into a near-degenerate split.")
    ap.add_argument("--fall-sessions", help="comma-separated session ids allowed to contribute 'fall'-labelled "
                     "windows (other sessions' fall labels are blanked out); 'other' labels are unaffected and "
                     "still come from every session. Use to drop dead-sensor or otherwise suspect fall clips "
                     "without losing the rest of the dataset for the 'other' class.")
    a = ap.parse_args(argv)
    fall_min_jerk = a.fall_min_jerk if a.fall_min_jerk and a.fall_min_jerk > 0 else None
    fall_min_mov = a.fall_min_mov if a.fall_min_mov and a.fall_min_mov > 0 else None

    if a.radar_raw:
        if not a.db:
            raise SystemExit("--radar-raw needs --db (it reads labels from the DB and raw radar.jsonl from hub/data/sessions)")
        X, y, names, groups, people, t = load_db_radar(a.db, [s for s in a.sessions.split(",") if s] if a.sessions else None,
                                                        trim_lead=a.trim_lead, fall_min_mov=fall_min_mov)
    elif a.db:
        X, y, names, groups, people, t = load_db(a.db, [s for s in a.sessions.split(",") if s] if a.sessions else None,
                                                 trim_lead=a.trim_lead, fall_min_jerk=fall_min_jerk)
    elif a.dataset:
        X, y, names, groups, people, t = load_npz(a.dataset)
    else:
        raise SystemExit("give a dataset .npz or --db")
    if a.person_map:
        override = json.loads(Path(a.person_map).read_text(encoding="utf-8"))
        people = np.array([override.get(g, p) for g, p in zip(groups, people)], dtype=object)
    if a.fall_sessions:
        allowed = set(s for s in a.fall_sessions.split(",") if s)
        drop = (y == "fall") & ~np.isin(groups, list(allowed))
        if drop.any():
            print(f"[train] dropped {int(drop.sum())} 'fall' windows outside --fall-sessions "
                  f"({sorted(set(groups[(y=='fall')]) - allowed)})")
            y = y.copy(); y[drop] = ""
    sys.path.insert(0, str(HUB))
    from gsense.context import augment_matrix, augment_names   # noqa: E402
    Xa = augment_matrix(X, t, groups)         # context over the FULL timeline (matches what live inference sees),
    keep = np.array([bool(v) for v in y])     # then unlabelled / trimmed windows leave the training set
    # sensor-dead windows never reach the model in deployment (Engine consults it
    # only while CSI links are live), so they must not teach it either -- half the
    # fall windows had zero links and the model learned "no signal = fall"
    if a.features != "radar" and "n_links" in names:
        alive = X[:, names.index("n_links")] >= 1
        if (~alive).sum():
            print(f"[train] dropped {int((keep & ~alive).sum())} sensor-dead labelled windows (n_links=0)")
        keep &= alive
    if a.features == "radar" and "n_radars" in names:
        radar_alive = X[:, names.index("n_radars")] >= 1
        if (~radar_alive).sum():
            print(f"[train] dropped {int((keep & ~radar_alive).sum())} radar-dead labelled windows (n_radars=0)")
        keep &= radar_alive
    X, Xa, groups, people, t = X[keep], Xa[keep], groups[keep], people[keep], t[keep]
    y = np.array([str(v) for v in y[keep]])
    ENG4 = {"empty": "absent", "still": "present", "walk": "moving", "run": "moving",
            "sit": "present", "lie": "present", "fall": "fall", "stand": "present"}
    if a.states4:
        y = np.array([ENG4[v] for v in y])
    if a.binary_fall:
        y = np.array(["fall" if v == "fall" else "other" for v in y])
    edge_features = RADAR_EDGE_FEATURES if a.radar_raw else EDGE_FEATURES
    E = edge_matrix(X, names, edge_features)  # edge tree: raw features only (no context buffer on the board)
    names_a = augment_names(names)
    if a.features == "radar":
        keep_f = [i for i, n in enumerate(names_a) if n.split("~")[0].startswith("r_") or n.split("~")[0] == "n_radars"]
        Xa = Xa[:, keep_f]
        names_a = [names_a[i] for i in keep_f]
        print(f"[train] radar-only features: {len(names_a)}")
    labels = sorted(set(y.tolist()))
    yi = np.array([labels.index(v) for v in y])
    report: dict = {"n": int(len(y)), "classes": dict(Counter(y.tolist())), "sessions": sorted(set(groups.tolist())),
                    "features": len(names_a), "model": a.model, "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
    print(f"[train] X={X.shape} classes={report['classes']} sessions={len(report['sessions'])}")

    def make(kind: str):
        if kind == "hgb":
            return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.06, max_leaf_nodes=15,
                                                  l2_regularization=0.5, class_weight="balanced", random_state=0)
        return make_pipeline(StandardScaler(), RandomForestClassifier(400, class_weight="balanced", random_state=0, n_jobs=-1))

    n_people = len(set(people.tolist()))
    chosen = a.model
    if a.model == "auto":
        if n_people >= 2:
            from sklearn.metrics import f1_score
            scores = {}
            for kind in ("hgb", "rf"):
                pk = cross_val_predict(make(kind), Xa, yi, groups=people, cv=LeaveOneGroupOut())
                scores[kind] = f1_score(yi, pk, average="macro")
            chosen = max(scores, key=scores.get)
            report_sel = {k: round(v, 4) for k, v in scores.items()}
            print(f"[train] model auto-selection (leave-one-person-out macro-F1): {report_sel} -> {chosen}")
        else:
            chosen, report_sel = "hgb", {"note": "single person: default hgb"}
    else:
        report_sel = {"forced": chosen}
    clf = make(chosen)
    if a.augment > 0:
        clf = AugmentedClassifier(clf, names_a, copies=a.augment)
    edge = DecisionTreeClassifier(max_depth=a.edge_depth, min_samples_leaf=max(3, len(y) // 200), class_weight="balanced", random_state=0)

    # 앉기·눕기 "동작"은 짧고 끝나면 사람이 방에 머무는 상태라 재실로 합친다
    # (움직임에 넣는 A안과 실측 비교: 사람 전이 4분류 0.696 -> 0.755, macro-F1 0.332 -> 0.491)
    MERGE4 = ({"fall": "낙상", "other": "기타"} if a.binary_fall else
              {"absent": "부재", "present": "재실", "moving": "움직임", "fall": "낙상"} if a.states4 else
              {"empty": "부재", "still": "재실", "walk": "움직임", "run": "움직임",
               "sit": "재실", "lie": "재실", "fall": "낙상", "stand": "재실"})
    n_groups = len(set(groups.tolist()))
    if n_groups >= 2 and len(labels) >= 2:
        cv = GroupKFold(n_splits=min(5, n_groups))
        pred = cross_val_predict(clf, Xa, yi, groups=groups, cv=cv)
        pred_e = cross_val_predict(edge, E, yi, groups=groups, cv=cv)
        print("[train] leave-session-out CV (lab model)")
        print(classification_report(yi, pred, labels=list(range(len(labels))), target_names=labels, zero_division=0))
        cm = confusion_matrix(yi, pred, labels=list(range(len(labels))))
        print(cm)
        report["cv"] = {"accuracy": float(accuracy_score(yi, pred)), "edge_accuracy": float(accuracy_score(yi, pred_e)),
                        "confusion": cm.tolist(), "labels": labels,
                        "report": classification_report(yi, pred, labels=list(range(len(labels))), target_names=labels, zero_division=0, output_dict=True)}
        print(f"[train] edge tree CV accuracy {report['cv']['edge_accuracy']:.3f}")
    else:
        print("[train] single session / class: CV skipped (record at least 2 sessions for an honest estimate)")
        report["cv"] = None
    if n_people >= 2 and len(labels) >= 2:
        proba = cross_val_predict(clf, Xa, yi, groups=people, cv=LeaveOneGroupOut(), method="predict_proba")
        pred_p = np.argmax(proba, axis=1)
        labs4 = sorted(set(MERGE4[l] for l in labels))
        P4 = np.zeros((len(yi), len(labs4)), dtype=np.float64)
        for j, l in enumerate(labels):
            P4[:, labs4.index(MERGE4[l])] += proba[:, j]
        y4 = np.array([labs4.index(MERGE4[l]) for l in y])
        pred4 = np.argmax(P4, axis=1)
        cm4 = confusion_matrix(y4, pred4, labels=list(range(len(labs4))))
        report["cv_person"] = {"model_selection": report_sel, "people": sorted(set(people.tolist())),
                               "accuracy": float(accuracy_score(yi, pred_p)),
                               "report": classification_report(yi, pred_p, labels=list(range(len(labels))), target_names=labels, zero_division=0, output_dict=True),
                               "merged4": {"labels": labs4, "accuracy": float(accuracy_score(y4, pred4)), "confusion": cm4.tolist()}}
        print("[train] leave-one-PERSON-out (honest): 7-class acc %.3f | 4-state acc %.3f" % (
            report["cv_person"]["accuracy"], report["cv_person"]["merged4"]["accuracy"]))
    else:
        report["cv_person"] = None

    clf.fit(Xa, yi)
    edge.fit(E, yi)
    report["train_accuracy"] = float(accuracy_score(yi, clf.predict(Xa)))
    report["edge_train_accuracy"] = float(accuracy_score(yi, edge.predict(E)))
    report["edge_nodes"] = int(edge.tree_.node_count)
    name = f"{a.name}-{time.strftime('%Y%m%d-%H%M')}"
    # ship the fitted inner estimator: augmentation only exists at fit time,
    # and the hub venv must be able to unpickle the bundle without this module
    ship = clf.base_ if isinstance(clf, AugmentedClassifier) else clf
    bundle = {"clf": ship, "feature_names": names_a, "labels": labels,
              "meta": {"name": name, "n": int(len(y)), "sessions": sorted(set(groups.tolist())),
                       "algo": chosen, "context": {"lags": [1, 2, 4], "roll": 8, "hop_s": 0.5},
                       "merge4": MERGE4,
                       "cv": report["cv"] and {"accuracy": report["cv"]["accuracy"]},
                       "cv_person": report["cv_person"] and {"accuracy": report["cv_person"]["accuracy"],
                                                            "merged4_accuracy": report["cv_person"]["merged4"]["accuracy"]}}}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "wb") as f:
        pickle.dump(bundle, f)
    print(f"[train] saved {a.out}  (hub loads it via GS_MODEL or ml/models/latest.pkl)")
    edge_class_order = RADAR_EDGE_CLASSES if a.radar_raw else EDGE_CLASSES
    edge_ok = set(labels) <= set(edge_class_order)   # e.g. --states4 trains on merged Korean labels, not exportable
    if a.export_c and not edge_ok:
        print("[train] edge export skipped (no firmware-vocabulary rows in this mode)")
        a.export_c = None
    if a.export_c:
        out = Path(a.export_c)
        export_c(edge, labels, out, f"edge-tree-{time.strftime('%Y%m%d-%H%M')}", report.get("edge_train_accuracy", 0.0), len(y),
                class_order=edge_class_order, feature_names=[fn for fn, _, _ in edge_features])
        report["export_c"] = str(out)
        print(f"[train] edge tree -> {out} ({edge.tree_.node_count} nodes); rebuild the firmware to use it")
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    main()
