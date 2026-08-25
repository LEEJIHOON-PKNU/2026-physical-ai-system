"""GroundingSun 모델 동물원. 후보 모델을 한 곳에 등록하고 train.py / bench.py 가 이름으로 꺼내 쓴다.

    from gsense_ml.zoo import make, MODELS, available, shippable
    clf = make("et")                       # sklearn 호환: fit / predict_proba / classes_

후보 (모두 허브 ModelBundle 계약을 지킨다: predict_proba 가 있고, 배포 .pkl 에 토치가 들어가지 않는다)

    이름      입력       무엇
    rf-lite   context    랜덤 포레스트 300그루, 잎 128개 (배포 기본. rf 와 같은 정확도, 크기 1/3)
    rf        context    랜덤 포레스트 400그루, 깊이 제한 없음
    et        context    엑스트라 트리 (분할을 무작위로 골라 잡음에 덜 민감)
    hgb       context    히스토그램 그래디언트 부스팅
    logreg    context    표준화 + 로지스틱 회귀 (선형 기준선. 이보다 못하면 모델이 아니라 데이터 문제)
    svm       context    표준화 + RBF SVM
    mlp       context    표준화 + sklearn 다층 퍼셉트론
    dnn       context    PyTorch 다층 퍼셉트론 -> numpy 순전파로 내보냄 (hub/gsense/npnet.py)
    tcn       sequence   PyTorch 1D-CNN. 최근 8홉(4 s) 원본 특징 행을 시간축 그대로 본다 -> numpy 로 내보냄

입력 종류
    context   창 벡터 + 1/2/4홉 전 값 + 최근 8홉 평균·최대 (hub/gsense/context.augment_matrix)
    sequence  최근 8홉 원본 행을 오래된 것부터 이어 붙인 벡터 (context.sequence_matrix)
둘 다 허브가 라이브에서 똑같이 만든다(ContextBuffer.push / .sequence).
"""
from __future__ import annotations

import time

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

try:                                   # 학습 전용. 허브에는 없어도 된다
    import torch
    import torch.nn as nn
except ImportError:                    # pragma: no cover
    torch = None
    nn = None

MODELS: dict[str, dict] = {
    "rf-lite": {"input": "context", "torch": False, "desc": "랜덤 포레스트 300그루, 잎 128개 (배포 기본)"},
    "rf":     {"input": "context",  "torch": False, "desc": "랜덤 포레스트 400그루, 깊이 제한 없음"},
    "et":     {"input": "context",  "torch": False, "desc": "엑스트라 트리 500그루"},
    "hgb":    {"input": "context",  "torch": False, "desc": "히스토그램 그래디언트 부스팅"},
    "logreg": {"input": "context",  "torch": False, "desc": "표준화 + 로지스틱 회귀"},
    "svm":    {"input": "context",  "torch": False, "desc": "표준화 + RBF SVM"},
    "mlp":    {"input": "context",  "torch": False, "desc": "표준화 + MLP(256,128)"},
    "dnn":    {"input": "context",  "torch": True,  "desc": "PyTorch MLP(256,128) -> numpy"},
    "tcn":    {"input": "sequence", "torch": True,  "desc": "PyTorch 1D-CNN(64,64) 8홉 시퀀스 -> numpy"},
}
DEFAULT_AUTO = ("rf-lite", "rf", "hgb")   # train.py --model auto 가 겨루게 하는 후보
DEFAULT = "rf-lite"                        # 사람이 한 명뿐이라 겨룰 수 없을 때, 그리고 수집 페이지 학습 버튼


def available() -> list[str]:
    return [k for k, v in MODELS.items() if not v["torch"] or torch is not None]


def input_kind(name: str) -> str:
    return MODELS[name]["input"]


