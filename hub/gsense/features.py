"""CSI / radar feature extraction used both online (hub) and offline (ml/).

Keep this file dependency-light (numpy only) and deterministic: the training
pipeline imports it so that the model sees exactly what the hub computes.
"""
from __future__ import annotations

import numpy as np

EPS = 1e-6

FEATURE_NAMES = [
    "csi_motion_index",      # mean normalised temporal std across selected bins
    "csi_motion_p90",        # 90th percentile of per-bin normalised std
    "csi_mean_amp",          # mean |H| (link gain)
    "csi_amp_trend",         # slope of mean amplitude over the window (drift / approach)
    "csi_spec_lf",           # spectral energy 0.3-2 Hz (breathing/slow sway)
    "csi_spec_mf",           # 2-8 Hz (walking / limb motion)
    "csi_spec_hf",           # >8 Hz (fast motion / fall)
    "csi_peak_jerk",         # max frame-to-frame delta (impulsive motion)
    "csi_corr_lag1",         # temporal autocorrelation of the motion envelope
    "csi_rate_hz",           # packets per second in the window (quality)
    "csi_rssi_std",          # RSSI jitter
]


def select_bins(amps: np.ndarray, keep_frac: float = 0.5) -> np.ndarray:
    """Indices of the most informative subcarriers (NBVI-style: variance / mean).

    Guard bins and nulls have ~zero amplitude and are excluded first.
    """
    if amps.ndim != 2 or amps.shape[0] < 4:
        return np.arange(amps.shape[-1]) if amps.ndim == 2 else np.arange(0)
    mean = amps.mean(axis=0)
    valid = mean > (0.05 * mean.max() + EPS)
    idx = np.flatnonzero(valid)
    if idx.size == 0:
        return np.arange(amps.shape[1])
    nbvi = amps[:, idx].std(axis=0) / (mean[idx] + EPS)
    k = max(4, int(idx.size * keep_frac))
    order = np.argsort(nbvi)[::-1][:k]
    return np.sort(idx[order])


def link_features(times: np.ndarray, amps: np.ndarray, rssi: np.ndarray | None = None,
                  window_s: float = 2.0) -> np.ndarray:
    """One feature vector (len(FEATURE_NAMES)) for one link window."""
    f = np.zeros(len(FEATURE_NAMES), dtype=np.float32)
    T = amps.shape[0] if amps.ndim == 2 else 0
    if T < 8:
        return f
    idx = select_bins(amps)
    a = amps[:, idx].astype(np.float32)
    mean = a.mean(axis=0) + EPS
    norm = a / mean                                    # per-bin normalised amplitude
    std = norm.std(axis=0)
    f[0] = std.mean()
    f[1] = np.percentile(std, 90)
    f[2] = amps.mean()
    env = norm.mean(axis=1)                             # motion envelope over time
    t = times - times[0]
    if t[-1] > 0:
        f[3] = np.polyfit(t, env, 1)[0]
    # spectrum of the envelope (resampled to uniform grid)
    fs = T / max(window_s, (t[-1] if t[-1] > 0 else window_s))
    if T >= 16:
        tu = np.linspace(0, t[-1], T)
        eu = np.interp(tu, t, env) - env.mean()
        spec = np.abs(np.fft.rfft(eu * np.hanning(T))) ** 2
        freqs = np.fft.rfftfreq(T, d=1.0 / max(fs, 1.0))
        tot = spec.sum() + EPS
        f[4] = spec[(freqs >= 0.3) & (freqs < 2)].sum() / tot
        f[5] = spec[(freqs >= 2) & (freqs < 8)].sum() / tot
        f[6] = spec[freqs >= 8].sum() / tot
    d = np.abs(np.diff(norm, axis=0)).mean(axis=1)
    f[7] = d.max() if d.size else 0
    if env.size > 2:
        e0 = env[:-1] - env.mean(); e1 = env[1:] - env.mean()
        f[8] = float((e0 * e1).sum() / (np.sqrt((e0 * e0).sum() * (e1 * e1).sum()) + EPS))
    f[9] = fs
    if rssi is not None and len(rssi) > 1:
        f[10] = float(np.std(rssi))
    return f


