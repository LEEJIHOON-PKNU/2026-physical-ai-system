import math
import time

import numpy as np

from gsense import features as F
from gsense import protocol as P
from gsense.inference import Engine
from gsense.store import Store


def synth(store: Store, seconds: float, motion: float, t0: float, hz: float = 50, bins: int = 64):
    rng = np.random.default_rng(0)
    k = np.arange(bins)
    base = 40 + 20 * np.sin(k / bins * 6)
    n = int(seconds * hz)
    for i in range(n):
        t = t0 + i / hz
        amp = base + motion * 15 * np.sin(2 * math.pi * 1.5 * t + k * 0.2) + rng.normal(0, 1 + 3 * motion, bins)
        re = np.clip(amp, -127, 127).astype(np.int8)
        im = np.zeros(bins, dtype=np.int8)
        raw = np.empty(bins * 2, dtype=np.int8); raw[0::2] = im; raw[1::2] = re
        d = P.build_datagram({"type": P.TYPE_CSI, "node_id": 2, "flags": P.FLAG_SRC_IS_NODE, "seq": i,
                              "src_mac": "AA:BB:CC:00:00:01", "src_node_id": 1, "bb_format": 2}, raw.tobytes())
        store.ingest(d, ("127.0.0.1", 1), t=t)


def test_features_separate_motion():
    s_still, s_walk = Store(), Store()
    t0 = time.time()
    synth(s_still, 3, 0.0, t0); synth(s_walk, 3, 1.0, t0)
    lb1 = s_still.links["n1->n2"]; lb2 = s_walk.links["n1->n2"]
    ts1, a1 = lb1.window(2.0); ts2, a2 = lb2.window(2.0)
    f1 = F.link_features(ts1, a1); f2 = F.link_features(ts2, a2)
    assert f2[0] > f1[0] * 2, (f1[0], f2[0])


def test_engine_states():
    store = Store()
    eng = Engine(store, window_s=2.0)
    t0 = time.time() - 10
    synth(store, 3, 0.0, t0)
    st = eng.step(t0 + 3)
    assert st.state == "absent"
    synth(store, 3, 1.0, t0 + 3)
    st = eng.step(t0 + 6)
    assert st.state == "moving", st


def test_radar_features():
    frames = [{"state": 2, "mov_cm": 0, "mov_e": 5, "stat_cm": 150, "stat_e": 60, "det_cm": 150,
               "gates_m": [0] * 9, "gates_s": [0, 0, 60, 10, 0, 0, 0, 0, 0]}] * 10
    f = F.radar_features(frames)
    assert f[0] == 2 and f[4] == 60 and f[22] == 60