def make(name: str, seed: int = 0):
    if name not in MODELS:
        raise KeyError(f"unknown model '{name}' (choose from {', '.join(MODELS)})")
    if name == "rf-lite":
        return make_pipeline(StandardScaler(), RandomForestClassifier(300, max_leaf_nodes=128, class_weight="balanced",
                                                                       random_state=seed, n_jobs=-1))
    if name == "rf":
        return make_pipeline(StandardScaler(), RandomForestClassifier(400, class_weight="balanced", random_state=seed, n_jobs=-1))
    if name == "et":
        return make_pipeline(StandardScaler(), ExtraTreesClassifier(500, class_weight="balanced", min_samples_leaf=2,
                                                                     random_state=seed, n_jobs=-1))
    if name == "hgb":
        return HistGradientBoostingClassifier(max_iter=300, learning_rate=0.06, max_leaf_nodes=15,
                                              l2_regularization=0.5, class_weight="balanced", random_state=seed)
    if name == "logreg":
        return make_pipeline(StandardScaler(), LogisticRegression(C=0.3, class_weight="balanced", max_iter=3000))
    if name == "svm":
        return make_pipeline(StandardScaler(), SVC(C=2.0, gamma="scale", class_weight="balanced", probability=True, random_state=seed))
    if name == "mlp":
        return make_pipeline(StandardScaler(), MLPClassifier((256, 128), alpha=1e-3, learning_rate_init=1e-3, max_iter=400,
                                                             early_stopping=True, n_iter_no_change=20, random_state=seed))
    if name == "dnn":
        return TorchClassifier(arch="mlp", seed=seed)
    if name == "tcn":
        return TorchClassifier(arch="tcn", seed=seed)
    raise KeyError(name)


def shippable(clf):
    """배포 파일에 실을 객체. 증강 래퍼는 벗기고, 토치 모델은 numpy 순전파 그물만 남긴다."""
    inner = getattr(clf, "base_", None)
    if inner is not None and hasattr(clf, "copies"):
        clf = inner
    if hasattr(clf, "export"):
        return clf.export()
    return clf


