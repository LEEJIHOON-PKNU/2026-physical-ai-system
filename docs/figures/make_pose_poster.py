"""발표 슬라이드용 정지 이미지: 활동별 대표 자세 한 장."""
import sqlite3, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for cand in ("Apple SD Gothic Neo", "AppleGothic"):
    if any(f.name == cand for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = cand; break
plt.rcParams["axes.unicode_minus"] = False

EDGES = [(5,6),(5,7),(7,9),(6,8),(8,10),(5,11),(6,12),(11,12),
         (11,13),(13,15),(12,14),(14,16),(0,1),(0,2),(1,3),(2,4)]
KO  = {"standing":"서 있음","walking":"걷기","sitting":"앉아 있음","lying":"누워 있음","transition":"자세 전환"}
COL = {"standing":"#4ade80","walking":"#38bdf8","sitting":"#fbbf24","lying":"#c084fc","transition":"#94a3b8"}
ORDER = ["standing","sitting","walking","lying","transition"]

c = sqlite3.connect(str(ROOT / "hub" / "data" / "gsense.db"))
rows = c.execute("SELECT activity,kp,conf FROM pose_frames WHERE kp IS NOT NULL AND conf>0.7").fetchall()
c.close()
by = {}
for act, blob, conf in rows:
    if act in ORDER:
        by.setdefault(act, []).append((conf, np.frombuffer(blob, dtype=np.float32).reshape(17,3)))

fig, axes = plt.subplots(1, len(ORDER), figsize=(16, 3.9), dpi=110)
fig.patch.set_facecolor("#0f172a")
for ax, act in zip(axes, ORDER):
    ax.set_facecolor("#0f172a")
    cand = sorted(by.get(act, []), key=lambda r: -r[0])
    kp = cand[len(cand)//2][1] if cand else np.zeros((17,3))   # 신뢰도 상위 중 중앙값 프레임
    col = COL[act]
    for p, q in EDGES:
        if kp[p,2] > 0.3 and kp[q,2] > 0.3:
            ax.plot([kp[p,0],kp[q,0]], [kp[p,1],kp[q,1]], lw=5, color=col, solid_capstyle="round")
    v = kp[kp[:,2] > 0.3]
    ax.scatter(v[:,0], v[:,1], s=55, color=col, zorder=3)
    # 각 자세의 실제 크기에 맞춰 확대 (가로세로 비율은 유지)
    cx, cy = (v[:,0].max()+v[:,0].min())/2, (v[:,1].max()+v[:,1].min())/2
    r = max(v[:,0].max()-v[:,0].min(), v[:,1].max()-v[:,1].min()) * 0.75 + 0.05
    ax.set_xlim(cx-r, cx+r); ax.set_ylim(cy+r, cy-r)
    ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values(): s.set_color("#334155")
    ax.set_title(KO[act], color=col, fontsize=19, weight="bold", pad=12)
fig.subplots_adjust(bottom=0.14, top=0.86, wspace=0.12)
fig.text(0.5, 0.045, "카메라가 자동으로 만든 정답 라벨  ·  영상은 저장하지 않고 관절 17점만 남긴다",
         ha="center", color="#e2e8f0", fontsize=15)
fig.savefig(str(ROOT / "docs" / "figures" / "pose_labels_poster.png"),
            facecolor=fig.get_facecolor())
print("저장: docs/figures/pose_labels_poster.png")
