"""누른 라벨이 언제까지 유효한가.

옛 3초 만료는 없앴다. 대신 클래스마다 유효 시간을 둔다 -- 낙상만 4초다.
버튼을 눌러 놓고 40~80초를 녹화한 638창이 "낙상"으로 학습에 들어가는 바람에
모델이 "낙상 = 조용한 신호" 를 배웠기 때문이다 (docs/FALL.md).
"""
from gsense.collect import LABEL_MAX_DEFAULT_S, Collector


def test_정지_계열_라벨은_다음_버튼까지_유지된다():
    c = Collector(None, None)
    c.add_manual(100.0, "still")
    assert c.window_label(158.0, 160.0) == ("still", "manual")    # 1분 뒤에도 유효 (5분 앉아 있기는 정상)
    c.add_manual(200.0, "sit")
    assert c.window_label(238.0, 240.0) == ("sit", "manual")      # 최근 버튼이 이긴다
    assert c.window_label(150.0, 152.0) == ("still", "manual")    # 이전 창은 이전 라벨


def test_낙상_라벨은_4초_뒤에_만료된다():
    c = Collector(None, None)
    c.add_manual(100.0, "fall")
    assert c.window_label(102.0, 103.0) == ("fall", "manual")     # 사건 안
    assert c.window_label(158.0, 160.0) == (None, "")             # 1분 뒤는 낙상이 아니라 그냥 정지


def test_켜_두고_잊은_세션도_언젠가는_만료된다():
    c = Collector(None, None)
    c.add_manual(0.0, "sit")
    assert c.window_label(LABEL_MAX_DEFAULT_S + 10, LABEL_MAX_DEFAULT_S + 12) == (None, "")


def test_no_manual_falls_through_to_camera():
    c = Collector(None, None)
    c.cam_labels.append((10.0, "cam", "walking"))
    assert c.window_label(9.0, 11.0) == ("walk", "camera")


def test_engine_auto_calibrates_from_radar_quiet():
    import numpy as np
    from gsense.inference import Engine
    from gsense.store import Store
    eng = Engine(Store())
    assert eng.baseline is None and eng.th.motion_on == 0.06
    eng._quiet.extend([0.30 + 0.02 * (i % 5) for i in range(80)])   # busy-room floor ~0.33
    eng._auto_calibrate()
    assert eng.baseline is not None
    assert eng.th.motion_on > 0.6 and eng.th.motion_off > 0.4       # thresholds rise above the floor
