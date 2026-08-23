"""GroundingSense 딥러닝 모델 골격 (docs/DL_MODEL_DESIGN.md §3-C).

    python -m gsense_ml.deep --db hub/data/gsense.db --epochs 30 --out ml/models/deep.pt

입력: 세션 DB의 `windows`(특징 창)와 원본 CSI(csi_raw.bin)를 링크×시간×부반송파 텐서로 만든다.
지금은 데이터셋 로더 + 모델 정의 + 학습 루프의 뼈대이며, 세션이 충분히 쌓이면 그대로 실행한다.
"""
from __future__ import annotations

import argparse

try:
    import torch
    import torch.nn as nn
except ImportError:  # pragma: no cover
    torch = None; nn = object  # type: ignore

ACTIVITIES = ["empty", "stand", "sit", "lie", "walk", "fall"]


class LinkEncoder(nn.Module if torch else object):
    """공유 1D-CNN: [B*L, F, T] -> [B*L, 64, T/4]"""
    def __init__(self, f_bins=64, d=64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv1d(f_bins, d, 5, padding=2), nn.BatchNorm1d(d), nn.GELU(), nn.MaxPool1d(2),
            nn.Conv1d(d, d, 5, padding=2), nn.BatchNorm1d(d), nn.GELU(), nn.MaxPool1d(2),
            nn.Conv1d(d, d, 3, padding=1), nn.BatchNorm1d(d), nn.GELU())
    def forward(self, x): return self.net(x)


class RadarEncoder(nn.Module if torch else object):
    def __init__(self, ch=22, d=32):
        super().__init__()
        self.net = nn.Sequential(nn.Conv1d(ch, d, 3, padding=1), nn.GELU(), nn.Conv1d(d, d, 3, padding=1), nn.GELU())
    def forward(self, x): return self.net(x)


class GroundingNet(nn.Module if torch else object):
    """CSI 링크 12개 + 레이더 4개 -> activity / presence / people / breathing"""
    def __init__(self, f_bins=64, n_links=12, n_nodes=4, d=64):
        super().__init__()
        self.link = LinkEncoder(f_bins, d); self.radar = RadarEncoder(22, 32)
        self.link_attn = nn.Linear(d, 1)
        self.gru = nn.GRU(d + 32, 128, batch_first=True, bidirectional=True)
        self.head_act = nn.Linear(256, len(ACTIVITIES)); self.head_pres = nn.Linear(256, 2)
        self.head_people = nn.Linear(256, 3); self.head_breath = nn.Linear(256, 1)

    def forward(self, csi, csi_mask, radar):
        # csi [B, L, T, F]  csi_mask [B, L] (1 = link alive)  radar [B, N, Tr, 22]
        B, L, T, F = csi.shape
        h = self.link(csi.reshape(B * L, T, F).transpose(1, 2))            # [B*L, d, T/4]
        h = h.transpose(1, 2).reshape(B, L, -1, h.shape[1])                 # [B, L, T', d]
        w = self.link_attn(h).squeeze(-1)                                  # [B, L, T']
        w = w.masked_fill(csi_mask[:, :, None] == 0, -1e4).softmax(dim=1)
        hl = (h * w[..., None]).sum(1)                                     # [B, T', d]
        r = self.radar(radar.mean(1).transpose(1, 2)).transpose(1, 2)      # [B, Tr, 32]
        r = nn.functional.interpolate(r.transpose(1, 2), size=hl.shape[1]).transpose(1, 2)
        z, _ = self.gru(torch.cat([hl, r], -1)); z = z.mean(1)
        return {"activity": self.head_act(z), "presence": self.head_pres(z), "people": self.head_people(z), "breath": self.head_breath(z).squeeze(-1)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--db", default="hub/data/gsense.db"); ap.add_argument("--epochs", type=int, default=30); ap.add_argument("--out", default="ml/models/deep.pt")
    a = ap.parse_args()
    if torch is None:
        raise SystemExit("pip install torch (ml/.venv) 후 실행")
    from .dataset import build  # 세션 폴더 -> 2 s 창 특징/라벨 (기존 로더). 원본 CSI 텐서 로더는 여기에 추가
    print("세션 창 로더는 gsense_ml.dataset.build(); 원본 CSI 텐서 로더와 학습 루프는 데이터가 쌓이면 채운다 (docs/DL_MODEL_DESIGN.md §3-C)")
    _ = build


if __name__ == "__main__":
    main()
