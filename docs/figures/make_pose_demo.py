"""발표용 뼈대 애니메이션.

카메라 관절(정답 라벨)과 같은 순간의 Wi-Fi CSI 신호를 그린다. 영상은
저장하지 않으므로 DB의 ``pose_frames.kp``에서 다시 만든다.

기본값은 DB에서 뼈대가 가장 많은 세 사람을 골라 한 화면에 비교한다.

    python docs/figures/make_pose_demo.py
    python docs/figures/make_pose_demo.py --all docs/figures/pose_labels_demo.mp4 6

기존처럼 한 세션만 만들 수도 있다.

    python docs/figures/make_pose_demo.py <session_id> <out.mp4> [speed]
"""

from __future__ import annotations

import json
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.animation import FFMpegWriter, FuncAnimation


ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "hub" / "data" / "gsense.db"
DEFAULT_OUT = ROOT / "docs" / "figures" / "pose_labels_demo.mp4"
FPS = 20

for candidate in ("Apple SD Gothic Neo", "AppleGothic", "NanumGothic"):
    if any(font.name == candidate for font in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = candidate
        break
plt.rcParams["axes.unicode_minus"] = False

EDGES = [
    (5, 6), (5, 7), (7, 9), (6, 8), (8, 10), (5, 11), (6, 12), (11, 12),
    (11, 13), (13, 15), (12, 14), (14, 16), (0, 1), (0, 2), (1, 3), (2, 4),
]
KO = {
    "standing": "서 있음",
    "walking": "걷기",
    "sitting": "앉아 있음",
    "lying": "누워 있음",
    "transition": "자세 전환",
    "fall": "낙상",
    "empty": "사람 없음",
}
COL = {
    "standing": "#4ade80",
    "walking": "#38bdf8",
    "sitting": "#fbbf24",
    "lying": "#c084fc",
    "transition": "#94a3b8",
    "fall": "#f87171",
    "empty": "#475569",
}
ORDER = ["empty", "standing", "sitting", "walking", "lying", "transition", "fall"]
CHAPTERS = ["standing", "sitting", "walking", "lying"]


@dataclass
class Participant:
    session: str
    name: str
    t: np.ndarray
    kp: np.ndarray
    display_kp: np.ndarray
    activity: list[str]
    action_runs: dict[str, np.ndarray]
    csi_t: np.ndarray
    csi_motion: np.ndarray


def normalize_for_display(keypoints: np.ndarray) -> np.ndarray:
    """사람을 따라가는 부드러운 프레이밍으로 관절을 보기 좋게 정규화한다."""
    centers = np.zeros((len(keypoints), 2), dtype=float)
    spans = np.ones(len(keypoints), dtype=float)
    for index, frame in enumerate(keypoints):
        visible = frame[:, 2] > 0.3
        points = frame[visible, :2]
        if len(points):
            low = points.min(axis=0)
            high = points.max(axis=0)
            centers[index] = (low + high) / 2
            spans[index] = max(float(np.max(high - low)), 0.08)
        elif index:
            centers[index] = centers[index - 1]
            spans[index] = spans[index - 1]

    # 약 1초 구간을 평균 내 프레임마다 확대율이 튀는 현상을 줄인다.
    window = min(15, len(keypoints))
    if window > 1:
        kernel = np.ones(window) / window

        def smooth(values: np.ndarray) -> np.ndarray:
            before = window // 2
            after = window - 1 - before
            padded = np.pad(values, (before, after), mode="edge")
            return np.convolve(padded, kernel, mode="valid")

        centers[:, 0] = smooth(centers[:, 0])
        centers[:, 1] = smooth(centers[:, 1])
        spans = smooth(spans)

    normalized = keypoints.copy()
    normalized[..., 0] = (keypoints[..., 0] - centers[:, None, 0]) / spans[:, None]
    normalized[..., 1] = (keypoints[..., 1] - centers[:, None, 1]) / spans[:, None]
    return normalized


def find_action_runs(times: np.ndarray, activities: list[str]) -> dict[str, np.ndarray]:
    """동작별로 가장 길게 이어진 대표 구간을 찾는다.

    자동 라벨이 잠깐 흔들린 경우는 1초 이내 간격이면 같은 구간으로 본다.
    """
    labels = np.asarray(activities)
    runs: dict[str, np.ndarray] = {}
    for action in CHAPTERS:
        indices = np.flatnonzero(labels == action)
        if not len(indices):
            continue
        groups = np.split(indices, np.where(np.diff(times[indices]) > 1.0)[0] + 1)
        runs[action] = max(
            groups,
            key=lambda group: (times[group[-1]] - times[group[0]], len(group)),
        )
    return runs


def choose_sessions(connection: sqlite3.Connection, requested: str | None) -> list[str]:
    if requested and requested != "--all":
        return [requested]
    rows = connection.execute(
        """
        SELECT p.session, COUNT(*) AS skeleton_frames, MIN(s.started) AS started
        FROM pose_frames p
        LEFT JOIN sessions s ON s.id=p.session
        WHERE p.kp IS NOT NULL AND COALESCE(s.subject, '') != '빈방'
        GROUP BY p.session
        ORDER BY started, skeleton_frames DESC
        LIMIT 3
        """
    ).fetchall()
    if not rows:
        raise RuntimeError("DB에 애니메이션으로 만들 관절 데이터가 없습니다.")
    return [row[0] for row in rows]


def load_participant(
    connection: sqlite3.Connection,
    session: str,
    feature_sets: dict[int, list[str]],
) -> Participant:
    rows = connection.execute(
        "SELECT t,kp,activity FROM pose_frames "
        "WHERE session=? AND kp IS NOT NULL ORDER BY t",
        (session,),
    ).fetchall()
    if not rows:
        raise RuntimeError(f"{session}: 관절 데이터가 없습니다.")

    started = rows[0][0]
    times = np.asarray([row[0] - started for row in rows], dtype=float)
    keypoints = np.stack(
        [np.frombuffer(row[1], dtype=np.float32).reshape(17, 3) for row in rows]
    )
    activity = [row[2] or "empty" for row in rows]
    meta = connection.execute(
        "SELECT COALESCE(NULLIF(subject,''), NULLIF(name,''), ?) FROM sessions WHERE id=?",
        (session, session),
    ).fetchone()
    name = meta[0] if meta else session

    csi_t: list[float] = []
    csi_motion: list[float] = []
    windows = connection.execute(
        "SELECT t,features,feature_set FROM windows WHERE session=? ORDER BY t",
        (session,),
    ).fetchall()
    for timestamp, blob, feature_set_id in windows:
        names = feature_sets.get(feature_set_id, [])
        if "csi_motion_index_max" not in names:
            continue
        values = np.frombuffer(blob, dtype=np.float32)
        feature_index = names.index("csi_motion_index_max")
        if feature_index < len(values):
            csi_t.append(timestamp - started)
            csi_motion.append(float(values[feature_index]))

    return Participant(
        session=session,
        name=name,
        t=times,
        kp=keypoints,
        display_kp=normalize_for_display(keypoints),
        activity=activity,
        action_runs=find_action_runs(times, activity),
        csi_t=np.asarray(csi_t),
        csi_motion=np.asarray(csi_motion),
    )


def add_chapter_strip(axis):
    fill = axis.axvspan(0, 1, color=COL[CHAPTERS[0]], alpha=0.95)
    cursor = axis.axvline(0, color="#f8fafc", lw=2.0)
    axis.set_xlim(0, 1)
    axis.set_ylim(0, 1)
    axis.set_xticks([])
    axis.set_yticks([])
    for spine in axis.spines.values():
        spine.set_color("#334155")
    return fill, cursor


def action_clips(participants: list[Participant]) -> list[dict]:
    """세 사람 모두 확보된 동작을 같은 길이의 대표 클립으로 맞춘다."""
    clips = []
    for action in CHAPTERS:
        if not all(action in participant.action_runs for participant in participants):
            continue
        common_seconds = min(
            participant.t[participant.action_runs[action][-1]]
            - participant.t[participant.action_runs[action][0]]
            for participant in participants
        )
        common_seconds = min(12.0, float(common_seconds))
        if common_seconds < 1.0:
            continue

        per_person = []
        for participant in participants:
            run = participant.action_runs[action]
            run_start = participant.t[run[0]]
            run_end = participant.t[run[-1]]
            clip_start = run_start + max(0.0, (run_end - run_start - common_seconds) / 2)
            clip_end = clip_start + common_seconds
            selected = run[
                (participant.t[run] >= clip_start) & (participant.t[run] <= clip_end)
            ]
            per_person.append(selected if len(selected) else run)
        clips.append({"action": action, "seconds": common_seconds, "indices": per_person})
    if not clips:
        raise RuntimeError("세 사람에게 공통으로 존재하는 동작 구간이 없습니다.")
    return clips


def render(participants: list[Participant], output: Path, speed: float) -> None:
    if speed <= 0:
        raise ValueError("배속은 0보다 커야 합니다.")
    chapters = action_clips(participants)
    chapter_frames = [max(2, int(np.ceil(chapter["seconds"] / speed * FPS))) for chapter in chapters]
    chapter_starts = np.cumsum([0] + chapter_frames)
    frame_count = int(chapter_starts[-1])
    source_seconds = sum(chapter["seconds"] for chapter in chapters)
    print(
        f"{len(participants)}명 · {len(chapters)}개 동작 · 원본 {source_seconds:.1f}초 -> "
        f"{frame_count}컷 ({frame_count / FPS:.1f}초, {speed:g}배속)"
    )

    fig = plt.figure(figsize=(12.8, 7.2), dpi=100)
    fig.patch.set_facecolor("#0f172a")
    count = len(participants)
    gap = 0.018
    card_width = min(0.42, (0.96 - gap * (count - 1)) / count)
    total_width = card_width * count + gap * (count - 1)
    left = (1 - total_width) / 2

    fig.text(
        0.5,
        0.957,
        "동작별 3인 뼈대 비교" if count == 3 else "동작별 뼈대와 Wi-Fi CSI",
        ha="center",
        va="top",
        color="#f8fafc",
        fontsize=21,
        weight="bold",
    )
    chapter_heading = fig.text(
        0.5,
        0.917,
        "",
        ha="center",
        va="top",
        color="#94a3b8",
        fontsize=11,
    )

    artists = []
    for column, participant in enumerate(participants):
        x = left + column * (card_width + gap)
        skeleton_axis = fig.add_axes([x, 0.32, card_width, 0.56])
        skeleton_axis.set_facecolor("#111c33")
        strip_axis = fig.add_axes([x, 0.247, card_width, 0.042])
        csi_axis = fig.add_axes([x, 0.085, card_width, 0.125])
        csi_axis.set_facecolor("#111c33")

        skeleton_axis.set_xlim(-0.72, 0.72)
        skeleton_axis.set_ylim(0.72, -0.72)
        skeleton_axis.set_aspect("equal", adjustable="box")
        skeleton_axis.set_xticks([])
        skeleton_axis.set_yticks([])
        for spine in skeleton_axis.spines.values():
            spine.set_color("#334155")

        skeleton_axis.text(
            0.04,
            0.95,
            f"{column + 1:02d}  {participant.name}",
            transform=skeleton_axis.transAxes,
            ha="left",
            va="top",
            fontsize=15,
            color="#e2e8f0",
            weight="bold",
        )
        label = skeleton_axis.text(
            0.5,
            0.08,
            "",
            transform=skeleton_axis.transAxes,
            ha="center",
            va="bottom",
            fontsize=20,
            weight="bold",
        )
        detail = skeleton_axis.text(
            0.5,
            0.025,
            "",
            transform=skeleton_axis.transAxes,
            ha="center",
            va="bottom",
            fontsize=9,
            color="#94a3b8",
        )
        bones = [
            skeleton_axis.plot([], [], lw=3.5, solid_capstyle="round")[0]
            for _ in EDGES
        ]
        joints = skeleton_axis.scatter([], [], s=34, zorder=3)

        strip_fill, strip_cursor = add_chapter_strip(strip_axis)
        strip_axis.set_title("챕터 진행", color="#64748b", fontsize=8, pad=3, loc="left")

        if len(participant.csi_t):
            csi_axis.plot(participant.csi_t, participant.csi_motion, color="#38bdf8", lw=1.15)
            csi_max = max(float(np.nanmax(participant.csi_motion)) * 1.1, 0.1)
        else:
            csi_max = 1.0
        csi_axis.set_xlim(0, max(participant.t[-1], 1))
        csi_axis.set_ylim(0, csi_max)
        csi_axis.set_xticks([])
        csi_axis.tick_params(axis="y", colors="#64748b", labelsize=7)
        csi_axis.set_title("Wi-Fi CSI 모션 지수", color="#94a3b8", fontsize=9, pad=4, loc="left")
        for spine in csi_axis.spines.values():
            spine.set_color("#334155")
        csi_cursor = csi_axis.axvline(0, color="#f8fafc", lw=1.5)

        artists.append(
            {
                "person": participant,
                "bones": bones,
                "joints": joints,
                "label": label,
                "detail": detail,
                "strip_fill": strip_fill,
                "strip_cursor": strip_cursor,
                "csi_axis": csi_axis,
                "csi_cursor": csi_cursor,
            }
        )

    nav_width = min(0.18, 0.78 / len(chapters))
    nav_start = 0.5 - nav_width * len(chapters) / 2
    chapter_nav = []
    for index, chapter in enumerate(chapters):
        chapter_nav.append(fig.text(
            nav_start + index * nav_width,
            0.035,
            f"{index + 1:02d}  {KO[chapter['action']]}",
            color="#64748b",
            fontsize=10,
            ha="center",
        ))

    def update(frame: int):
        chapter_index = min(int(np.searchsorted(chapter_starts[1:], frame, side="right")), len(chapters) - 1)
        chapter = chapters[chapter_index]
        local_frame = frame - int(chapter_starts[chapter_index])
        local_count = chapter_frames[chapter_index]
        progress = local_frame / max(local_count - 1, 1)
        action = chapter["action"]
        color = COL[action]
        fade_frames = min(max(1, int(0.25 * FPS)), max(1, local_count // 3))
        fade = min(1.0, (local_frame + 1) / fade_frames, (local_count - local_frame) / fade_frames)

        chapter_heading.set_text(
            f"{chapter_index + 1:02d} / {len(chapters):02d}  ·  {KO[action]}  ·  세 사람의 대표 구간 동시 재생"
        )
        chapter_heading.set_color(color)
        for index, nav in enumerate(chapter_nav):
            nav.set_color(COL[chapters[index]["action"]] if index == chapter_index else "#64748b")
            nav.set_weight("bold" if index == chapter_index else "normal")

        changed = [chapter_heading, *chapter_nav]
        for column, item in enumerate(artists):
            participant = item["person"]
            indices = chapter["indices"][column]
            clip_times = participant.t[indices]
            source_time = clip_times[0] + progress * (clip_times[-1] - clip_times[0])
            position = min(int(np.searchsorted(clip_times, source_time)), len(indices) - 1)
            if position and abs(clip_times[position - 1] - source_time) < abs(clip_times[position] - source_time):
                position -= 1
            sample = int(indices[position])
            keypoints = participant.kp[sample]
            display_keypoints = participant.display_kp[sample]

            for line, (start, end) in zip(item["bones"], EDGES):
                if keypoints[start, 2] > 0.3 and keypoints[end, 2] > 0.3:
                    line.set_data(
                        [display_keypoints[start, 0], display_keypoints[end, 0]],
                        [display_keypoints[start, 1], display_keypoints[end, 1]],
                    )
                    line.set_color(color)
                    line.set_alpha(0.92 * fade)
                else:
                    line.set_data([], [])
            visible_points = display_keypoints[keypoints[:, 2] > 0.3]
            item["joints"].set_offsets(
                visible_points[:, :2] if len(visible_points) else np.empty((0, 2))
            )
            item["joints"].set_color(color)
            item["joints"].set_alpha(fade)
            item["label"].set_text(KO[action])
            item["label"].set_color(color)
            item["label"].set_alpha(fade)
            item["detail"].set_text(
                f"원본 {source_time:5.1f}초  ·  관절 신뢰도 {keypoints[:, 2].mean():.2f}"
            )
            item["strip_fill"].set_color(color)
            item["strip_cursor"].set_xdata([progress, progress])
            item["csi_axis"].set_xlim(clip_times[0], clip_times[-1])
            item["csi_cursor"].set_xdata([source_time, source_time])
            changed.extend(item["bones"])
            changed.extend(
                [item["joints"], item["label"], item["detail"], item["strip_fill"], item["strip_cursor"], item["csi_cursor"]]
            )
        return changed

    output.parent.mkdir(parents=True, exist_ok=True)
    animation = FuncAnimation(fig, update, frames=frame_count, interval=1000 / FPS, blit=False)
    animation.save(
        output,
        writer=FFMpegWriter(
            fps=FPS,
            bitrate=4200,
            metadata={"title": "GroundingSense action-by-action three-person pose labels"},
        ),
    )
    plt.close(fig)
    print("저장:", output)


def parse_args(argv: list[str]) -> tuple[str | None, Path, float]:
    if not argv:
        return "--all", DEFAULT_OUT, 2.0
    if argv[0] == "--all":
        output = Path(argv[1]) if len(argv) > 1 else DEFAULT_OUT
        speed = float(argv[2]) if len(argv) > 2 else 2.0
        return "--all", output, speed
    if len(argv) < 2:
        raise SystemExit("사용법: make_pose_demo.py <session_id> <out.mp4> [speed]")
    return argv[0], Path(argv[1]), float(argv[2]) if len(argv) > 2 else 2.0


def main() -> None:
    requested, output, speed = parse_args(sys.argv[1:])
    with sqlite3.connect(DB) as connection:
        feature_sets = {
            row[0]: json.loads(row[1])
            for row in connection.execute("SELECT id,names FROM feature_sets")
        }
        sessions = choose_sessions(connection, requested)
        participants = [
            load_participant(connection, session, feature_sets) for session in sessions
        ]
    render(participants, output, speed)


if __name__ == "__main__":
    main()
