#!/usr/bin/env python3
"""GroundingSense 자동 설정 — 꽂힌 보드를 전부 찾아 허브 1대 + 센서 N대로 굽고, Wi-Fi 를 USB 로 넣고, 화면을 연다.

    firmware/setup_all.py                         # 전부 자동 (Wi-Fi 는 물어봄)
    firmware/setup_all.py --ssid 집와이파이 --pass 비밀번호
    firmware/setup_all.py --wifi-only --ssid ... --pass ...      # 굽기 없이 허브 Wi-Fi 만
    firmware/setup_all.py --no-build                             # 이미 빌드된 out/ 사용

사람이 할 일: 보드들을 USB 로 꽂고 이 명령 한 번. 허브는 첫 번째(또는 전에 허브였던) 보드가 된다.
"""
import argparse, glob, json, os, re, subprocess, sys, time, urllib.request, webbrowser, getpass

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
STATE = os.path.join(REPO, ".claude", "skills", "grounding-setup", "state.json")
FQBN = "esp32:esp32:XIAO_ESP32C6:PartitionScheme=no_ota"
SKETCH = os.path.join(HERE, "csi-node")

def say(msg): print(f"\n▶ {msg}", flush=True)
def ok(msg): print(f"   ✔ {msg}", flush=True)
def warn(msg): print(f"   ! {msg}", flush=True)

def load_state():
    try: return json.load(open(STATE))
    except Exception: return {}
def save_state(d):
    os.makedirs(os.path.dirname(STATE), exist_ok=True); json.dump(d, open(STATE, "w"), ensure_ascii=False, indent=1)

def find_ports():
    try:
        from serial.tools import list_ports
        ports = [p.device for p in list_ports.comports() if (p.vid == 0x303A) or "usbmodem" in p.device or "ttyACM" in p.device]
    except Exception:
        ports = glob.glob("/dev/cu.usbmodem*") + glob.glob("/dev/ttyACM*")
    return sorted(set(ports))

def read_mac(port):
    try:
        out = subprocess.run(["esptool", "--port", port, "--chip", "esp32c6", "read-mac"], capture_output=True, text=True, timeout=40).stdout
    except Exception: return ""
    m = re.search(r"BASE MAC:\s*([0-9a-f:]{17})", out, re.I) or re.search(r"^MAC:\s*([0-9a-f:]{17})\s*$", out, re.I | re.M)
    return m.group(1).upper() if m else ""

def build():
    say("펌웨어 빌드 (hub.bin + sensor.bin)")
    r = subprocess.run(["bash", os.path.join(HERE, "build.sh"), "all"], capture_output=True, text=True)
    for ln in r.stdout.splitlines():
        if "->" in ln: ok(ln.strip())
    if r.returncode != 0: print(r.stdout[-2000:], r.stderr[-2000:]); sys.exit("빌드 실패")

def flash(port, role):
    r = subprocess.run(["arduino-cli", "upload", "-p", port, "--fqbn", FQBN, "--input-dir", os.path.join(SKETCH, f"build-{role}"), SKETCH], capture_output=True, text=True)
    if r.returncode != 0:
        warn(r.stdout[-600:] + r.stderr[-600:]); return False
    return True

def serial_session(port, seconds, send=None, want=None, reset=False):
    """read the board's log; optionally send one JSON line first; stop early when `want` regex matches"""
    import serial
    s = serial.Serial(port, 115200, timeout=0.5)
    if reset: s.dtr = False; s.rts = True; time.sleep(0.1); s.rts = False
    if send: time.sleep(0.3); s.write((send + "\n").encode())
    t0 = time.time(); buf = b""; hit = None
    while time.time() - t0 < seconds:
        buf += s.read(4096)
        if want:
            m = re.search(want, buf.decode("utf-8", "replace"))
            if m: hit = m; break
    s.close()
    return buf.decode("utf-8", "replace"), hit

