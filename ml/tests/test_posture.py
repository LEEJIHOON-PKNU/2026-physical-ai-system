import numpy as np

from gsense_ml.posture import Track, posture_from_keypoints, torso_angle_deg


def person(shoulder_y, hip_y, knee_y, ankle_y, x=100.0, dx_knee=0.0, dx_hip=0.0, horizontal=False):
    kp = np.zeros((17, 3), dtype=np.float32)
    if horizontal:   # lying along x
        kp[5] = (x, 200, .9); kp[6] = (x, 210, .9); kp[11] = (x + 80, 200, .9); kp[12] = (x + 80, 210, .9)
        kp[13] = (x + 130, 205, .9); kp[14] = (x + 130, 212, .9); kp[15] = (x + 180, 205, .9); kp[16] = (x + 180, 212, .9)
        return kp
    kp[5] = (x - 15, shoulder_y, .9); kp[6] = (x + 15, shoulder_y, .9)
    kp[11] = (x - 10 + dx_hip, hip_y, .9); kp[12] = (x + 10 + dx_hip, hip_y, .9)
    kp[13] = (x - 10 + dx_knee, knee_y, .9); kp[14] = (x + 10 + dx_knee, knee_y, .9)
    kp[15] = (x - 10, ankle_y, .9); kp[16] = (x + 10, ankle_y, .9)
    return kp


def test_standing():
    kp = person(100, 200, 300, 400)
    assert torso_angle_deg(kp) < 5
    assert posture_from_keypoints(kp, (60, 320)) == "standing"


def test_sitting():
    kp = person(100, 200, 200, 300, dx_knee=60)     # knees forward, shins down -> ~90 deg
    assert posture_from_keypoints(kp, (90, 220)) == "sitting"


def test_lying():
    kp = person(0, 0, 0, 0, horizontal=True)
    assert posture_from_keypoints(kp, (200, 40)) == "lying"


def test_fall_sequence():
    tr = Track()
    t = 0.0
    # standing and still for 2 s
    for i in range(30):
        t = i / 15
        tr.update(t, "standing", np.array([0.5, 0.40]), 3.0)
    # sudden drop over 0.6 s to lying
    for i in range(9):
        t = 2.0 + i / 15
        frac = (i + 1) / 9
        out = tr.update(t, "lying" if frac > 0.5 else "bending", np.array([0.5, 0.40 + 0.35 * frac]), 3 + 80 * frac)
    assert out["activity"] == "fall"
    # stays lying -> still fall within latch
    for i in range(30):
        t = 2.6 + i / 15
        out = tr.update(t, "lying", np.array([0.5, 0.75]), 85.0)
    assert out["activity"] == "fall"
    # 12 s later, still lying -> "lying" (latch expired)
    out = tr.update(15.0, "lying", np.array([0.5, 0.75]), 85.0)
    assert out["activity"] == "lying"


def test_walking():
    tr = Track()
    for i in range(30):
        t = i / 15
        out = tr.update(t, "standing", np.array([0.2 + 0.02 * i, 0.4]), 2.0)
    assert out["activity"] == "walking"