# ------------------------------------------------------------------ PyTorch -> numpy
class TorchClassifier(BaseEstimator, ClassifierMixin):
    """작은 신경망을 PyTorch 로 학습하고 numpy 순전파(NumpyNet)로 내보내는 sklearn 호환 래퍼.

    arch="mlp"   [F] -> 256 -> 128 -> C
    arch="tcn"   [T*F] -> (F, T) -> Conv1d(F,64,3) -> Conv1d(64,64,3) -> 평균+최대 풀링 -> C
    클래스 균형 가중 교차 엔트로피 + 라벨 스무딩, AdamW + 코사인 스케줄, 고정 에폭(검증 분할 없음: 결정적).
    fit 이 끝나면 토치 객체는 버리고 NumpyNet 만 남으므로 pickle 에 토치가 들어가지 않는다."""

    def __init__(self, arch: str = "mlp", steps: int = 8, hidden: int = 256, channels: int = 64, epochs: int = 60,
                 lr: float = 2e-3, weight_decay: float = 1e-3, dropout: float = 0.2, batch: int = 128,
                 label_smoothing: float = 0.05, seed: int = 0):
        self.arch = arch
        self.steps = steps
        self.hidden = hidden
        self.channels = channels
        self.epochs = epochs
        self.lr = lr
        self.weight_decay = weight_decay
        self.dropout = dropout
        self.batch = batch
        self.label_smoothing = label_smoothing
        self.seed = seed

    # ----- model
    def _build(self, n_in: int, n_out: int):
        act = lambda: nn.GELU(approximate="tanh")           # numpy 쪽 gelu 와 같은 식
        if self.arch == "mlp":
            return nn.Sequential(nn.Linear(n_in, self.hidden), act(), nn.Dropout(self.dropout),
                                 nn.Linear(self.hidden, self.hidden // 2), act(), nn.Dropout(self.dropout),
                                 nn.Linear(self.hidden // 2, n_out))
        if self.arch == "tcn":
            F = n_in // self.steps
            if F * self.steps != n_in:
                raise ValueError(f"sequence input {n_in} is not a multiple of steps {self.steps}")
            return _TCN(F, self.steps, self.channels, n_out, self.dropout)
        raise ValueError(self.arch)

    def fit(self, X, y):
        if torch is None:
            raise ImportError("pip install torch (ml/.venv) 뒤에 dnn / tcn 을 쓸 수 있다")
        X = np.asarray(X, dtype=np.float32)
        self.classes_, yi = np.unique(y, return_inverse=True)
        n_out = len(self.classes_)
        self.mean_ = X.mean(axis=0)
        self.std_ = X.std(axis=0)
        self.std_[self.std_ < 1e-6] = 1.0
        Xs = (X - self.mean_) / self.std_
        torch.manual_seed(self.seed)
        np.random.seed(self.seed)
        model = self._build(X.shape[1], n_out)
        counts = np.bincount(yi, minlength=n_out).astype(np.float32)
        w = torch.tensor(len(yi) / (n_out * np.maximum(counts, 1)), dtype=torch.float32)
        loss_fn = nn.CrossEntropyLoss(weight=w, label_smoothing=self.label_smoothing)
        opt = torch.optim.AdamW(model.parameters(), lr=self.lr, weight_decay=self.weight_decay)
        n = len(yi)
        steps_per_epoch = max(1, (n + self.batch - 1) // self.batch)
        sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=self.lr, total_steps=self.epochs * steps_per_epoch)
        Xt = torch.from_numpy(Xs)
        yt = torch.from_numpy(yi.astype(np.int64))
        g = torch.Generator().manual_seed(self.seed)
        model.train()
        for _ in range(self.epochs):
            perm = torch.randperm(n, generator=g)
            for b in range(0, n, self.batch):
                idx = perm[b:b + self.batch]
                opt.zero_grad()
                loss = loss_fn(model(Xt[idx]), yt[idx])
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(), 2.0)
                opt.step()
                sched.step()
        model.eval()
        self.net_ = self._export(model, X.shape[1])
        return self

    # ----- numpy export
    def _export(self, model, n_in: int):
        from gsense.npnet import NumpyNet     # hub 패키지 (train.py / bench.py 가 sys.path 에 넣는다)
        layers: list[dict] = [{"type": "standardize", "mean": self.mean_, "std": self.std_}]
        if self.arch == "mlp":
            for m in model:
                if isinstance(m, nn.Linear):
                    layers.append({"type": "linear", "W": m.weight.detach().numpy(), "b": m.bias.detach().numpy()})
                elif isinstance(m, nn.GELU):
                    layers.append({"type": "gelu"})
        else:
            layers.append({"type": "seq2ct", "steps": self.steps})
            for m in (model.c1, model.c2):
                layers.append({"type": "conv1d", "W": m.weight.detach().numpy(), "b": m.bias.detach().numpy()})
                layers.append({"type": "gelu"})
            layers.append({"type": "pool", "kind": "meanmax"})
            layers.append({"type": "linear", "W": model.out.weight.detach().numpy(), "b": model.out.bias.detach().numpy()})
        meta = {"arch": self.arch, "steps": self.steps if self.arch == "tcn" else None, "epochs": self.epochs}
        return NumpyNet(layers, list(self.classes_), n_in, meta)

    def export(self):
        return self.net_

    def predict_proba(self, X):
        return self.net_.predict_proba(np.asarray(X, dtype=np.float32))

    def predict(self, X):
        return self.classes_[np.argmax(self.predict_proba(X), axis=1)]


if torch is not None:
    class _TCN(nn.Module):
        def __init__(self, F: int, T: int, ch: int, n_out: int, dropout: float):
            super().__init__()
            self.T, self.F = T, F
            self.c1 = nn.Conv1d(F, ch, 3, padding=1)
            self.c2 = nn.Conv1d(ch, ch, 3, padding=1)
            self.act = nn.GELU(approximate="tanh")
            self.drop = nn.Dropout(dropout)
            self.out = nn.Linear(2 * ch, n_out)

        def forward(self, x):                                   # x [B, T*F]
            h = x.view(x.shape[0], self.T, self.F).transpose(1, 2)   # [B, F, T]
            h = self.act(self.c1(h))
            h = self.act(self.c2(h))
            h = torch.cat([h.mean(dim=2), h.amax(dim=2)], dim=1)
            return self.out(self.drop(h))


def timed_fit(clf, X, y) -> float:
    t0 = time.perf_counter()
    clf.fit(X, y)
    return time.perf_counter() - t0
