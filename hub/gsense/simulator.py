"""Fake csi-nodes for development without hardware.

    python -m gsense.simulator --nodes 3 --hz 50 --scenario walk

Emits UDP datagrams in the exact firmware format: per-link CSI (64 or 242
bins), radar frames at 10 Hz and stats at 0.5 Hz.  Scenarios shape the
statistics so the rule engine and dashboards have something to show:
    empty   static channel + noise, radar state 0
    still   person present: radar static energy, tiny CSI breathing ripple
    walk    periodic 1.5 Hz motion, radar moving energy
    fall    walk -> impulse -> still on floor (radar static, low energy)
"""
from __future__ import annotations

import argparse
import math
import random
import socket
import time

import numpy as np

from . import protocol as P


def make_csi(bins: int, t: float, motion: float, rng: np.random.Generator) -> bytes:
    k = np.arange(bins)
    base = 40 + 25 * np.sin(k / bins * 2 * math.pi * 1.3 + 0.7) + 10 * np.cos(k / bins * 7.1)
    ripple = motion * 18 * np.sin(2 * math.pi * 1.5 * t + k * 0.21) * (0.5 + 0.5 * np.sin(k * 0.05))
    amp = base + ripple + rng.normal(0, 1.0 + 4 * motion, bins)
    phase = rng.uniform(-math.pi, math.pi, bins)
    re = np.clip(amp * np.cos(phase), -127, 127).astype(np.int8)
    im = np.clip(amp * np.sin(phase), -127, 127).astype(np.int8)
    out = np.empty(bins * 2, dtype=np.int8)
    out[0::2] = im; out[1::2] = re
    return out.tobytes()


def scenario_vital(name: str, t: float) -> tuple[float, float, float, float, int]:
    """-> (bpm, conf, cadence_hz, periodicity, still_s) the node would report (v0.5)."""
    if name == "empty":
        return 0.0, 0.0, 0.0, 0.0, 255
    if name == "still":
        return 15.0 + 0.5 * math.sin(t / 30), 0.85, 0.0, 0.0, min(255, int(t))
    if name == "walk":
        return 0.0, 0.0, 1.8 + 0.2 * math.sin(t * 0.5), 0.9, 0
    if name == "fall":
        cyc = t % 40.0
        if cyc < 12:
            return 0.0, 0.0, 1.7, 0.85, 0
        if cyc < 13.5:
            return 0.0, 0.0, 0.0, 0.0, 0
        return (13.0, 0.7, 0.0, 0.0, int(cyc - 13.5)) if cyc > 33.5 else (0.0, 0.0, 0.0, 0.0, int(cyc - 13.5))
    if name == "mixed":
        cyc = t % 90.0
        if cyc < 20: return scenario_vital("empty", t)
        if cyc < 40: return scenario_vital("walk", t)
        if cyc < 60: return scenario_vital("still", t)
        return scenario_vital("fall", t - 60 + 12)
    return 0.0, 0.0, 0.0, 0.0, 0


