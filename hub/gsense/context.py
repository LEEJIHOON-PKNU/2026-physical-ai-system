"""Temporal context for the fused window features.

A single 2 s window cannot tell a brief pause in walking from sitting still;
the previous seconds can (the classifier otherwise judges every hop in
isolation).  Training and live inference therefore extend the fused vector
with short history:

    x' = [ x,  x(1홉 전), x(2홉 전), x(4홉 전),  최근 8홉 평균, 최근 8홉 최대 ]

(1홉 = 0.5 s.)  Sequence models (zoo "tcn") instead take the last SEQ raw rows
as they are (sequence_matrix / ContextBuffer.sequence, names n~s7 .. n~s0).  History never crosses a session boundary or a silence longer
than MAX_GAP_S; missing history is padded with the current row, so 5-second
quick-capture sessions still work.  augment_matrix() (offline, training) and
ContextBuffer.push() (online, Engine) produce identical vectors so the model
sees exactly the features it was trained on.
"""
from __future__ import annotations

from collections import deque

import numpy as np

LAGS = (1, 2, 4)         # in hops
ROLL = 8                 # rolling window length, hops (= 4 s)
MAX_GAP_S = 3.0          # a silence longer than this breaks the history
SEQ = 8                  # sequence models see the last SEQ hops as-is (= 4 s)
_DEPTH = max(ROLL, max(LAGS) + 1, SEQ)


def augment_names(names: list[str]) -> list[str]:
    out = list(names)
    for k in LAGS:
        out += [f"{n}~l{k}" for n in names]
    out += [f"{n}~m{ROLL}" for n in names]
    out += [f"{n}~x{ROLL}" for n in names]
    return out


def sequence_names(names: list[str], steps: int = SEQ) -> list[str]:
    """Flat layout of the last `steps` hops, oldest first: n~s7 ... n~s1 n~s0 (s0 = now)."""
    out: list[str] = []
    for j in range(steps - 1, -1, -1):
        out += [f"{n}~s{j}" for n in names]
    return out


def _sequence_one(hist: list[np.ndarray], steps: int) -> np.ndarray:
    """Last `steps` rows, oldest first; missing history is padded with the oldest row we have."""
    rows = hist[-steps:]
    if len(rows) < steps:
        rows = [rows[0]] * (steps - len(rows)) + rows
    return np.concatenate(rows)


def sequence_matrix(X: np.ndarray, t: np.ndarray, sessions: np.ndarray, steps: int = SEQ) -> np.ndarray:
    """Offline counterpart of ContextBuffer.sequence(): same history rules as augment_matrix."""
    if steps > _DEPTH:
        raise ValueError(f"steps {steps} > buffer depth {_DEPTH}")
    X = np.asarray(X, dtype=np.float32)
    out = np.empty((X.shape[0], X.shape[1] * steps), dtype=np.float32)
    order = np.lexsort((np.asarray(t), np.asarray(sessions)))
    hist: list[np.ndarray] = []
    last_s = None
    last_t = None
    for i in order:
        if sessions[i] != last_s or (last_t is not None and float(t[i]) - last_t > MAX_GAP_S):
            hist = []
        hist.append(X[i])
        if len(hist) > _DEPTH:
            hist.pop(0)
        out[i] = _sequence_one(hist, steps)
        last_s, last_t = sessions[i], float(t[i])
    return out


def _augment_one(hist: list[np.ndarray]) -> np.ndarray:
    x = hist[-1]
    parts = [x]
    for k in LAGS:
        parts.append(hist[-1 - k] if len(hist) > k else x)
    tail = np.stack(hist[-ROLL:])
    parts.append(tail.mean(axis=0))
    parts.append(tail.max(axis=0))
    return np.concatenate(parts)


def augment_matrix(X: np.ndarray, t: np.ndarray, sessions: np.ndarray) -> np.ndarray:
    """Offline augmentation; rows may arrive in any order, history is built
    within (session, time) order and written back to the original row order."""
    X = np.asarray(X, dtype=np.float32)
    out = np.empty((X.shape[0], X.shape[1] * (1 + len(LAGS) + 2)), dtype=np.float32)
    order = np.lexsort((np.asarray(t), np.asarray(sessions)))
    hist: list[np.ndarray] = []
    last_s = None
    last_t = None
    for i in order:
        if sessions[i] != last_s or (last_t is not None and float(t[i]) - last_t > MAX_GAP_S):
            hist = []
        hist.append(X[i])
        if len(hist) > _DEPTH:
            hist.pop(0)
        out[i] = _augment_one(hist)
        last_s, last_t = sessions[i], float(t[i])
    return out


class ContextBuffer:
    """Online counterpart of augment_matrix for the hub's inference loop."""

    def __init__(self) -> None:
        self._hist: deque = deque(maxlen=_DEPTH)
        self._last_t: float | None = None
        self._n: int | None = None

    def push(self, now: float, x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, dtype=np.float32)
        if self._n != x.size or (self._last_t is not None and now - self._last_t > MAX_GAP_S):
            self._hist.clear()
        self._n = x.size
        self._last_t = now
        self._hist.append(x)
        return _augment_one(list(self._hist))

    def sequence(self, steps: int = SEQ) -> np.ndarray:
        """The last `steps` raw rows (after push), oldest first, flat. Same padding as sequence_matrix."""
        if steps > _DEPTH:
            raise ValueError(f"steps {steps} > buffer depth {_DEPTH}")
        return _sequence_one(list(self._hist), steps)
