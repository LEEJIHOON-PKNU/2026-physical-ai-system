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
  * model auto-selection (--model auto): the zoo shortlist (gsense_ml.zoo
    DEFAULT_AUTO) is raced by leave-one-person-out macro-F1 on this very
    dataset; --model <name> picks any zoo candidate (rf, et, hgb, logreg, svm,
    mlp, dnn, tcn) -- see gsense_ml.bench for the full comparison
  * 4-state view: the 7-class probabilities also merge into the product's
    부재/재실/움직임/낙상 decision (meta.merge4), reported alongside
The board's edge tree keeps the raw 10 features (no context buffer there).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pickle
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
from dataclasses import dataclass
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import GroupKFold, LeaveOneGroupOut, cross_val_predict
from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.tree import DecisionTreeClassifier

from . import zoo

HUB = Path(__file__).resolve().parents[2] / "hub"
sys.path.insert(0, str(HUB))

# product view of the 7 activities (hub state4): 앉기·눕기 "동작"은 짧고 끝나면 사람이 방에 머무는
# 상태라 재실로 합친다 (움직임에 넣는 A안과 실측 비교: 사람 전이 4분류 0.696 -> 0.755, macro-F1 0.332 -> 0.491)
MERGE4 = {"empty": "부재", "still": "재실", "walk": "움직임", "run": "움직임",
          "sit": "재실", "lie": "재실", "fall": "낙상", "stand": "재실"}
ENG4 = {"empty": "absent", "still": "present", "walk": "moving", "run": "moving",
        "sit": "present", "lie": "present", "fall": "fall", "stand": "present"}
MERGE4_STATES = {"absent": "부재", "present": "재실", "moving": "움직임", "fall": "낙상"}

# feature views: which raw (pre-context) columns a model may see
VIEWS = {
    "all":   lambda n: True,
    "csi":   lambda n: n.startswith("csi_") or n == "n_links" or n.startswith("v_"),
    "radar": lambda n: n.startswith("r_") or n == "n_radars",
}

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
EDGE_CLASSES = ["empty", "still", "walk", "run", "lie", "sit", "fall"]      # edge::CLS_* order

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


# Label rules, chosen by `gsense_ml.bench --label-sweep` on the real data (ml/models/LABEL_SWEEP.md):
#   * quick captures have a countdown before the press, so the action is already under way
#     at the press: trimming 2.5 s cut the fall itself (motion peaks 1-3.5 s after the press)
#   * a fall press used to stay "fall" until the next press, so the seconds of lying still on
#     the mat taught the model "fall = stillness" (person-transfer 4-state F1 0.43 -> 0.54,
#     fall recall 0.18 -> 0.36, fall precision 0.45 -> 0.98 once capped)
# older rows / protocol steps spelled "standing still" as `stand`; it is the `still` class
LEGACY_LABELS = {"stand": "still", "standing": "still"}
TRIM_LEAD = 1.0          # seconds after a press left unlabelled
FALL_SPAN = 4.0          # seconds a 'fall' press stays "fall"; later windows unlabelled
# 한 번의 낙상 버튼이 이보다 오래 이어진 녹화는 통째로 뺀다. 사람은 80초 동안
# 넘어져 있지 않다 -- 버튼을 눌러 놓고 켜 둔 것이고, 넘어진 시점이 언제인지
# 신호와 맞출 방법이 없다. 그런 구간의 움직임 지수 중앙값은 빈 방과 같았고
# (0.218 vs 0.216), 그래서 모델이 "낙상 = 조용한 신호" 를 배웠다.
# 근거와 대상 목록은 `python -m gsense_ml.audit` 가 뽑아 준다.
FALL_PRESS_MAX_S = 20.0
FALL_MIN_JERK = None     # legacy filter; in real data every class exceeds 0.25 so it only removed dead windows


