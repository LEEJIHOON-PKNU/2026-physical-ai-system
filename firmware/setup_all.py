#!/usr/bin/env python3
"""GroundingSense 자동 설정. 꽂힌 보드를 전부 찾아 허브 1대 + 센서 N대로 굽고, 화면을 연다.

    firmware/setup_all.py            # 전부 자동
    firmware/setup_all.py --wifi-only    # 굽기 없이, 허브 Wi-Fi 설정(블루투스)만 다시
    firmware/setup_all.py --no-build     # 이미 빌드된 build-*/ 사용

USB 는 프로그램을 넣을 때만 쓴다. **허브 Wi-Fi 는 USB 로 넣지 않는다.** 자격증명이 없는 허브는
부팅하면서 블루투스 프로비저닝(PROV_GroundingSense)을 열고, 노트북 크롬 설정 도구로 넣는다.
이 스크립트는 시리얼을 읽기만 하고(로그 확인), 설정은 블루투스 쪽으로 넘긴다.

사람이 할 일: 보드들을 USB 로 꽂고 이 명령 한 번, 그다음 열리는 페이지에서 Wi-Fi 고르기.
"""
import argparse, glob, json, os, re, subprocess, sys, time, urllib.request, webbrowser

SETUP_URL = "https://pknu-leejihoon.github.io/groundingsense-setup/"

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

def hub_ip_now():
    """USB 없이 허브 주소를 찾는다: mDNS(groundingsense.local) 또는 랩 스테이션이 받은 비콘."""
    try:
        for nid, n in http("http://groundingsense.local/api/nodes", 2)["nodes"].items():
            if n.get("role") == "hub" and n.get("ip") and n["ip"] != "0.0.0.0": return n["ip"]
    except Exception: pass
    try:
        s = http("http://127.0.0.1:8000/api/hub_snapshot", 2)
        if s.get("ok") and s["snapshot"].get("hub_addr"): return s["snapshot"]["hub_addr"]
    except Exception: pass
    return None

def wait_for_hub(seconds):
    """사람이 설정 페이지에서 Wi-Fi 를 넣는 동안 허브가 올라오길 기다린다 (시리얼 안 씀)."""
    t0 = time.time()
    while time.time() - t0 < seconds:
        ip = hub_ip_now()
        if ip: return ip
        time.sleep(3)
    return None

