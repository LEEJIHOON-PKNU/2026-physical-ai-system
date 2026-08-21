"""Camera auto-labeller: YOLO26-pose (+ optional YOLOE scene context) -> labels.jsonl

    .venv/bin/python -m gsense_ml.labeler --source 0                 # webcam / iPhone Continuity Camera
    .venv/bin/python -m gsense_ml.labeler --source rtsp://phone:8554/live
    .venv/bin/python -m gsense_ml.labeler --source clip.mp4 --no-hub

Every frame: detect people -> keypoints -> posture/activity (posture.py).  The
label stream is (a) appended to the hub's open recording session through
POST /api/labels so it is time-aligned with the CSI/radar stream on the hub
clock, and (b) written locally to labels.jsonl.  Only labels leave this
process; frames are never stored unless --save-video is given (for debugging).

YOLOE (open-vocabulary) is optional: with --scene it detects bed/sofa/chair/
floor-mat with text prompts, so "lying" can be split into lying_bed (sleep)
vs lying_floor (fall-like) by checking where the hips are.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import cv2
import numpy as np

from .posture import Track, hip_norm, posture_from_keypoints, torso_angle_deg

try:
    import httpx
except ImportError:  # pragma: no cover
    httpx = None

SCENE_PROMPTS = ["bed", "sofa", "chair", "wheelchair", "floor mat", "table"]


def open_source(src: str):
    if src.isdigit():
        cap = cv2.VideoCapture(int(src))
    else:
        cap = cv2.VideoCapture(src)
    if not cap.isOpened():
        raise SystemExit(f"cannot open camera/video source: {src}")
    return cap


class HubLink:
    def __init__(self, url: str | None):
        self.url = url.rstrip("/") if url else None
        self.client = httpx.Client(timeout=2.0) if (url and httpx) else None
        self.ok = False

    def post_label(self, rec: dict) -> None:
        if not self.client:
            return
        try:
            r = self.client.post(f"{self.url}/api/labels", json={"t": rec["t"], "label": rec["activity"],
                                                                "source": "camera", "extra": rec})
            self.ok = r.status_code == 200
        except Exception:
            self.ok = False


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="0", help="camera index, video file or stream URL")
    ap.add_argument("--pose-model", default="yolo26n-pose.pt")
    ap.add_argument("--scene", action="store_true", help="also run YOLOE scene detection (bed/sofa/chair)")
    ap.add_argument("--scene-model", default="yoloe-26s-seg.pt")
    ap.add_argument("--hub", default=os.environ.get("GS_HUB_URL", "http://127.0.0.1:8000"))
    ap.add_argument("--no-hub", action="store_true")
    ap.add_argument("--out", default="labels.jsonl")
    ap.add_argument("--every", type=int, default=1, help="process every Nth frame")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--save-video", default="", help="debug only: write annotated video")
    ap.add_argument("--max-frames", type=int, default=0)
    ap.add_argument("--device", default="")
    a = ap.parse_args(argv)

    from ultralytics import YOLO
    pose = YOLO(a.pose_model)
    scene = None
    if a.scene:
        scene = YOLO(a.scene_model)
        try:
            scene.set_classes(SCENE_PROMPTS, scene.get_text_pe(SCENE_PROMPTS))
        except Exception as e:  # noqa: BLE001
            print(f"[labeler] YOLOE text prompts failed ({e}); scene disabled"); scene = None

    cap = open_source(a.source)
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 640, int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 480
    fps_src = cap.get(cv2.CAP_PROP_FPS) or 15.0
    is_file = not a.source.isdigit() and Path(a.source).exists()
    hub = HubLink(None if a.no_hub else a.hub)
    out_f = open(a.out, "a")
    writer = None
    if a.save_video:
        writer = cv2.VideoWriter(a.save_video, cv2.VideoWriter_fourcc(*"mp4v"), fps_src, (W, H))
    track = Track(fps_hint=fps_src)
    print(f"[labeler] source={a.source} {W}x{H} @ {fps_src:.1f} fps, pose={a.pose_model}, hub={'off' if a.no_hub else a.hub}")

    n = 0; t_start = time.time(); last_print = 0.0; last_label = None
    scene_boxes: list[tuple[str, tuple]] = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        n += 1
        if a.max_frames and n > a.max_frames:
            break
        if n % a.every:
            continue
        t = (t_start + (n / fps_src)) if is_file else time.time()

        res = pose.predict(frame, imgsz=a.imgsz, verbose=False, device=a.device or None)[0]
        persons = []
        if res.keypoints is not None and res.boxes is not None and len(res.boxes):
            kps = res.keypoints.data.cpu().numpy()          # [N, 17, 3]
            boxes = res.boxes.xyxy.cpu().numpy(); confs = res.boxes.conf.cpu().numpy()
            for kp, box, c in zip(kps, boxes, confs):
                persons.append((float(c), kp, box))
        persons.sort(key=lambda p: -p[0])

        if scene is not None and n % 30 == 0:
            sres = scene.predict(frame, imgsz=a.imgsz, verbose=False, device=a.device or None)[0]
            scene_boxes = []
            if sres.boxes is not None:
                for b, k in zip(sres.boxes.xyxy.cpu().numpy(), sres.boxes.cls.cpu().numpy()):
                    scene_boxes.append((SCENE_PROMPTS[int(k)], tuple(b)))

        if persons:
            conf, kp, box = persons[0]
            bw, bh = float(box[2] - box[0]), float(box[3] - box[1])
            posture = posture_from_keypoints(kp, (bw, bh))
            hn = hip_norm(kp, (W, H))
            ta = torso_angle_deg(kp)
            out = track.update(t, posture, hn, ta)
            # scene context: where are the hips?
            context = "floor"
            if hn is not None and scene_boxes:
                hx, hy = hn[0] * W, hn[1] * H
                for name, (x1, y1, x2, y2) in scene_boxes:
                    if x1 <= hx <= x2 and y1 <= hy <= y2:
                        context = name; break
            activity = out["activity"]
            if activity == "lying":
                activity = "lying_bed" if context in ("bed", "sofa") else "lying_floor"
            rec = {"t": t, "n_persons": len(persons), "conf": round(conf, 3), "posture": out["posture"],
                   "activity": activity, "speed": out["speed"], "torso_deg": None if ta is None else round(ta, 1),
                   "hip": None if hn is None else [round(float(hn[0]), 4), round(float(hn[1]), 4)],
                   "context": context, "fall_latched": out["fall_latched"]}
        else:
            rec = {"t": t, "n_persons": 0, "conf": 0.0, "posture": "none", "activity": "empty", "speed": 0.0,
                   "torso_deg": None, "hip": None, "context": "", "fall_latched": False}

        out_f.write(json.dumps(rec) + "\n")
        if rec["activity"] != last_label or n % int(max(1, fps_src)) == 0:
            hub.post_label(rec)
        last_label = rec["activity"]

        if a.show or writer is not None:
            vis = res.plot()
            for name, (x1, y1, x2, y2) in scene_boxes:
                cv2.rectangle(vis, (int(x1), int(y1)), (int(x2), int(y2)), (200, 120, 0), 1)
                cv2.putText(vis, name, (int(x1), int(y1) - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 120, 0), 1)
            color = (0, 0, 255) if rec["activity"] == "fall" else (0, 200, 0)
            cv2.putText(vis, f"{rec['activity']}  ({rec['posture']})  hub:{'ok' if hub.ok else '-'}", (10, 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)
            if writer is not None:
                writer.write(vis)
            if a.show:
                cv2.imshow("GroundingSense labeler", vis)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
        if time.time() - last_print > 2.0:
            last_print = time.time()
            print(f"[labeler] frame {n} {rec['activity']:<12} persons={rec['n_persons']} hub={'ok' if hub.ok else '-'}", file=sys.stderr)

    cap.release(); out_f.close()
    if writer is not None:
        writer.release()
    print(f"[labeler] done, {n} frames -> {a.out}")


if __name__ == "__main__":
    main()