def load_db(path: str, sessions: list[str] | None, trim_lead: float = TRIM_LEAD, fall_min_jerk: float | None = FALL_MIN_JERK,
            fall_span: float | None = FALL_SPAN):
    """Load windows and, for manually labelled sessions, REBUILD the labels from
    the button-press timeline (stored rows in gsense.db stay untouched):
      * a press labels every window from press+trim_lead until the next press or
        the session end -- recovering the tails the old 3 s expiry dropped
        (incl. the unlabelled empty-room windows of the 빈방 sessions)
      * the first trim_lead seconds after a press are unlabelled: without a
        countdown they contain "getting into position", not the labelled action
      * a 'fall' press labels only its first fall_span seconds: the fall is a
        2-3 s event, what follows is lying still on the mat and must not teach
        the model "fall = stillness" (those windows are left unlabelled)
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
    y = np.array([LEGACY_LABELS.get(str(v), str(v)) for v in y], dtype=object)
    presses = {sid: [(tp, LEGACY_LABELS.get(lab, lab)) for tp, lab in ev] for sid, ev in presses.items()}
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
            if new == "fall" and fall_span is not None and ti > prev[0] + fall_span:
                new = ""                       # post-fall stillness, not the fall
            old = y[i]
            if new and not old:
                recovered += 1
            elif old and not new:
                trimmed += 1
            y[i] = new
    if recovered or trimmed:
        print(f"[train] manual-label rebuild (lead trim {trim_lead}s, fall span {fall_span}s): "
              f"+{recovered} tail windows recovered, -{trimmed} lead/post-fall windows unlabelled")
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
    # 낙상 버튼을 켜 둔 채 오래 녹화한 세션의 fall 라벨을 뺀다 (다른 클래스는 그대로).
    dropped_sessions = []
    for sid in {str(g) for g in groups}:
        m = groups == sid
        if not (y[m] == "fall").any():
            continue
        if float(t[m].max() - t[m].min()) > FALL_PRESS_MAX_S:
            y[m & (y == "fall")] = ""
            dropped_sessions.append(sid)
    if dropped_sessions:
        print(f"[train] dropped 'fall' labels from {len(dropped_sessions)} long-press sessions "
              f"(>{FALL_PRESS_MAX_S:.0f}s on one press; see gsense_ml.audit): {', '.join(sorted(dropped_sessions)[:4])}"
              + (" ..." if len(dropped_sessions) > 4 else ""))
    people = np.array([subj.get(g) or g for g in groups])   # person for honest CV; falls back to session id
    return X, y, names, groups, people, t


def load_npz(path: str):
    z = np.load(path, allow_pickle=False)
    X, y, names = z["X"], z["y"], list(z["feature_names"])
    y = np.array([LEGACY_LABELS.get(str(v), str(v)) for v in y])
    meta = [json.loads(m) for m in z["meta"]]
    groups = np.array([m["session"] for m in meta])
    # curate.py 가 쓴 npz 는 사람도 같이 들고 있다.  없으면 예전처럼 세션을 사람 자리에 쓴다.
    people = np.array([str(m.get("person") or m["session"]) for m in meta])
    t = np.array([float(m.get("t", i)) for i, m in enumerate(meta)])
    return X, y, names, groups, people, t


@dataclass
class Data:
    """Every window of the timeline (labelled or not) so temporal context can be
    built exactly as live inference sees it; `mask()` then picks the training rows."""
    X: np.ndarray
    y: np.ndarray
    names: list[str]
    groups: np.ndarray
    people: np.ndarray
    t: np.ndarray

    def mask(self, view: str = "all") -> np.ndarray:
        keep = np.array([bool(v) for v in self.y])
        # sensor-dead windows never reach a CSI model in deployment (Engine consults it only
        # while CSI links are live), so they must not teach it either -- half the old fall
        # windows had zero links and the model learned "no signal = fall"
        if view != "radar" and "n_links" in self.names:
            keep &= self.X[:, self.names.index("n_links")] >= 1
        return keep


def load_data(db: str | None = None, npz: str | None = None, sessions: list[str] | None = None,
              trim_lead: float = TRIM_LEAD, fall_min_jerk: float | None = FALL_MIN_JERK, fall_span: float | None = FALL_SPAN) -> Data:
    if db:
        X, y, names, groups, people, t = load_db(db, sessions, trim_lead=trim_lead, fall_min_jerk=fall_min_jerk, fall_span=fall_span)
    elif npz:
        X, y, names, groups, people, t = load_npz(npz)
    else:
        raise SystemExit("give a dataset .npz or --db")
    return Data(X, np.array([str(v) for v in y], dtype=object), list(names), np.asarray(groups), np.asarray(people), np.asarray(t, dtype=float))


def make_input(d: Data, view: str = "all", kind: str = "context") -> tuple[np.ndarray, list[str]]:
    """Model input for every row of the timeline: feature view -> temporal expansion.
    kind: context (lags + rolling, zoo default) | sequence (last SEQ raw rows) | raw."""
    from gsense.context import SEQ, augment_matrix, augment_names, sequence_matrix, sequence_names   # noqa: E402
    idx = [i for i, n in enumerate(d.names) if VIEWS[view](n)]
    Xv = d.X[:, idx]
    names_v = [d.names[i] for i in idx]
    if kind == "context":
        return augment_matrix(Xv, d.t, d.groups), augment_names(names_v)
    if kind == "sequence":
        return sequence_matrix(Xv, d.t, d.groups, SEQ), sequence_names(names_v, SEQ)
    if kind == "raw":
        return Xv.astype(np.float32), names_v
    raise ValueError(kind)


def make_bundle(clf, names_in: list[str], labels: list[str], name: str, kind: str, n: int, sessions: list[str],
                algo: str, merge4: dict, cv: dict | None, cv_person: dict | None) -> dict:
    """What the hub loads (ModelBundle). Only the shippable estimator goes in: no augmentation
    wrapper, no torch."""
    from gsense.context import LAGS, ROLL, SEQ   # noqa: E402
    return {"clf": zoo.shippable(clf), "feature_names": list(names_in), "labels": list(labels),
            "meta": {"name": name, "n": int(n), "sessions": sessions, "algo": algo,
                     "context": {"lags": list(LAGS), "roll": ROLL, "hop_s": 0.5} if kind == "context" else None,
                     "sequence": SEQ if kind == "sequence" else None,
                     "merge4": merge4,
                     "cv": cv and {"accuracy": cv["accuracy"]},
                     "cv_person": cv_person and {"accuracy": cv_person["accuracy"],
                                                 "merged4_accuracy": cv_person["merged4"]["accuracy"]}}}


def edge_matrix(X: np.ndarray, names: list[str]) -> np.ndarray:
    idx = {n: i for i, n in enumerate(names)}
    E = np.zeros((X.shape[0], len(EDGE_FEATURES)), dtype=np.float32)
    for j, (_, src, scale) in enumerate(EDGE_FEATURES):
        if src in idx:
            E[:, j] = X[:, idx[src]] * scale
    return E


def export_c(tree: DecisionTreeClassifier, classes: list[str], path: Path, name: str, acc: float, n: int) -> None:
    t = tree.tree_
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
        cls.append(EDGE_CLASSES.index(label) if label in EDGE_CLASSES else 0)
        pur.append(int(round(255 * counts[k] / max(1e-9, counts.sum()))))

    # The node reports MODEL_NAME, so it has to say WHICH tree is running -- but it used to
    # say when it was generated, which changes on every rerun even when the tree comes out
    # byte-identical, and puts a date stamp in a committed file.  Derive it from the tree
    # instead: same tree, same name; different tree, different name.
    digest = hashlib.sha1(repr((feat, thr, left, right, cls)).encode()).hexdigest()[:6]
    lines = ["#pragma once", "// Generated by ml/gsense_ml/train.py -- do not edit.",
             f"// Decision tree on the 10 node-side features (edge_model.h), {n} windows, acc {acc:.3f}.",
             "#include <stdint.h>", f'#define MODEL_NAME "{name}-{n}w-{digest}"',
             f"#define MODEL_N_NODES {t.node_count}"]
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
    ap.add_argument("--model", default="auto", choices=["auto"] + list(zoo.MODELS),
                    help="auto = race the zoo shortlist by leave-one-person-out macro-F1; or any zoo name "
                         "(rf, et, hgb, logreg, svm, mlp, dnn, tcn -- see gsense_ml.zoo)")
    ap.add_argument("--export-c", help="write the edge decision tree to this header (firmware/csi-node/model_params.h)")
    ap.add_argument("--edge-depth", type=int, default=6)
    ap.add_argument("--report", help="write metrics JSON here")
    ap.add_argument("--name", default="GroundingSun", help="model display name (shown by the hub as meta.name)")
    ap.add_argument("--states4", action="store_true",
                    help="train directly on the 4 product states (absent/present/moving/fall) instead of 7 activities")
    ap.add_argument("--features", default="all", choices=list(VIEWS),
                    help="radar: radar-only feature set (immune to CSI stream warm-up); csi: CSI + vitals only")
    ap.add_argument("--augment", type=int, default=1,
                    help="augmented copies of every training row (0 = off); fold-internal, test rows untouched. "
                         "1 chosen by sweep: fall recall 0.32->0.38, 4-state macro-F1 +0.013, more copies add nothing")
    ap.add_argument("--trim-lead", type=float, default=TRIM_LEAD,
                    help="seconds after a manual button press to leave unlabelled (getting-into-position time). "
                         "Default tuned by `gsense_ml.bench --label-sweep` on the real data")
    ap.add_argument("--fall-span", type=float, default=FALL_SPAN,
                    help="a 'fall' press labels only its first N seconds (the fall itself); later windows are "
                         "lying still on the mat and stay unlabelled. 0 or negative = until the next press")
    ap.add_argument("--fall-min-jerk", type=float, default=FALL_MIN_JERK or 0.0,
                    help="drop 'fall' windows below this peak-jerk. Off by default: in the real data every class "
                         "exceeds 0.25 (jerk measures link noise, not impacts), so the old filter only removed dead windows")
    a = ap.parse_args(argv)
    fall_min_jerk = a.fall_min_jerk if a.fall_min_jerk and a.fall_min_jerk > 0 else None
    fall_span = a.fall_span if a.fall_span and a.fall_span > 0 else None

    d = load_data(a.db, a.dataset, [s for s in a.sessions.split(",") if s] if a.sessions else None,
                  trim_lead=a.trim_lead, fall_min_jerk=fall_min_jerk, fall_span=fall_span)
    kind = zoo.input_kind(a.model) if a.model != "auto" else "context"
    Xa_full, names_a = make_input(d, a.features, kind)   # context over the FULL timeline (what live inference sees),
    keep = d.mask(a.features)                             # then unlabelled / trimmed / sensor-dead windows leave the set
    labelled = np.array([bool(v) for v in d.y])
    if (labelled & ~keep).sum():
        print(f"[train] dropped {int((labelled & ~keep).sum())} sensor-dead labelled windows (n_links=0)")
    X, Xa, groups, people, t = d.X[keep], Xa_full[keep], d.groups[keep], d.people[keep], d.t[keep]
    names = d.names
    y = np.array([str(v) for v in d.y[keep]])
    if a.states4:
        y = np.array([ENG4[v] for v in y])
    E = edge_matrix(X, names)                 # edge tree: raw features only (no context buffer on the board)
    if a.features != "all":
        print(f"[train] {a.features}-only features: {len(names_a)} ({kind})")
    labels = sorted(set(y.tolist()))
    yi = np.array([labels.index(v) for v in y])
    report: dict = {"n": int(len(y)), "classes": dict(Counter(y.tolist())), "sessions": sorted(set(groups.tolist())),
                    "features": len(names_a), "model": a.model,
                    "label_rules": {"trim_lead": a.trim_lead, "fall_span": fall_span, "fall_min_jerk": fall_min_jerk}}
    print(f"[train] X={X.shape} classes={report['classes']} sessions={len(report['sessions'])}")

    make = zoo.make

    n_people = len(set(people.tolist()))
    chosen = a.model
    if a.model == "auto":
        if n_people >= 2:
            from sklearn.metrics import f1_score
            scores = {}
            for cand in [c for c in zoo.DEFAULT_AUTO if c in zoo.available()]:
                pk = cross_val_predict(make(cand), Xa, yi, groups=people, cv=LeaveOneGroupOut())
                scores[cand] = f1_score(yi, pk, average="macro")
            chosen = max(scores, key=scores.get)
            report_sel = {k: round(v, 4) for k, v in scores.items()}
            print(f"[train] model auto-selection (leave-one-person-out macro-F1): {report_sel} -> {chosen}")
        else:
            chosen, report_sel = zoo.DEFAULT, {"note": f"single person: default {zoo.DEFAULT}"}
    else:
        report_sel = {"forced": chosen}
    clf = make(chosen)
    if a.augment > 0:
        clf = AugmentedClassifier(clf, names_a, copies=a.augment)
    edge = DecisionTreeClassifier(max_depth=a.edge_depth, min_samples_leaf=max(3, len(y) // 200), class_weight="balanced", random_state=0)

    merge4 = MERGE4_STATES if a.states4 else MERGE4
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
        labs4 = sorted(set(merge4[l] for l in labels))
        P4 = np.zeros((len(yi), len(labs4)), dtype=np.float64)
        for j, l in enumerate(labels):
            P4[:, labs4.index(merge4[l])] += proba[:, j]
        y4 = np.array([labs4.index(merge4[l]) for l in y])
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
    # The name is what the hub shows for "which model is running", so it has to identify the
    # model -- but it used to identify the CLOCK.  Every retrain then rewrote a 9 MB tracked
    # binary even when the forest came out identical (the estimators are seeded).  A digest of
    # the shipped estimator does the same job and stays put when nothing changed.
    build = hashlib.sha1(pickle.dumps(zoo.shippable(clf), protocol=4)
                         + repr((labels, names_a)).encode()).hexdigest()[:8]
    name = f"{a.name}-{chosen}-{len(y)}w-{build}"
    report["build"] = build
    # ship the fitted inner estimator: augmentation only exists at fit time, torch only
    # at training time, and the hub venv must unpickle the bundle without either
    bundle = make_bundle(clf, names_a, labels, name, kind, len(y), sorted(set(groups.tolist())), chosen, merge4,
                         report["cv"], report["cv_person"])
    report["algo"] = chosen
    report["input"] = kind
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "wb") as f:
        pickle.dump(bundle, f)
    print(f"[train] saved {a.out}  (hub loads it via GS_MODEL or ml/models/latest.pkl)")
    edge_ok = set(labels) <= set(EDGE_CLASSES)   # e.g. --states4 trains on merged Korean labels, not exportable
    if a.export_c and not edge_ok:
        print("[train] edge export skipped (no firmware-vocabulary rows in this mode)")
        a.export_c = None
    if a.export_c:
        out = Path(a.export_c)
        export_c(edge, labels, out, "edge", report.get("edge_train_accuracy", 0.0), len(y))
        report["export_c"] = str(out)
        print(f"[train] edge tree -> {out} ({edge.tree_.node_count} nodes); rebuild the firmware to use it")
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == "__main__":
    main()
