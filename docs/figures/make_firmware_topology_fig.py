#!/usr/bin/env python3
"""펌웨어 v0.7 구조 그림. 보드 4개(허브 1 + 센서 3)와 서버, 무엇이 자동으로 되는지.

    python3 docs/figures/make_firmware_topology_fig.py -> docs/figures/firmware_topology.png
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib import font_manager

for cand in ["AppleGothic", "Apple SD Gothic Neo", "NanumGothic", "Malgun Gothic"]:
    if any(f.name == cand for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = cand
        break
plt.rcParams["axes.unicode_minus"] = False

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "firmware_topology.png")

C_HUB, C_SEN, C_SRV, C_RTR, C_TXT = "#0f8b8d", "#4a8df0", "#b9742e", "#6b7f7c", "#1b2a28"

fig, ax = plt.subplots(figsize=(13, 7.6), dpi=150)
ax.set_xlim(0, 13); ax.set_ylim(0, 7.6); ax.axis("off")
fig.patch.set_facecolor("white")


def box(x, y, w, h, title, lines, color, lw=2.0, fs=10.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.18", fc="white", ec=color, lw=lw))
    ax.text(x + w / 2, y + h - 0.32, title, ha="center", va="center", fontsize=fs + 2, fontweight="bold", color=color)
    for i, ln in enumerate(lines):
        ax.text(x + 0.18, y + h - 0.72 - i * 0.33, ln, ha="left", va="center", fontsize=fs, color=C_TXT)


def arrow(p, q, text, color, rad=0.0, ty=0.16, fs=9.5, style="-|>"):
    a = FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=16, lw=1.8, color=color, connectionstyle=f"arc3,rad={rad}")
    ax.add_patch(a)
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    ax.text(mx, my + ty, text, ha="center", va="center", fontsize=fs, color=color,
            bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="none", alpha=0.9))


ax.text(6.5, 7.3, "GroundingSense 펌웨어 v0.7 · 보드 4개는 하드웨어가 같고 프로그램은 두 가지뿐", ha="center", va="center", fontsize=15, fontweight="bold", color=C_TXT)
ax.text(6.5, 6.9, "hub.bin 은 딱 1대 · sensor.bin 은 나머지 3대에 똑같이 (설정할 것 없음)", ha="center", va="center", fontsize=11.5, color=C_TXT)

# router
box(0.3, 4.4, 2.6, 1.9, "집 공유기", ["2.4 GHz Wi-Fi", "(아이폰 핫스팟도 됨)", "허브만 여기에 붙는다"], C_RTR)
# hub
box(4.0, 3.6, 3.9, 3.0, "허브 · hub.bin · 1대", ["공유기 접속 (Wi-Fi 는 블루투스로 설정)", "센서에게 번호(2·3·4) 자동 배정",
                                          "자기 레이더 + CSI + 센서 3대 값 합치기", "빈 방 기준선 자동 보정",
                                          "http://groundingsense.local", "서버를 스스로 찾아 1초마다 전송"], C_HUB, lw=2.6)
# sensors
for i, (x, y) in enumerate([(9.4, 5.2), (9.4, 3.75), (9.4, 2.3)]):
    box(x, y, 3.3, 1.25, f"센서 {i + 2} · sensor.bin", ["레이더 + CSI 특징 + 호흡", "Wi-Fi 비번 없음 · ESP-NOW만"], C_SEN, fs=9.5)
ax.text(11.05, 1.95, "3대 모두 같은 파일, 꽂으면 번호를 받는다", ha="center", va="center", fontsize=9.5, color=C_SEN, fontstyle="italic", fontweight="bold")
# server
box(4.0, 0.35, 3.9, 1.9, "서버 · 노트북 (나중엔 클라우드)", ["hub/start_lab.sh 한 줄", "받은 값 저장 · 판정 · 학습", "주소 입력 없음: 2초마다 '나 여기 있어' 방송"], C_SRV)

# arrows
arrow((2.9, 5.35), (4.0, 5.35), "Wi-Fi", C_RTR, ty=0.2)
arrow((7.9, 5.6), (9.4, 5.7), "", C_SEN)
arrow((7.9, 5.0), (9.4, 4.3), "", C_SEN)
arrow((7.9, 4.4), (9.4, 2.9), "", C_SEN)
ax.text(8.65, 6.7, "ESP-NOW (공유기 없이 직접)", ha="center", va="center", fontsize=9.5, color=C_SEN, fontweight="bold")
ax.text(11.05, 1.6, "센서→허브: 특징 2 Hz · 호흡 0.4 Hz · 원본 CSI", ha="center", va="center", fontsize=8.8, color=C_SEN)
ax.text(11.05, 1.35, "허브→센서: 번호 · 서버 주소 · 방 상태 1 Hz", ha="center", va="center", fontsize=8.8, color=C_SEN)
arrow((7.0, 3.6), (7.0, 2.25), "", C_SRV)
ax.text(7.15, 2.95, "요약 1 Hz (142 B)\n+ 원본 CSI · UDP 5005", ha="left", va="center", fontsize=9, color=C_SRV)
arrow((4.9, 2.25), (4.9, 3.6), "", C_SRV)
ax.text(4.75, 2.95, "비콘 2초마다\n(서버 자동 발견)", ha="right", va="center", fontsize=9, color=C_SRV)

# status strip
ax.add_patch(FancyBboxPatch((0.3, 0.35), 3.3, 3.5, boxstyle="round,pad=0.02,rounding_size=0.18", fc="#f3f7f6", ec="#cfd9d6", lw=1.2))
ax.text(1.95, 3.55, "자동으로 되는 것", ha="center", va="center", fontsize=12, fontweight="bold", color=C_TXT)
for i, ln in enumerate(["① 센서 번호 배정 (허브가 MAC 기억)", "② 서버 찾기 (비콘) → 바로 전송", "③ 빈 방 보정: 레이더가 30초 동안",
                        "    '아무도 없음' → CSI 기준선 저장", "④ 공유기 끊겨도 감지 계속, 재접속", "⑤ Wi-Fi 없으면 폰용 설정 Wi-Fi", "    'GroundingSense-Setup' 열림",
                        "⑥ 전원 껐다 켜도 번호·서버·보정 유지"]):
    ax.text(0.45, 3.15 - i * 0.34, ln, ha="left", va="center", fontsize=9.6, color=C_TXT)
ax.text(6.5, 0.08, "허브 1 + 센서 3, 보드 4대 전부 검증 완료 · 보드를 늘릴 때는 같은 sensor.bin 을 굽기만 하면 됨", ha="center", va="center", fontsize=9.5, color="#555")

fig.savefig(OUT, bbox_inches="tight", facecolor="white")
print("wrote", OUT)
