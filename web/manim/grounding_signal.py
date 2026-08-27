"""GroundingSense signal-field animation used by the sales deck.

Render with:
    uvx --from manim manim -qm --format mp4 \
      --media_dir public/present/manim-media \
      manim/grounding_signal.py GroundingSignal
"""

from __future__ import annotations

import numpy as np
from manim import (
    BLACK,
    DOWN,
    FadeIn,
    FadeOut,
    LaggedStart,
    LEFT,
    Line,
    MoveAlongPath,
    ORIGIN,
    PI,
    RIGHT,
    RoundedRectangle,
    Scene,
    Succession,
    TAU,
    UP,
    VMobject,
    VGroup,
    WHITE,
    YELLOW,
    Circle,
    Create,
    Dot,
    Ellipse,
    Flash,
    ReplacementTransform,
    there_and_back,
)


LIME = "#4897DB"
INK = "#FFFFFF"
WARM_WHITE = "#173970"
MUTED = "#8E8E8E"
RULE = "#D6E3F0"


def wave_between(start: np.ndarray, end: np.ndarray, phase: float = 0.0) -> VMobject:
    """Return a restrained radio-wave path between two points."""
    delta = end - start
    length = np.linalg.norm(delta)
    normal = np.array([-delta[1], delta[0], 0.0]) / max(length, 0.001)
    path = VMobject()
    points = []
    for t in np.linspace(0, 1, 90):
        envelope = np.sin(np.pi * t)
        ripple = np.sin((t * 5.5 * TAU) + phase) * 0.055 * envelope
        points.append(start + delta * t + normal * ripple)
    path.set_points_smoothly(points)
    path.set_stroke(LIME, width=1.4, opacity=0.55)
    return path


def sensor_node(point: np.ndarray, is_hub: bool = False) -> VGroup:
    shell = RoundedRectangle(
        width=0.55,
        height=0.55,
        corner_radius=0.12,
        stroke_color=WARM_WHITE,
        stroke_width=1.2,
        fill_color=INK,
        fill_opacity=1,
    ).move_to(point)
    bars = VGroup(*[
        Line(UP * (-0.10 + i * 0.07), UP * (0.10 - abs(i - 1.5) * 0.035), stroke_width=2.2)
        .set_color(LIME)
        .shift(point + RIGHT * (-0.105 + i * 0.07))
        for i in range(4)
    ])
    core = Dot(point, radius=0.035, color=LIME if is_hub else WARM_WHITE)
    ring = Circle(
        radius=0.40,
        color=LIME,
        stroke_width=1,
        stroke_opacity=0.55 if is_hub else 0,
        fill_opacity=0,
    ).move_to(point)
    return VGroup(shell, bars, core, ring)


def person_presence() -> VGroup:
    head = Circle(radius=0.16, stroke_color=WARM_WHITE, stroke_width=1.2)
    torso = Ellipse(width=0.72, height=1.32, stroke_color=WARM_WHITE, stroke_width=1.2)
    torso.next_to(head, DOWN, buff=0.08)
    contour = VGroup(*[
        Ellipse(
            width=1.15 + i * 0.34,
            height=1.85 + i * 0.42,
            stroke_color=LIME,
            stroke_width=max(0.5, 1.25 - i * 0.13),
            stroke_opacity=max(0.12, 0.48 - i * 0.055),
        ).move_to(torso.get_center() + UP * 0.10)
        for i in range(6)
    ])
    return VGroup(contour, head, torso).move_to(ORIGIN)


class GroundingSignal(Scene):
    def construct(self) -> None:
        self.camera.background_color = WHITE

        room = RoundedRectangle(
            width=10.7,
            height=5.45,
            corner_radius=0.22,
            stroke_color=RULE,
            stroke_width=1.1,
        )
        inner_a = Line(LEFT * 1.6 + UP * 2.72, LEFT * 1.6 + UP * 1.25, color=RULE, stroke_width=1)
        inner_b = Line(RIGHT * 1.75 + DOWN * 2.72, RIGHT * 1.75 + DOWN * 1.45, color=RULE, stroke_width=1)
        inner_c = Line(LEFT * 5.35 + DOWN * 0.9, LEFT * 3.8 + DOWN * 0.9, color=RULE, stroke_width=1)

        positions = [
            LEFT * 4.55 + UP * 1.93,
            RIGHT * 4.55 + UP * 1.93,
            LEFT * 4.55 + DOWN * 1.93,
            RIGHT * 4.55 + DOWN * 1.93,
        ]
        nodes = VGroup(*[sensor_node(point, i == 0) for i, point in enumerate(positions)])

        self.play(Create(room), Create(inner_a), Create(inner_b), Create(inner_c), run_time=0.9)
        self.play(LaggedStart(*[FadeIn(node, scale=0.6) for node in nodes], lag_ratio=0.12), run_time=0.8)

        links = VGroup()
        for source in range(4):
            for target in range(4):
                if source == target:
                    continue
                direction = positions[target] - positions[source]
                normal = np.array([-direction[1], direction[0], 0])
                normal = normal / max(np.linalg.norm(normal), 0.001)
                links.add(wave_between(positions[source], positions[target], phase=(source * 4 + target) * 0.42).shift(normal * 0.045))

        self.play(LaggedStart(*[Create(link) for link in links], lag_ratio=0.035), run_time=1.5)

        presence = person_presence().shift(LEFT * 0.6)
        self.play(FadeIn(presence, scale=0.75), run_time=0.75)

        pulses = VGroup(*[
            Dot(positions[i % 4], radius=0.045, color=LIME).set_opacity(0.9)
            for i in range(12)
        ])
        self.add(pulses)
        pulse_moves = []
        link_index = 0
        for source in range(4):
            for target in range(4):
                if source == target:
                    continue
                pulse_moves.append(MoveAlongPath(pulses[link_index], links[link_index], rate_func=there_and_back))
                link_index += 1
        self.play(LaggedStart(*pulse_moves, lag_ratio=0.05), run_time=1.8)
        self.play(
            presence.animate.shift(RIGHT * 1.2),
            links.animate.set_stroke(opacity=0.88, width=2.0),
            run_time=1.0,
        )
        self.play(
            LaggedStart(*[Flash(node[2], color=LIME, flash_radius=0.42, line_length=0.12) for node in nodes], lag_ratio=0.12),
            run_time=1.0,
        )

        output_dots = VGroup(*[
            Dot(RIGHT * (i - 2) * 0.54 + DOWN * 2.92, radius=0.075, color=LIME if i in (0, 2, 3) else MUTED)
            for i in range(5)
        ])
        source_copy = VGroup(*[Dot(presence.get_center(), radius=0.055, color=LIME) for _ in range(5)])
        self.add(source_copy)
        self.play(LaggedStart(*[
            ReplacementTransform(source_copy[i], output_dots[i]) for i in range(5)
        ], lag_ratio=0.09), run_time=0.9)
        self.play(output_dots.animate.shift(UP * 0.18), run_time=0.3)
        self.wait(0.65)

        self.play(
            FadeOut(VGroup(room, inner_a, inner_b, inner_c, nodes, links, pulses, presence, output_dots)),
            run_time=0.65,
        )
