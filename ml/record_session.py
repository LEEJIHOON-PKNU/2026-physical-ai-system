"""One-command data collection: start a hub recording + run the camera labeller.

    .venv/bin/python record_session.py --name walk-lab --source 0 --minutes 5 [--scene] [--show]

The ESP nodes stream CSI/radar to the hub the whole time; this script only
(1) opens a session on the hub, (2) runs the labeller so every frame's activity
lands in the session's labels.jsonl, (3) closes the session.  Ctrl-C is safe.
"""
from __future__ import annotations

import argparse
import os
import signal
import subprocess
import sys
import time

import httpx

HUB = os.environ.get("GS_HUB_URL", "http://127.0.0.1:8000")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="session")
    ap.add_argument("--source", default="0")
    ap.add_argument("--minutes", type=float, default=0, help="0 = until Ctrl-C")
    ap.add_argument("--scene", action="store_true")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--hub", default=HUB)
    ap.add_argument("--subject", default="", help="who is being recorded (for meta)")
    ap.add_argument("--room", default="")
    a = ap.parse_args()

    c = httpx.Client(timeout=5)
    h = c.get(f"{a.hub}/api/health").json()
    print(f"[record] hub {a.hub} ok, advertising {h.get('advertise')}")
    nodes = c.get(f"{a.hub}/api/nodes").json()["nodes"]
    online = [n for n in nodes.values() if n["online"]]
    print(f"[record] nodes online: {[n['name'] for n in online]}")
    if not online:
        print("[record] WARNING: no nodes streaming; recording anyway (labels only)")
    r = c.post(f"{a.hub}/api/record/start", json={"name": a.name, "meta": {"subject": a.subject, "room": a.room,
                                                                           "camera": a.source}}).json()
    print(f"[record] session {r['session_id']} -> {r['dir']}")

    cmd = [sys.executable, "-m", "gsense_ml.labeler", "--source", a.source, "--hub", a.hub,
           "--out", os.path.join(r["dir"], "labels_camera.jsonl")]
    if a.scene: cmd.append("--scene")
    if a.show: cmd.append("--show")
    proc = subprocess.Popen(cmd)
    t0 = time.time()
    try:
        while proc.poll() is None:
            if a.minutes and time.time() - t0 > a.minutes * 60:
                break
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        if proc.poll() is None:
            proc.send_signal(signal.SIGINT)
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
        meta = c.post(f"{a.hub}/api/record/stop").json()
        print(f"[record] stopped: {meta}")


if __name__ == "__main__":
    main()
