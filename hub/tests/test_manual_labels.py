"""Manual labels: persistence until the next press (the 3 s expiry is gone)."""
from gsense.collect import Collector


def test_manual_label_persists_until_next_press():
    c = Collector(None, None)
    c.add_manual(100.0, "fall")
    assert c.window_label(158.0, 160.0) == ("fall", "manual")     # a minute later: still active
    c.add_manual(200.0, "still")
    assert c.window_label(238.0, 240.0) == ("still", "manual")    # newest press wins
    assert c.window_label(150.0, 152.0) == ("fall", "manual")     # earlier window: earlier label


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
