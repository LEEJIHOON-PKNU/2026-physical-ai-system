"""모델 동물원: 전 후보가 같은 계약(fit / predict_proba / 배포 객체에 토치 없음)을 지키는지."""
import pickle
import pickletools
import sys
from pathlib import Path

import numpy as np
import pytest

HUB = Path(__file__).resolve().parents[2] / "hub"
sys.path.insert(0, str(HUB))

from gsense_ml import zoo
from gsense_ml.train import AugmentedClassifier


def toy(n=240, f=6, seed=0):
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, f)).astype(np.float32)
    y = np.array(["a", "b", "c"])[(X[:, 0] + 0.5 * X[:, 1] > 0).astype(int) + (X[:, 2] > 1.0).astype(int)]
    return X, y


def _modules_in_pickle(obj) -> set[str]:
    mods = set()
    for op, arg, _ in pickletools.genops(pickle.dumps(obj)):
        if op.name in ("GLOBAL", "STACK_GLOBAL") and isinstance(arg, str):
            mods.add(arg.split(" ")[0].split(".")[0])
    return mods


@pytest.mark.parametrize("name", [m for m in zoo.available() if zoo.input_kind(m) == "context"])
def test_context_candidates_fit_and_ship(name):
    X, y = toy()
    clf = zoo.make(name)
    if name in ("dnn",):
        clf.set_params(epochs=5)
    wrapped = AugmentedClassifier(clf, [f"f{i}" for i in range(X.shape[1])], copies=1)
    wrapped.fit(X, y)
    p = wrapped.predict_proba(X[:7])
    assert p.shape == (7, 3) and np.allclose(p.sum(axis=1), 1.0, atol=1e-5)
    ship = zoo.shippable(wrapped)
    assert not isinstance(ship, AugmentedClassifier) and hasattr(ship, "predict_proba")
    assert "torch" not in _modules_in_pickle(ship) and "gsense_ml" not in _modules_in_pickle(ship)
    assert (wrapped.predict(X[:20]) == np.array(["a", "b", "c"])[np.argmax(p := wrapped.predict_proba(X[:20]), axis=1)]).all()


def test_sequence_candidate_and_numpy_export_matches_torch(tmp_path):
    if zoo.torch is None:
        pytest.skip("torch not installed")
    import torch
    from gsense.context import SEQ, sequence_matrix
    X, y = toy(n=200, f=4)
    t = np.arange(len(X)) * 0.5
    Xs = sequence_matrix(X, t, np.array(["s"] * len(X)), SEQ)
    clf = zoo.make("tcn").set_params(epochs=4)
    captured = {}
    orig = clf._export

    def grab(model, n_in):
        captured["model"] = model
        return orig(model, n_in)
    clf._export = grab
    clf.fit(Xs, y)
    net = zoo.shippable(clf)
    assert type(net).__name__ == "NumpyNet" and "torch" not in _modules_in_pickle(net)
    xs = torch.from_numpy(((Xs[:9] - clf.mean_) / clf.std_).astype(np.float32))
    with torch.no_grad():
        ref = captured["model"].eval()(xs).numpy()
    assert np.allclose(net.forward(Xs[:9]), ref, atol=1e-4)
    # the hub loads it through ModelBundle with the sequence flag
    from gsense.inference import ModelBundle
    from gsense_ml.train import make_bundle
    names = [f"f{i}~s{j}" for j in range(SEQ - 1, -1, -1) for i in range(4)]
    b = make_bundle(clf, names, ["a", "b", "c"], "t", "sequence", len(y), ["s"], "tcn", {}, None, None)
    p = tmp_path / "gs_tcn_test.pkl"
    p.write_bytes(pickle.dumps(b))
    m = ModelBundle(p)
    assert m.seq_len == SEQ and not m.wants_context
    pr = m.predict_proba(Xs[0], names)
    assert abs(pr.sum() - 1) < 1e-5


def test_zoo_registry_consistent():
    assert set(zoo.DEFAULT_AUTO) <= set(zoo.MODELS)
    for name in zoo.available():
        assert zoo.input_kind(name) in ("context", "sequence")