def scenario_motion(name: str, t: float) -> tuple[float, int, int, int, int]:
    """-> (csi_motion 0..1, radar_state, mov_e, stat_e, dist_cm)"""
    if name == "empty":
        return 0.0, 0, 0, 0, 0
    if name == "still":
        return 0.03, 2, 5, 60, 180
    if name == "walk":
        return 0.6 + 0.3 * math.sin(t * 0.7), 1, 80, 20, int(200 + 100 * math.sin(t * 0.3))
    if name == "fall":
        cyc = t % 40.0
        if cyc < 12:
            return 0.6, 1, 75, 20, 220
        if cyc < 13.5:
            return 1.0, 3, 100, 40, 150          # impulse
        return 0.02, 2, 3, 45, 150               # lying still
    if name == "mixed":
        cyc = t % 90.0
        if cyc < 20: return scenario_motion("empty", t)
        if cyc < 40: return scenario_motion("walk", t)
        if cyc < 60: return scenario_motion("still", t)
        return scenario_motion("fall", t - 60 + 12)
    return 0.0, 0, 0, 0, 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=5005)
    ap.add_argument("--nodes", type=int, default=3)
    ap.add_argument("--hz", type=float, default=50.0)
    ap.add_argument("--bins", type=int, default=242, help="242 = HE20, 64 = HT20")
    ap.add_argument("--scenario", default="mixed", choices=["empty", "still", "walk", "fall", "mixed"])
    ap.add_argument("--duration", type=float, default=0, help="seconds (0 = forever)")
    a = ap.parse_args()

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    rng = np.random.default_rng(1)
    macs = {n: f"AA:BB:CC:00:00:{n:02X}" for n in range(1, a.nodes + 1)}
    seq = {n: 0 for n in macs}
    t0 = time.time()
    period = 1.0 / a.hz
    next_tick = t0; next_radar = t0; next_stats = t0; next_vital = t0 + 1.0
    frames = 0
    print(f"[sim] {a.nodes} nodes -> {a.host}:{a.port}, {a.hz} Hz, {a.bins} bins, scenario={a.scenario}")
    while True:
        now = time.time()
        if a.duration and now - t0 > a.duration:
            break
        if now >= next_tick:
            t = now - t0
            motion, rstate, mov_e, stat_e, dist = scenario_motion(a.scenario, t)
            for tx in macs:
                for rx in macs:
                    if tx == rx:
                        continue
                    link_gain = 0.6 + 0.4 * ((tx * 7 + rx * 3) % 5) / 4
                    payload = make_csi(a.bins, t, motion * link_gain, rng)
                    hdr = {"type": P.TYPE_CSI, "node_id": rx, "flags": P.FLAG_SRC_IS_NODE, "seq": seq[rx],
                           "node_us": int(t * 1e6), "src_mac": macs[tx], "rssi": -45 - 5 * ((tx + rx) % 3),
                           "noise_floor": -94, "channel": 6, "bb_format": 4 if a.bins > 64 else 2,
                           "src_node_id": tx, "rx_seq": seq[rx], "rx_timestamp": int(t * 1e6)}
                    seq[rx] += 1
                    sock.sendto(P.build_datagram(hdr, payload), (a.host, a.port))
            next_tick += period
            if now - next_tick > 1.0:
                next_tick = now
        if now >= next_radar:
            t = now - t0
            motion, rstate, mov_e, stat_e, dist = scenario_motion(a.scenario, t)
            frames += 1
            for n in macs:
                gm = [max(0, int(mov_e * math.exp(-abs(g * 75 - dist) / 120) + random.randint(0, 5))) for g in range(9)]
                gs = [max(0, int(stat_e * math.exp(-abs(g * 75 - dist) / 120) + random.randint(0, 5))) for g in range(9)]
                r = P.Radar(rstate, 1, dist if rstate in (1, 3) else 0, mov_e, dist if rstate in (2, 3) else 0,
                            stat_e, dist, 8, 8, gm, gs, 80, 1 if rstate else 0, frames)
                hdr = {"type": P.TYPE_RADAR, "node_id": n, "seq": frames, "node_us": int(t * 1e6)}
                sock.sendto(P.build_datagram(hdr, P.pack_radar(r)), (a.host, a.port))
            next_radar += 0.1
        if now >= next_stats:
            for n in macs:
                s = P.STATS.pack(int(now - t0), seq[n], 0, seq[n], int((now - t0) * a.hz), int(a.hz), -50, 6, 3900, 200, frames)
                hdr = {"type": P.TYPE_STATS, "node_id": n, "seq": 0, "node_us": int((now - t0) * 1e6)}
                sock.sendto(P.build_datagram(hdr, s), (a.host, a.port))
            next_stats += 2.0
        if now >= next_vital:
            t = now - t0
            bpm, conf, cad, per, still = scenario_vital(a.scenario, t)
            for n in macs:
                links = [P.LinkVital(tx, bpm if tx == (n % a.nodes) + 1 else 0.0, conf if tx == (n % a.nodes) + 1 else 0.0,
                                     (12 + 8 * conf) if conf else 2.0, cad, per, still) for tx in macs if tx != n]
                v = P.Vital(n, 0, bpm, conf, (12 + 8 * conf) if conf else 0.0, cad, per, still, int(t * 1000), links)
                hdr = {"type": P.TYPE_VITAL, "node_id": n, "seq": 0, "node_us": int(t * 1e6)}
                sock.sendto(P.build_datagram(hdr, P.pack_vital(v)), (a.host, a.port))
            next_vital += 2.5
        time.sleep(max(0.0, min(next_tick, next_radar, next_vital) - time.time()))


if __name__ == "__main__":
    main()