RADAR_FEATURE_NAMES = [
    "r_state", "r_mov_cm", "r_mov_e", "r_stat_cm", "r_stat_e", "r_det_cm",
    "r_mov_e_mean", "r_mov_e_max", "r_stat_e_mean", "r_mov_cm_std", "r_presence_frac",
] + [f"r_gm{i}" for i in range(9)] + [f"r_gs{i}" for i in range(9)] + ["r_gate_spread", "r_mov_e_decay"]

GATE_ACTIVE_THRESHOLD = 40.0   # per-gate moving energy counted as "this gate saw someone" (0..100 scale)
_I_GM = 11                     # RADAR_FEATURE_NAMES layout: [0:11) scalars, [11:20) gm, [20:29) gs, then 2 more
_I_GS = 20
_I_SPREAD = 29
_I_DECAY = 30


def radar_features(frames: list[dict]) -> np.ndarray:
    """Window of radar dicts (protocol.Radar.as_dict) -> feature vector."""
    f = np.zeros(len(RADAR_FEATURE_NAMES), dtype=np.float32)
    if not frames:
        return f
    last = frames[-1]
    f[0] = last.get("state", 0); f[1] = last.get("mov_cm", 0); f[2] = last.get("mov_e", 0)
    f[3] = last.get("stat_cm", 0); f[4] = last.get("stat_e", 0); f[5] = last.get("det_cm", 0)
    me = np.array([x.get("mov_e", 0) for x in frames], dtype=np.float32)
    se = np.array([x.get("stat_e", 0) for x in frames], dtype=np.float32)
    mc = np.array([x.get("mov_cm", 0) for x in frames], dtype=np.float32)
    st = np.array([x.get("state", 0) for x in frames], dtype=np.float32)
    f[6] = me.mean(); f[7] = me.max(); f[8] = se.mean(); f[9] = mc.std(); f[10] = (st > 0).mean()
    gm = np.array([x.get("gates_m", [0] * 9)[:9] for x in frames], dtype=np.float32)
    gs = np.array([x.get("gates_s", [0] * 9)[:9] for x in frames], dtype=np.float32)
    if gm.size:
        f[_I_GM:_I_GM + 9] = gm.mean(axis=0)[:9]
        # how many distance gates saw real movement in this window (one node's own
        # frame): walking/running cross several gates even in 2 s, a fall stays put.
        # context.py's rolling max over ~4 s turns this into "kept finding new gates"
        # vs "stuck at one" without needing a longer window here.
        f[_I_SPREAD] = float((gm.max(axis=0) > GATE_ACTIVE_THRESHOLD).sum())
    if gs.size:
        f[_I_GS:_I_GS + 9] = gs.mean(axis=0)[:9]
    if me.size >= 4:
        half = me.size // 2
        # positive = energy was higher in the first half of the window than the second --
        # the "impact then quiet" shape, not just "quiet" or "still moving".
        f[_I_DECAY] = float(me[:half].mean() - me[half:].mean())
    return f


def fuse(link_feats: dict[str, np.ndarray], radar_feats: dict[int, np.ndarray]) -> tuple[np.ndarray, list[str]]:
    """Aggregate per-link and per-node features into one room-level vector.

    Links come and go, so we use order-free statistics (max / mean) over links
    rather than concatenating a fixed link layout.
    """
    names: list[str] = []
    out: list[float] = []
    if link_feats:
        L = np.stack(list(link_feats.values()))
        for i, n in enumerate(FEATURE_NAMES):
            out += [float(L[:, i].max()), float(L[:, i].mean())]
            names += [f"{n}_max", f"{n}_mean"]
    else:
        for n in FEATURE_NAMES:
            out += [0.0, 0.0]; names += [f"{n}_max", f"{n}_mean"]
    out.append(float(len(link_feats))); names.append("n_links")
    if radar_feats:
        R = np.stack(list(radar_feats.values()))
        for i, n in enumerate(RADAR_FEATURE_NAMES):
            out += [float(R[:, i].max()), float(R[:, i].mean())]
            names += [f"{n}_max", f"{n}_mean"]
    else:
        for n in RADAR_FEATURE_NAMES:
            out += [0.0, 0.0]; names += [f"{n}_max", f"{n}_mean"]
    out.append(float(len(radar_feats))); names.append("n_radars")
    return np.asarray(out, dtype=np.float32), names