def provision_over_bluetooth(no_open, wait_s=240):
    """Wi-Fi 는 USB 가 아니라 블루투스로 넣는다. 페이지를 열어 주고 허브가 붙기를 기다린다."""
    say("허브 Wi-Fi 넣기 (블루투스, USB 아님)")
    print(f"   노트북 크롬에서: {SETUP_URL}")
    print("   [허브 찾기] → 목록에서 PROV_GroundingSense → Wi-Fi 고르고 비밀번호")
    if not no_open:
        try: webbrowser.open(SETUP_URL)
        except Exception: pass
    return wait_for_hub(wait_s)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-build", action="store_true")
    ap.add_argument("--wifi-only", action="store_true"); ap.add_argument("--no-open", action="store_true"); ap.add_argument("--hub-mac")
    a = ap.parse_args()
    st = load_state(); boards = st.setdefault("boards", {})

    ports, macs, roles, hub_port, log = [], {}, {}, None, ""
    hub_mac = a.hub_mac or st.get("hub_mac")

    if a.wifi_only:                       # 굽지 않는다: 보드를 USB 로 꽂을 필요도 없다
        ok("굽기 건너뜀 (--wifi-only). 허브에 전원만 들어와 있으면 된다")
    else:
        say("보드 찾기 (USB, 프로그램 넣을 때만 쓴다)")
        ports = find_ports()
        if not ports: sys.exit("보드가 안 보여요. 데이터 USB 케이블로 꽂고(BOOT 버튼 누른 채) 다시 실행하세요.")
        macs = {p: read_mac(p) for p in ports}
        for p, m in macs.items(): ok(f"{p}  {m or 'MAC ?'}")
        if not hub_mac or hub_mac not in macs.values():
            hub_mac = macs[ports[0]]; warn(f"허브가 정해져 있지 않아 첫 보드 {ports[0]} 를 허브로 정합니다")
        roles = {p: ("hub" if macs[p] == hub_mac else "sensor") for p in ports}
        hub_port = [p for p in ports if roles[p] == "hub"][0]
        ok(f"허브: {hub_port}  ·  센서 {len(ports) - 1}대: {', '.join(p for p in ports if roles[p] == 'sensor') or '(없음)'}")

        if not a.no_build: build()
        say(f"굽기 ({len(ports)}대)")
        for p in ports:
            role = roles[p]
            if flash(p, role):
                ok(f"{p} ← {role}.bin"); boards[macs[p]] = {"role": role, "port": p}
            else: warn(f"{p} 굽기 실패. BOOT 버튼 누른 채 다시 꽂고 재실행")
        st["hub_mac"] = hub_mac; st["firmware"] = "0.7"; st["boards_total"] = max(st.get("boards_total", 0), len(ports)); save_state(st)
        time.sleep(2)

    # --- 허브 Wi-Fi 는 블루투스로 넣는다. 시리얼은 로그를 읽기만 한다(설정을 밀어넣지 않는다).
    ip = hub_ip_now()
    if ip: ok(f"허브가 이미 Wi-Fi 에 붙어 있어요: http://{ip}/  (http://groundingsense.local/)")
    if not ip and hub_port:
        say("허브 로그 읽기 (읽기 전용)")
        log, _ = serial_session(hub_port, 30, want=r"\[wifi\] ip=(\d+\.\d+\.\d+\.\d+)|\[prov\]|no credentials", reset=True)
        m = re.search(r"\[wifi\] ip=(\d+\.\d+\.\d+\.\d+)", log)
        if m and m.group(1) != "0.0.0.0":
            ip = m.group(1); ok(f"허브 Wi-Fi 연결됨: http://{ip}/  (http://groundingsense.local/)")
        elif "[prov]" in log or "no credentials" in log:
            ok("허브가 블루투스 설정 모드로 떴어요 (PROV_GroundingSense)")
        else:
            warn("허브 로그에서 블루투스 설정 신호를 못 봤어요. 전원을 껐다 켜고 1분 기다린 뒤 아래 페이지로 진행하세요")
        if "[radar] ok" in log or "radar=1" in log: ok("허브 레이더 OK")
    if not ip:
        ip = provision_over_bluetooth(a.no_open)
        if ip: ok(f"허브 Wi-Fi 연결됨: http://{ip}/")
        else:
            warn("아직 허브를 못 찾았어요. 설정 페이지에서 Wi-Fi 를 넣은 뒤 `--wifi-only` 로 다시 실행하세요")
            for ln in log.splitlines():
                if ln.startswith(("[wifi]", "[setup]", "[prov]")): print("     " + ln)

    # --- 센서 번호는 허브가 배정한다 (허브 웹 API 로 확인, USB 불필요)
    expected = (len(ports) - 1) if ports else max(0, int(st.get("boards_total", 0)) - 1)
    got = {}
    if ip and expected > 0:
        say("센서 번호 확인 (허브가 자동 배정)")
        for _ in range(30):
            try:
                nodes = http(f"http://{ip}/api/nodes")["nodes"]
                got = {k: v for k, v in nodes.items() if v.get("role") == "sensor" and v.get("online")}
                if len(got) >= expected: break
            except Exception: pass
            time.sleep(2)
        for k, v in sorted(got.items()): ok(f"센서 번호 {v['node_id']}  {v.get('mac','')}  레이더 {'OK' if v.get('radar') else '-'}")
        missing = expected - len(got)
        if missing > 0: warn(f"센서 {missing}대가 아직 안 보여요. 전원을 껐다 켜면 20초 안에 붙습니다")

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
        else: warn("서버가 아직 허브 값을 못 받았어요. 노트북과 허브가 같은 Wi-Fi 인지 확인")
        if not a.no_open:
            try: webbrowser.open(f"http://{ip}/")
            except Exception: pass
    print("\n끝. 허브 화면: " + (f"http://{ip}/" if ip else "(Wi-Fi 연결 후 http://groundingsense.local/)") + "   서버 화면: http://127.0.0.1:8000/room")

if __name__ == "__main__":
    main()
