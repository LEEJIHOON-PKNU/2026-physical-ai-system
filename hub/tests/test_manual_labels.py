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
