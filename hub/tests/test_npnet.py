"""numpy 순전파 신경망: 손으로 만든 가중치로 계산이 맞는지, 배포 번들로 실리는지."""
import pickle

import numpy as np

from gsense.npnet import NumpyNet


def test_linear_net_matches_manual():
    W1 = np.array([[1.0, -1.0], [0.5, 2.0]]); b1 = np.array([0.0, 1.0])
    W2 = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]); b2 = np.zeros(3)
    net = NumpyNet([{"type": "standardize", "mean": [0, 0], "std": [1, 1]},
                    {"type": "linear", "W": W1, "b": b1}, {"type": "relu"},
                    {"type": "linear", "W": W2, "b": b2}], classes=["a", "b", "c"], n_features=2)
    x = np.array([[2.0, 1.0]])
    h = np.maximum(x @ W1.T + b1, 0)
    z = h @ W2.T + b2
    assert np.allclose(net.forward(x), z)
    p = net.predict_proba(x)
    assert abs(p.sum() - 1) < 1e-6 and net.predict(x)[0] == ["a", "b", "c"][int(np.argmax(z))]
    assert net.n_params() == 4 + 2 + 6 + 3


def test_conv_pool_shapes_and_same_padding():
    F, T, C = 3, 8, 4
    rng = np.random.default_rng(0)
    W = rng.normal(size=(C, F, 3)).astype(np.float32); b = np.zeros(C, np.float32)
    net = NumpyNet([{"type": "seq2ct", "steps": T}, {"type": "conv1d", "W": W, "b": b}, {"type": "gelu"},
                    {"type": "pool", "kind": "meanmax"}, {"type": "linear", "W": rng.normal(size=(2, 2 * C)), "b": np.zeros(2)}],
                   classes=[0, 1], n_features=F * T)
    x = rng.normal(size=(5, F * T)).astype(np.float32)
    assert net.forward(x).shape == (5, 2)
    # centre tap only: conv == per-step linear map (checks the same-padding alignment)
    Wc = np.zeros((C, F, 3), np.float32); Wc[:, :, 1] = rng.normal(size=(C, F))
    net2 = NumpyNet([{"type": "seq2ct", "steps": T}, {"type": "conv1d", "W": Wc, "b": b}], classes=[0], n_features=F * T)
    seq = x.reshape(5, T, F)
    ref = np.einsum("btf,cf->bct", seq, Wc[:, :, 1])
    assert np.allclose(net2.forward(x), ref, atol=1e-5)


def test_pickled_net_loads_as_model_bundle(tmp_path):
    from gsense.inference import ModelBundle
    net = NumpyNet([{"type": "linear", "W": np.eye(3), "b": np.zeros(3)}], classes=[0, 1, 2], n_features=3)
    bundle = {"clf": net, "feature_names": ["a", "b", "c"], "labels": ["x", "y", "z"], "meta": {"name": "np-test"}}
    p = tmp_path / "m.pkl"
    p.write_bytes(pickle.dumps(bundle))
    m = ModelBundle(p)
    pr = m.predict_proba(np.array([0.0, 5.0, 0.0]), ["a", "b", "c"])
    assert abs(pr.sum() - 1) < 1e-6 and m.labels[int(np.argmax(pr))] == "y"
    assert m.predict(np.array([0.0, 0.0, 9.0]), ["a", "b", "c"])[0] == "z"
