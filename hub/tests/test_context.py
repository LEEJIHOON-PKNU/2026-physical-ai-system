"""Temporal context: offline(augment_matrix) == online(ContextBuffer), padding, gaps."""
import numpy as np

from gsense.context import LAGS, ROLL, ContextBuffer, augment_matrix, augment_names


def test_names_shape():
    names = ["a", "b"]
    out = augment_names(names)
    assert len(out) == 2 * (1 + len(LAGS) + 2)
    assert out[:2] == names and "a~l1" in out and f"b~m{ROLL}" in out and f"a~x{ROLL}" in out


def test_offline_online_identical_and_padding():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(30, 3)).astype(np.float32)
    t = np.arange(30) * 0.5
    sess = np.array(["s1"] * 12 + ["s2"] * 18)          # session border resets history
    off = augment_matrix(X, t, sess)
    cb = ContextBuffer()
    for i in range(12):
        assert np.allclose(off[i], cb.push(float(t[i]), X[i]))
    cb2 = ContextBuffer()
    for i in range(12, 30):
        assert np.allclose(off[i], cb2.push(float(t[i]), X[i]))
    # first row of a session: lags padded with the current row
    n = X.shape[1]
    assert np.allclose(off[0][:n], X[0]) and np.allclose(off[0][n:2 * n], X[0])
    assert np.allclose(off[12][:n], X[12]) and np.allclose(off[12][n:2 * n], X[12])


def test_gap_breaks_history():
    X = np.ones((3, 2), np.float32); X[2] = 5.0
    t = np.array([0.0, 0.5, 10.0])                       # 9.5 s silence before row 2
    off = augment_matrix(X, t, np.array(["s"] * 3))
    n = 2
    assert np.allclose(off[2][n:2 * n], X[2])            # lag1 padded, not row 1
    cb = ContextBuffer()
    for i in range(3):
        on = cb.push(float(t[i]), X[i])
    assert np.allclose(on, off[2])


def test_unordered_rows_ok():
    rng = np.random.default_rng(1)
    X = rng.normal(size=(10, 2)).astype(np.float32)
    t = np.arange(10) * 0.5
    sess = np.array(["s"] * 10)
    off = augment_matrix(X, t, sess)
    perm = rng.permutation(10)
    off2 = augment_matrix(X[perm], t[perm], sess[perm])
    assert np.allclose(off[perm], off2)


def test_sequence_offline_online_identical_and_padding():
    from gsense.context import SEQ, sequence_matrix, sequence_names
    rng = np.random.default_rng(2)
    X = rng.normal(size=(20, 3)).astype(np.float32)
    t = np.arange(20) * 0.5
    sess = np.array(["s1"] * 9 + ["s2"] * 11)
    off = sequence_matrix(X, t, sess, SEQ)
    assert off.shape == (20, 3 * SEQ)
    names = sequence_names(["a", "b", "c"], SEQ)
    assert len(names) == 3 * SEQ and names[-3:] == ["a~s0", "b~s0", "c~s0"] and names[0] == f"a~s{SEQ - 1}"
    cb = ContextBuffer()
    for i in range(9):
        cb.push(float(t[i]), X[i])
        assert np.allclose(off[i], cb.sequence(SEQ))
    cb2 = ContextBuffer()
    for i in range(9, 20):
        cb2.push(float(t[i]), X[i])
        assert np.allclose(off[i], cb2.sequence(SEQ))
    # first row of a session: every step padded with that row; last block is always the current row
    assert np.allclose(off[0].reshape(SEQ, 3), np.repeat(X[0][None], SEQ, axis=0))
    assert np.allclose(off[8].reshape(SEQ, 3)[-1], X[8]) and np.allclose(off[8].reshape(SEQ, 3)[0], X[1])
