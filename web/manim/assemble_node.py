"""노드 조립 애니메이션.

enclosure/figures.py 의 소프트웨어 래스터라이저를 그대로 빌려서, 분해도의
오프셋을 시간축으로 쓸어 조립 장면을 만든다. enclosure/ 는 읽기만 한다.

    python3 web/manim/assemble_node.py            # 프레임 + mp4
    python3 web/manim/assemble_node.py --preview  # 프레임 6장만
"""
from __future__ import annotations

import argparse
import math
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "enclosure"))

import figures as F  # noqa: E402

OUT = REPO / "web" / "public" / "present"
FRAMES = OUT / "assemble-frames"
SIZE = (1120, 630)
FPS = 25
SECONDS = 6.4

LIFT_COVER = 34.0
LIFT_MOD = 15.0
SLIDE_ANTENNA = 46.0


def smoothstep(a: float, b: float, t: float) -> float:
    """0 before a, 1 after b, eased in between."""
    if t <= a:
        return 0.0
    if t >= b:
        return 1.0
    x = (t - a) / (b - a)
    return x * x * (3.0 - 2.0 * x)


def scene_at(progress: float):
    """progress 0 = 완전 분해, 1 = 조립 완료."""
    p_mod = smoothstep(0.18, 0.62, progress)
    p_ant = smoothstep(0.10, 0.52, progress)
    p_cover = smoothstep(0.58, 0.94, progress)

    dz_mod = LIFT_MOD * (1.0 - p_mod)
    dz_cover = LIFT_COVER * (1.0 - p_cover)
    dx_ant = SLIDE_ANTENNA * (1.0 - p_ant)

    scene = [(F.mesh_tris(F.EXPORTS / "CSI-NODE_Enclosure_Tray.stl"), F.COL["tray"])]
    scene += F.xiao_parts(dz=dz_mod)
    scene += F.radar_parts(dz=dz_mod)
    scene += F.jumper_parts(dz=dz_mod)
    scene += [(F.shift(t, dx=dx_ant), c) for t, c in F.antenna_parts(rod=32.0)]
    cover = F.mesh_tris(F.EXPORTS / "CSI-NODE_Enclosure_Cover.stl")
    scene += [(F.shift(cover, dz=dz_cover), F.COL["cover"])]
    return scene


def build_view() -> F.View:
    """분해 상태와 조립 상태를 모두 담는 고정 프레이밍. 프레임마다 흔들리면 안 된다."""
    view = F.View(-58.0, 26.0, SIZE)
    tris = []
    for p in (0.0, 1.0):
        tris += [t for part, _ in scene_at(p) for t in part]
    view.fit(tris)
    return view


def render_frame(index: int, total: int, view: F.View) -> Path:
    progress = index / max(total - 1, 1)
    # 카메라는 전체 구간에 걸쳐 아주 천천히 돈다.
    az = -58.0 + 20.0 * smoothstep(0.0, 1.0, progress)
    frame_view = F.View(az, 26.0, SIZE)
    frame_view.scale, frame_view.offset = view.scale, view.offset
    img = F.render(scene_at(progress), frame_view, SIZE)
    path = FRAMES / f"{index:04d}.png"
    img.save(path)
    return path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true", help="프레임 6장만 렌더")
    args = ap.parse_args()

    FRAMES.mkdir(parents=True, exist_ok=True)
    view = build_view()

    total = 6 if args.preview else int(FPS * SECONDS)
    for i in range(total):
        render_frame(i, total, view)
        print(f"frame {i + 1}/{total}", flush=True)

    if args.preview:
        return

    mp4 = OUT / "node-assembly.mp4"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS),
         "-i", str(FRAMES / "%04d.png"),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
         "-movflags", "+faststart", str(mp4)],
        check=True,
    )
    print("wrote", mp4, mp4.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