def http(url, timeout=3):
    return json.load(urllib.request.urlopen(url, timeout=timeout))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ssid"); ap.add_argument("--pass", dest="pw"); ap.add_argument("--no-build", action="store_true")
    ap.add_argument("--wifi-only", action="store_true"); ap.add_argument("--no-open", action="store_true"); ap.add_argument("--hub-mac")
    a = ap.parse_args()
    st = load_state(); boards = st.setdefault("boards", {})

    say("보드 찾기 (USB)")
    ports = find_ports()
    if not ports: sys.exit("보드가 안 보여요. 데이터 USB 케이블로 꽂고(BOOT 버튼 누른 채) 다시 실행하세요.")
    macs = {p: read_mac(p) for p in ports}
    for p, m in macs.items(): ok(f"{p}  {m or 'MAC ?'}")
    hub_mac = a.hub_mac or st.get("hub_mac")
    if not hub_mac or hub_mac not in macs.values():
        hub_mac = macs[ports[0]]; warn(f"허브가 정해져 있지 않아 첫 보드 {ports[0]} 를 허브로 정합니다")
    roles = {p: ("hub" if macs[p] == hub_mac else "sensor") for p in ports}
    hub_port = [p for p in ports if roles[p] == "hub"][0]
    ok(f"허브: {hub_port}  ·  센서 {len(ports) - 1}대: {', '.join(p for p in ports if roles[p] == 'sensor') or '(없음)'}")

    if not a.wifi_only:
        if not a.no_build: build()
        say(f"굽기 ({len(ports)}대)")
        for p in ports:
            role = roles[p]
            if flash(p, role):
                ok(f"{p} ← {role}.bin"); boards[macs[p]] = {"role": role, "flashed": time.strftime("%Y-%m-%d %H:%M"), "port": p}
            else: warn(f"{p} 굽기 실패 — BOOT 버튼 누른 채 다시 꽂고 재실행")
        st["hub_mac"] = hub_mac; st["firmware"] = "0.7"; st["boards_total"] = max(st.get("boards_total", 0), len(ports)); save_state(st)
        time.sleep(2)

    # --- Wi-Fi into the hub over USB
    ssid, pw = a.ssid, a.pw
    if not ssid and sys.stdin.isatty():
        print("\n집 Wi-Fi(2.4 GHz) 이름을 입력하세요 (그냥 Enter = 건너뛰기, 나중에 폰으로 'GroundingSense-Setup' 에서 설정):")
        ssid = input("  Wi-Fi 이름: ").strip()
        if ssid: pw = getpass.getpass("  비밀번호: ")
    ip = None
    say("허브 확인" + (f" + Wi-Fi '{ssid}' 넣기" if ssid else ""))
    log, hit = serial_session(hub_port, 45, send=json.dumps({"wifi": {"ssid": ssid, "pass": pw or ""}}, ensure_ascii=False) if ssid else None,
                              want=r"\[wifi\] ip=(\d+\.\d+\.\d+\.\d+)", reset=not ssid)
    if not hit:
        log2, hit = serial_session(hub_port, 2, send='{"status":true}', want=r"ip=(\d+\.\d+\.\d+\.\d+)"); log += log2
        if hit and hit.group(1) == "0.0.0.0": hit = None
    if hit: ip = hit.group(1); ok(f"허브 Wi-Fi 연결됨: http://{ip}/  (http://groundingsense.local/)")
    else:
        warn("허브가 아직 Wi-Fi 에 안 붙었어요. 2.4 GHz 인지·비밀번호를 확인하거나, 폰에서 Wi-Fi 'GroundingSense-Setup' 에 붙어 설정 화면에서 넣어 주세요.")
        for ln in log.splitlines():
            if ln.startswith(("[wifi]", "[setup]")): print("     " + ln)
    if "[radar] ok" in log or "radar=1" in log: ok("허브 레이더 OK")

    # --- sensors: did they get their numbers?
    say("센서 번호 확인 (허브가 자동 배정)")
    got = {}
    if ip:
        for _ in range(30):
            try:
                nodes = http(f"http://{ip}/api/nodes")["nodes"]
                got = {k: v for k, v in nodes.items() if v.get("role") == "sensor" and v.get("online")}
                if len(got) >= len(ports) - 1: break
            except Exception: pass
            time.sleep(2)
        for k, v in sorted(got.items()): ok(f"센서 번호 {v['node_id']}  {v.get('mac','')}  레이더 {'OK' if v.get('radar') else '-'}")
    else:                                              # no Wi-Fi yet: ask each sensor over USB
        time.sleep(15)
        for p in ports:
            if roles[p] != "sensor": continue
            for _ in range(3):
                _, hit = serial_session(p, 4, send='{"status":true}', want=r"\[status\] role=sensor id=(\d+) radar=(\d)[^\n]*peers=(\d+)")
                if hit and hit.group(1) != "0": got[p] = hit; ok(f"{p}: 센서 번호 {hit.group(1)}  레이더 {'OK' if hit.group(2) == '1' else '-'}  이웃 {hit.group(3)}대"); break
                time.sleep(5)
            else: warn(f"{p}: 아직 번호를 못 받음 (허브가 안 들림)")
    missing = (len(ports) - 1) - len(got)
    if missing > 0: warn(f"센서 {missing}대가 아직 안 보여요 — 전원을 껐다 켜면 20초 안에 붙습니다")

    # --- server (lab station) on this laptop
    say("서버(노트북) 확인")
    try:
        h = http("http://127.0.0.1:8000/api/health"); ok(f"서버 실행 중 ({h.get('advertise')})")
    except Exception:
        subprocess.Popen(["bash", os.path.join(REPO, "hub", "start_lab.sh")], stdout=open(os.path.join(REPO, "hub", "lab.log"), "a"), stderr=subprocess.STDOUT, env={**os.environ, "GS_MQTT": os.environ.get("GS_MQTT", "0")})
        for _ in range(40):
            try: h = http("http://127.0.0.1:8000/api/health"); ok(f"서버 시작됨 ({h.get('advertise')})"); break
            except Exception: time.sleep(0.5)
    if ip:
        for _ in range(20):
            try:
                snap = http("http://127.0.0.1:8000/api/hub_snapshot")
                if snap.get("ok") and snap["snapshot"].get("hub_addr") == ip: ok(f"허브 → 서버 전송 확인 (요약 패킷 {snap['received']}개)"); break
            except Exception: pass
            time.sleep(2)
        else: warn("서버가 아직 허브 값을 못 받았어요 — 노트북과 허브가 같은 Wi-Fi 인지 확인")
        if not a.no_open:
            try: webbrowser.open(f"http://{ip}/")
            except Exception: pass
    print("\n끝. 허브 화면: " + (f"http://{ip}/" if ip else "(Wi-Fi 연결 후 http://groundingsense.local/)") + "   서버 화면: http://127.0.0.1:8000/room")

if __name__ == "__main__":
    main()
