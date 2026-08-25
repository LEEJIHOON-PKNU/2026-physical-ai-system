"""토치 없이 도는 작은 신경망 (numpy 순전파).

ml/gsense_ml/zoo.py 가 PyTorch 로 학습한 뒤 가중치를 이 형식으로 내보낸다. 허브 가상환경에는
토치가 없으므로 배포 파일(.pkl)에는 이 클래스만 들어간다. sklearn 분류기처럼
predict_proba / predict / classes_ 를 제공해 inference.ModelBundle 이 구분 없이 쓴다.

layers: dict 목록. 종류
    standardize  {"mean": [F], "std": [F]}            x = (x - mean) / std
    seq2ct       {"steps": T}                          [T*F] -> [F, T]  (오래된 홉 -> 현재 순서)
    linear       {"W": [out, in], "b": [out]}
    conv1d       {"W": [out, in, k], "b": [out]}       같은 길이 유지(패딩 k//2)
    relu | gelu | tanh                                 (gelu 는 tanh 근사, 학습 쪽과 동일)
    pool         {"kind": "meanmax" | "mean" | "max"}  마지막(시간) 축을 없앤다
    flatten
"""
from __future__ import annotations

import numpy as np


def _gelu(x: np.ndarray) -> np.ndarray:
    return 0.5 * x * (1.0 + np.tanh(0.7978845608028654 * (x + 0.044715 * x ** 3)))


def _conv1d(x: np.ndarray, W: np.ndarray, b: np.ndarray) -> np.ndarray:
    """x [B, C_in, T], W [C_out, C_in, k] -> [B, C_out, T] (same padding)."""
    k = W.shape[2]
    pad = k // 2
    xp = np.pad(x, ((0, 0), (0, 0), (pad, k - 1 - pad)))
    T = x.shape[2]
    out = np.zeros((x.shape[0], W.shape[0], T), dtype=np.float32)
    for j in range(k):
        out += np.einsum("bct,oc->bot", xp[:, :, j:j + T], W[:, :, j])
    return out + b[None, :, None]


class NumpyNet:
    def __init__(self, layers: list[dict], classes: list, n_features: int, meta: dict | None = None):
        self.layers = [{k: (np.asarray(v, dtype=np.float32) if isinstance(v, (list, np.ndarray)) else v)
                        for k, v in L.items()} for L in layers]
        self.classes_ = np.asarray(classes)
        self.n_features_in_ = int(n_features)
        self.meta = meta or {}

    def forward(self, X: np.ndarray) -> np.ndarray:
        h = np.asarray(X, dtype=np.float32)
        if h.ndim == 1:
            h = h[None, :]
        for L in self.layers:
            t = L["type"]
            if t == "standardize":
                h = (h - L["mean"]) / L["std"]
            elif t == "seq2ct":
                T = int(L["steps"])
                h = h.reshape(h.shape[0], T, -1).transpose(0, 2, 1)
            elif t == "linear":
                h = h @ L["W"].T + L["b"]
            elif t == "conv1d":
                h = _conv1d(h, L["W"], L["b"])
            elif t == "relu":
                h = np.maximum(h, 0.0)
            elif t == "gelu":
                h = _gelu(h)
            elif t == "tanh":
                h = np.tanh(h)
            elif t == "pool":
                kind = L.get("kind", "meanmax")
                if kind == "mean":
                    h = h.mean(axis=-1)
                elif kind == "max":
                    h = h.max(axis=-1)
                else:
                    h = np.concatenate([h.mean(axis=-1), h.max(axis=-1)], axis=1)
            elif t == "flatten":
                h = h.reshape(h.shape[0], -1)
            else:
                raise ValueError(f"unknown layer {t}")
        return h

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        z = self.forward(X)
        z = z - z.max(axis=1, keepdims=True)
        e = np.exp(z)
        return e / e.sum(axis=1, keepdims=True)

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.classes_[np.argmax(self.forward(X), axis=1)]

    def n_params(self) -> int:
        return int(sum(L[k].size for L in self.layers for k in ("W", "b") if k in L))
