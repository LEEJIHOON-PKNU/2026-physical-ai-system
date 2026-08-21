"""Build a windowed dataset from a recorded hub session + camera labels.

    .venv/bin/python -m gsense_ml.dataset ../hub/data/sessions/<id> [more sessions...] -o data/dataset.npz

For each hop (default 0.5 s) the window [t - 2 s, t] is featurised exactly as
the hub does online (hub/gsense/features.py), and labelled with the majority
camera activity inside the window.  Windows without a label are dropped.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

HUB = Path(__file__).resolve().parents[2] / "hub"
sys.path.insert(0, str(HUB))
from gsense import features as F            # noqa: E402
from gsense import protocol as P            # noqa: E402
from gsense.store import iter_session_csi, load_jsonl   # noqa: E402

LABEL_MAP = {  # camera activity -> training class
    "empty": "empty", "standing": "stand", "sitting": "sit", "walking": "walk", "lying": "lie",
    "lying_bed": "lie", "lying_floor": "fall", "fall": "fall", "transition": None,
}


def load_session(d: Path):
    links: dict[str, list] = defaultdict(list)
    for t, h, payload in iter_session_csi(d):
        amp = np.abs(P.csi_complex(payload, bool(h.flags & P.FLAG_FIRST_WORD_INVALID)))
        links[h.link].append((t, amp, h.rssi))
    radar: dict[int, list] = defaultdict(list)
    for r in load_jsonl(d / "radar.jsonl"):
        radar[int(r["node"])].append(r)
    labels = load_jsonl(d / "labels.jsonl")
    return links, radar, labels


def window_label(labels: list[dict], t0: float, t1: float) -> str | None:
    acts = [LABEL_MAP.get(l.get("label") or l.get("activity"), None) for l in labels if t0 <= l["t"] <= t1]
    acts = [a for a in acts if a]
    if not acts:
        return None
    return Counter(acts).most_common(1)[0][0]


def build(session_dirs: list[Path], window_s: float = 2.0, hop_s: float = 0.5):
    X, y, names, meta = [], [], None, []
    for d in session_dirs:
        links, radar, labels = load_session(d)
        if not labels:
            print(f"[dataset] {d.name}: no labels.jsonl, skipped"); continue
        # make per-link arrays
        arr = {}
        for k, rows in links.items():
            rows.sort(key=lambda r: r[0])
            ts = np.array([r[0] for r in rows]); rs = np.array([r[2] for r in rows], dtype=np.float32)
            nb = Counter(r[1].size for r in rows).most_common(1)[0][0]
            keep = [i for i, r in enumerate(rows) if r[1].size == nb]
            arr[k] = (ts[keep], np.stack([rows[i][1] for i in keep]), rs[keep])
        t_min = min(v[0][0] for v in arr.values()) if arr else labels[0]["t"]
        t_max = max(v[0][-1] for v in arr.values()) if arr else labels[-1]["t"]
        t = t_min + window_s
        n_win = 0
        while t <= t_max:
            lf = {}
            for k, (ts, amps, rs) in arr.items():
                i0, i1 = np.searchsorted(ts, t - window_s), np.searchsorted(ts, t)
                if i1 - i0 >= 8:
                    lf[k] = F.link_features(ts[i0:i1], amps[i0:i1], rs[i0:i1], window_s)
            rf = {}
            for nid, rows in radar.items():
                frames = [r for r in rows if t - window_s <= r["t"] <= t]
                if frames:
                    rf[nid] = F.radar_features(frames)
            lab = window_label(labels, t - window_s, t)
            if lab is not None and (lf or rf):
                x, names = F.fuse(lf, rf)
                X.append(x); y.append(lab); meta.append({"session": d.name, "t": t}); n_win += 1
            t += hop_s
        print(f"[dataset] {d.name}: {n_win} windows, links={list(arr)}, radars={list(radar)}")
    if not X:
        raise SystemExit("no windows built")
    return np.stack(X), np.array(y), names, meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sessions", nargs="+")
    ap.add_argument("-o", "--out", default="data/dataset.npz")
    ap.add_argument("--window", type=float, default=2.0)
    ap.add_argument("--hop", type=float, default=0.5)
    a = ap.parse_args()
    X, y, names, meta = build([Path(s) for s in a.sessions], a.window, a.hop)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(a.out, X=X, y=y, feature_names=np.array(names), meta=np.array([json.dumps(m) for m in meta]))
    print(f"[dataset] {X.shape} -> {a.out}; classes: {dict(Counter(y.tolist()))}")


if __name__ == "__main__":
    main()
