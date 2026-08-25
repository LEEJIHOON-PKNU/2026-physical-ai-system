"""End-to-end smoke without hardware: hub + simulator (CSI/radar/vitals) + REST + WS
+ camera-pose ingest + protocol labels + SQLite + export + dataset + train + C export.

    .venv/bin/python tests/smoke_e2e.py
"""
import asyncio, json, math, os, subprocess, sys, time, pathlib, zipfile, io
import httpx, websockets

ROOT = pathlib.Path(__file__).resolve().parents[1]
PY = str(ROOT / ".venv" / "bin" / "python")
DATA = ROOT / "data-smoke"
env = dict(os.environ, GS_MQTT="0", GS_API_PORT="8011", GS_HTTPS_PORT="0", GS_UDP_PORT="5011", GS_DATA_DIR=str(DATA),
           GS_MODEL=str(DATA / "latest.pkl"))     # the /api/train step must not overwrite the real ml/models/latest.pkl
import shutil; shutil.rmtree(DATA, ignore_errors=True)
hub = subprocess.Popen([PY, "main.py"], cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
base = "http://127.0.0.1:8011"
fails = []
def check(cond, msg):
    print(("  ok:   " if cond else "  FAIL: ") + msg)
    if not cond: fails.append(msg)

def mp_landmarks(kind: str, t: float):
    """33 MediaPipe landmarks (x,y,z,vis) for a synthetic standing / lying person."""
    lm = [[0.5, 0.5, 0.0, 0.9] for _ in range(33)]
    if kind == "stand":
        pts = {0: (0.5, 0.12), 11: (0.42, 0.28), 12: (0.58, 0.28), 13: (0.38, 0.42), 14: (0.62, 0.42), 15: (0.36, 0.55), 16: (0.64, 0.55),
               23: (0.45, 0.55), 24: (0.55, 0.55), 25: (0.45, 0.75), 26: (0.55, 0.75), 27: (0.45, 0.95), 28: (0.55, 0.95)}
        sway = 0.08 * math.sin(t * 2.5)   # walking: hip moves sideways
    else:  # lying: horizontal body
        pts = {0: (0.12, 0.6), 11: (0.28, 0.55), 12: (0.28, 0.65), 13: (0.4, 0.5), 14: (0.4, 0.7), 15: (0.5, 0.48), 16: (0.5, 0.72),
               23: (0.55, 0.55), 24: (0.55, 0.65), 25: (0.72, 0.55), 26: (0.72, 0.65), 27: (0.9, 0.55), 28: (0.9, 0.65)}
        sway = 0.0
    for i, (x, y) in pts.items():
        lm[i] = [x + sway, y, 0.0, 0.95]
    xs = [p[0] for p in lm]; ys = [p[1] for p in lm]
    return lm, [max(xs) - min(xs), max(ys) - min(ys)]

try:
    for _ in range(60):
        try:
            if httpx.get(base + "/api/health", timeout=1).status_code == 200:
                break
        except Exception:
            time.sleep(0.5)
    else:
        raise SystemExit("hub did not start")
    h = httpx.get(base + "/api/health").json(); print("health:", h["advertise"], "db:", h["db"]["path"])
    check(httpx.get(base + "/collect").status_code == 200 and "데이터 수집" in httpx.get(base + "/collect").text, "collect page served")
    check("basic" in httpx.get(base + "/api/collect/protocols").json(), "protocols listed")
    q = httpx.get(base + "/api/qr").json(); check("http" in q and q.get("svg", "") .startswith("<svg") , "qr endpoint")
    sim = subprocess.Popen([PY, "-m", "gsense.simulator", "--port", "5011", "--nodes", "3", "--hz", "50",
                            "--scenario", "mixed", "--duration", "24"], cwd=ROOT, env=env)
    r = httpx.post(base + "/api/record/start", json={"name": "smoke", "meta": {"subject": "tester", "room": "lab", "scenario": "basic"}}).json(); print("record:", r["session_id"])
    sid = r["session_id"]; sdir = pathlib.Path(r["dir"])
    pr = httpx.post(base + "/api/collect/protocol/start", json={"name": "basic"}).json(); check(pr.get("running"), "protocol running: " + str(pr.get("step", {}).get("text")))

    async def ws_probe():
        async with websockets.connect("ws://127.0.0.1:8011/ws") as ws:
            got = {}
            t0 = time.time()
            while time.time() - t0 < 5:
                m = json.loads(await ws.recv())
                got[m["type"]] = got.get(m["type"], 0) + 1
            return got
    got = asyncio.run(ws_probe()); print("ws messages:", got); check("state" in got, "ws streams state")
    # camera pose ingest: 6 s standing/walking then 6 s lying, 8 fps batches like the browser
    t_start = time.time(); last = None
    for i in range(12 * 4):
        kind = "stand" if i < 24 else "lie"
        frames = []
        for k in range(2):
            t = time.time() + k * 0.125
            lm, box = mp_landmarks(kind, t)
            frames.append({"t": t, "n_persons": 1, "landmarks": lm, "box_wh": box})
        last = httpx.post(base + "/api/pose", json={"source": "phone-test", "frames": frames}).json()
        time.sleep(0.25)
    print("pose latest:", last["latest"]["activity"], last["latest"]["posture"], "label:", last["current_label"], last["label_source"])
    check(last["latest"]["posture"] == "lying", "lying recognised from landmarks")
    check(last["current_label"] == "lie" and last["label_source"] == "camera", "window label comes from the camera")
    # manual label wins
    httpx.post(base + "/api/labels", json={"label": "fall", "source": "manual"})
    time.sleep(1.2)
    st = httpx.get(base + "/api/collect/status").json(); print("collect status:", st["current_label"], st["label_source"], "windows:", st["windows_written"], "pose fps:", st["pose_fps"])
    check(st["current_label"] == "fall" and st["label_source"] == "manual", "manual label overrides camera")
    check(st.get("links_alive", 0) > 0 and st.get("stream_ok"), f"status reports live stream (links {st.get('links_alive')})")
    # quick capture through the server: stream verified, label applied, closed after `seconds`
    q = httpx.post(base + "/api/collect/quick", json={"label": "sit", "seconds": 2}).json(); print("quick:", {k: q.get(k) for k in ("ok", "label", "links", "started_here")})
    check(q.get("ok") and q.get("links", 0) > 0 and not q.get("started_here"), "quick capture accepted on the open session")
    time.sleep(2.6)
    st = httpx.get(base + "/api/collect/status").json()
    check(st.get("quick") is None and st["current_label"] in ("", None), "quick capture closed its label")
    state = httpx.get(base + "/api/state").json(); print("state:", {k: state[k] for k in ("state", "activity", "motion_index", "n_links", "n_radars")}, "vitals:", state.get("vitals"), "cadence:", state.get("cadence_hz"))
    check("vitals" in state and "cadence_hz" in state, "state carries vitals/cadence")
    vit = httpx.get(base + "/api/vitals").json(); print("vitals nodes:", [(v["node_id"], v["bpm"], v["cadence_hz"]) for v in vit["nodes"]])
    check(len(vit["nodes"]) == 3, "vital reports from 3 simulated nodes")
    nodes = httpx.get(base + "/api/nodes").json(); check(nodes["nodes"]["1"]["vital"] is not None, "node snapshot has vital")
    sim.wait()
    time.sleep(1.0)
    print("stop:", httpx.post(base + "/api/record/stop").json()["meta"]["duration_s"], "s")
    sess = httpx.get(base + "/api/sessions").json(); s0 = [s for s in sess if s["session_id"] == sid][0]
    print("session:", s0["counts"], "labelled:", s0["labelled_windows"], s0.get("label_dist"))
    check(s0["counts"]["windows"] > 20 and s0["labelled_windows"] > 10, "windows + labels stored in sqlite")
    check(s0["counts"]["vitals"] >= 6 and s0["counts"]["pose_frames"] >= 40, "vitals + pose frames stored")
    dbs = httpx.get(base + "/api/db/stats").json(); print("db:", {k: dbs[k] for k in ("sessions", "windows", "pose_frames", "vitals", "events")}, dbs["label_dist"])
    z = httpx.get(base + f"/api/sessions/{sid}/export.zip"); zf = zipfile.ZipFile(io.BytesIO(z.content)); names = zf.namelist(); print("export:", names)
    check("windows.csv" in names and "pose_keypoints.npz" in names and any(n.startswith("raw/") for n in names), "export zip has tables + raw")
    db_file = httpx.get(base + "/api/db/download"); check(db_file.status_code == 200 and len(db_file.content) > 10000, f"db download {len(db_file.content)} B")
    ds = httpx.get(base + "/api/dataset.npz"); check(ds.status_code == 200, "dataset.npz")
    (DATA / "ds.npz").write_bytes(ds.content)
    import numpy as np
    zz = np.load(DATA / "ds.npz"); print("dataset:", zz["X"].shape, sorted(set(zz["y"].tolist())), [n for n in zz["feature_names"] if n.startswith("v_")])
    check("v_cadence_hz" in list(zz["feature_names"]), "vital columns in dataset")
    # train from the DB via the ml venv, export the edge tree to a temp header and compile it against edge_model.h
    ml = ROOT.parent / "ml"
    hdr = DATA / "model_params.h"
    out = subprocess.run([str(ml / ".venv/bin/python"), "-m", "gsense_ml.train", "--db", str(DATA / "gsense.db"), "-o", str(DATA / "model.pkl"),
                          "--export-c", str(hdr), "--report", str(DATA / "report.json")], cwd=ml, capture_output=True, text=True)
    print(out.stdout.strip().splitlines()[-2:] if out.stdout.strip() else out.stderr[-1200:])
    check(out.returncode == 0 and hdr.exists(), "train --db + --export-c")
    rep = json.loads((DATA / "report.json").read_text()); print("report:", rep["n"], rep["classes"], "edge nodes", rep["edge_nodes"])
    fw = ROOT.parent / "firmware" / "csi-node"
    test_cpp = DATA / "edge_test.cpp"
    test_cpp.write_text('#include <cstdio>\n#include "model_params.h"\n#define MODEL_PARAMS_INCLUDED\n' +
                        (fw / "edge_model.h").read_text().replace('#include "model_params.h"', '') +
                        '\nint main(){ float f[10]={0.2f,0.1f,1.8f,0.9f,1,80,20,2.0f,0,0}; float c; unsigned k=edge::predict(f,&c); printf("edge predict walk-ish -> %s (%.2f)\\n", edge::className(k), c); float g[10]={0.01f,0,0,0,2,3,45,1.5f,0.8f,12}; k=edge::predict(g,&c); printf("edge predict lie-ish -> %s (%.2f)\\n", edge::className(k), c); return 0; }\n')
    cc = subprocess.run(["c++", "-std=c++17", "-I", str(DATA), str(test_cpp), "-o", str(DATA / "edge_test")], capture_output=True, text=True)
    check(cc.returncode == 0, "generated model_params.h compiles with edge_model.h " + cc.stderr[-300:])
    if cc.returncode == 0:
        print(subprocess.run([str(DATA / "edge_test")], capture_output=True, text=True).stdout.strip())
    # /api/train through the server (background) should accept
    tr = httpx.post(base + "/api/train", json={"export_firmware": False}).json(); check(tr.get("ok"), "POST /api/train accepted")
    for _ in range(60):
        s = httpx.get(base + "/api/train/status").json()
        if not s["running"]: break
        time.sleep(1)
    print("train status:", "running" if s["running"] else "done", "report:", bool(s.get("report")), s["log"].strip().splitlines()[-1][:80] if s["log"].strip() else "")
    check(bool(s.get("report")), "/api/train finished with a report")
    print("events:", [(e["kind"], e["severity"]) for e in httpx.get(base + "/api/events").json()][:5])
    print("SMOKE " + ("OK" if not fails else f"FAILED ({len(fails)})"))
finally:
    hub.terminate()
    try:
        print("--- hub log tail ---"); print("".join(hub.stdout.readlines()[-8:]))
    except Exception:
        pass
sys.exit(1 if fails else 0)
