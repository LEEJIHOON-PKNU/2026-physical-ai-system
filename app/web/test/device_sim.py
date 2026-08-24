#!/usr/bin/env python3
"""gsprov.js 검증용 '가짜 허브' — Espressif 공식 protobuf(pb2)와 cryptography 라이브러리로
Security1 기기(허브) 쪽을 그대로 구현한다. run_test.mjs 가 이 프로세스를 띄워서
우리 JS 클라이언트가 실제 허브와 바이트 단위로 호환되는지 확인한다.

입출력: stdin 한 줄 = "<endpoint> <hex>"  →  stdout 한 줄 = "<hex>"

필요한 것(저장소에 없음 — Espressif 코드):
  PROTOCOMM_PY = esp-idf/components/protocomm/python        (session/sec1/constants pb2)
  NETPROV_PY   = network_provisioning 컴포넌트의 python/     (network_scan/config pb2)
"""
import os
import sys
import hashlib
import importlib.util

def load_dir(d):
    sys.path.insert(0, d)

load_dir(os.environ["PROTOCOMM_PY"])
load_dir(os.environ["NETPROV_PY"])

import session_pb2, sec1_pb2, constants_pb2          # noqa: E402
import network_scan_pb2, network_config_pb2, network_constants_pb2  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey  # noqa: E402
from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes  # noqa: E402

POP = b"grounding"

# 가짜 스캔 결과: 한글/중복/열림 섞어서 6개 (BLE 는 4개씩 페이징되므로 2회 요청 검증)
APS = [
    ("우리집 공유기", 6, -58, b"\xaa\xbb\xcc\xdd\xee\x01", 3),
    ("KT_GiGA_TEST", 1, -71, b"\xaa\xbb\xcc\xdd\xee\x02", 4),
    ("우리집 공유기", 6, -75, b"\xaa\xbb\xcc\xdd\xee\x03", 3),   # 중복(더 약함) → 클라이언트가 걸러야 함
    ("Cafe_Free", 11, -80, b"\xaa\xbb\xcc\xdd\xee\x04", 0),
    ("iptime5G-2.4", 3, -66, b"\xaa\xbb\xcc\xdd\xee\x05", 7),
    ("lab-hotspot", 4, -84, b"\xaa\xbb\xcc\xdd\xee\x06", 2),
]

class Device:
    def __init__(self):
        self.cipher = None
        self.client_pub = None
        self.ssid = self.passph = None
        self.status_calls = 0

    # ----- prov-session (평문 protobuf) -----
    def session(self, data: bytes) -> bytes:
        req = session_pb2.SessionData(); req.ParseFromString(data)
        assert req.sec_ver == session_pb2.SecScheme1, "sec_ver must be 1"
        resp = session_pb2.SessionData(); resp.sec_ver = session_pb2.SecScheme1
        which = req.sec1.WhichOneof("payload")
        if which == "sc0":
            self.client_pub = req.sec1.sc0.client_pubkey
            assert len(self.client_pub) == 32
            priv = X25519PrivateKey.generate()
            self.dev_pub = priv.public_key().public_bytes(
                encoding=serialization.Encoding.Raw, format=serialization.PublicFormat.Raw)
            rand = os.urandom(16)
            shared = priv.exchange(X25519PublicKey.from_public_bytes(bytes(self.client_pub)))
            digest = hashlib.sha256(POP).digest()
            key = bytes(a ^ b for a, b in zip(shared, digest))
            self.cipher = Cipher(algorithms.AES(key), modes.CTR(rand)).encryptor()
            resp.sec1.msg = sec1_pb2.Session_Response0
            resp.sec1.sr0.status = constants_pb2.Success
            resp.sec1.sr0.device_pubkey = self.dev_pub
            resp.sec1.sr0.device_random = rand
        elif which == "sc1":
            dec = self.cipher.update(req.sec1.sc1.client_verify_data)
            assert dec == self.dev_pub, "client proof mismatch (AES-CTR/X25519 다름!)"
            resp.sec1.msg = sec1_pb2.Session_Response1
            resp.sec1.sr1.status = constants_pb2.Success
            resp.sec1.sr1.device_verify_data = self.cipher.update(bytes(self.client_pub))
        else:
            raise AssertionError("unexpected session payload " + str(which))
        return resp.SerializeToString()

    # ----- prov-scan (암호화 protobuf) -----
    def scan(self, data: bytes) -> bytes:
        req = network_scan_pb2.NetworkScanPayload(); req.ParseFromString(self.cipher.update(data))
        resp = network_scan_pb2.NetworkScanPayload(); resp.status = constants_pb2.Success
        if req.msg == network_scan_pb2.TypeCmdScanWifiStart:
            assert req.cmd_scan_wifi_start.blocking is True, "blocking scan expected"
            resp.msg = network_scan_pb2.TypeRespScanWifiStart
            resp.resp_scan_wifi_start.SetInParent()
        elif req.msg == network_scan_pb2.TypeCmdScanWifiStatus:
            resp.msg = network_scan_pb2.TypeRespScanWifiStatus
            resp.resp_scan_wifi_status.scan_finished = True
            resp.resp_scan_wifi_status.result_count = len(APS)
        elif req.msg == network_scan_pb2.TypeCmdScanWifiResult:
            i, n = req.cmd_scan_wifi_result.start_index, req.cmd_scan_wifi_result.count
            assert n <= 4, "BLE page size must be <= 4"
            resp.msg = network_scan_pb2.TypeRespScanWifiResult
            for ssid, ch, rssi, bssid, auth in APS[i:i + n]:
                e = resp.resp_scan_wifi_result.entries.add()
                e.ssid = ssid.encode(); e.channel = ch; e.rssi = rssi; e.bssid = bssid; e.auth = auth
        else:
            raise AssertionError("unexpected scan msg " + str(req.msg))
        return self.cipher.update(resp.SerializeToString())

    # ----- prov-config (암호화 protobuf) -----
    def config(self, data: bytes) -> bytes:
        req = network_config_pb2.NetworkConfigPayload(); req.ParseFromString(self.cipher.update(data))
        resp = network_config_pb2.NetworkConfigPayload()
        if req.msg == network_config_pb2.TypeCmdSetWifiConfig:
            self.ssid = req.cmd_set_wifi_config.ssid.decode()
            self.passph = req.cmd_set_wifi_config.passphrase.decode()
            resp.msg = network_config_pb2.TypeRespSetWifiConfig
            resp.resp_set_wifi_config.status = constants_pb2.Success
        elif req.msg == network_config_pb2.TypeCmdApplyWifiConfig:
            resp.msg = network_config_pb2.TypeRespApplyWifiConfig
            resp.resp_apply_wifi_config.status = constants_pb2.Success
        elif req.msg == network_config_pb2.TypeCmdGetWifiStatus:
            self.status_calls += 1
            resp.msg = network_config_pb2.TypeRespGetWifiStatus
            resp.resp_get_wifi_status.status = constants_pb2.Success
            if self.status_calls < 3:
                resp.resp_get_wifi_status.wifi_sta_state = network_constants_pb2.Connecting
            elif self.passph == "wrong-password":
                resp.resp_get_wifi_status.wifi_sta_state = network_constants_pb2.ConnectionFailed
                resp.resp_get_wifi_status.wifi_fail_reason = network_constants_pb2.AuthError
            else:
                resp.resp_get_wifi_status.wifi_sta_state = network_constants_pb2.Connected
                resp.resp_get_wifi_status.wifi_connected.ip4_addr = "192.168.0.77"
                resp.resp_get_wifi_status.wifi_connected.ssid = self.ssid.encode()
                resp.resp_get_wifi_status.wifi_connected.channel = 6
        else:
            raise AssertionError("unexpected config msg " + str(req.msg))
        return self.cipher.update(resp.SerializeToString())

    def protover(self, data: bytes) -> bytes:
        return b'{"prov":{"ver":"v1.1","sec_ver":1,"cap":["wifi_scan"]}}'


def main():
    dev = Device()
    handlers = {"prov-session": dev.session, "prov-scan": dev.scan,
                "prov-config": dev.config, "proto-ver": dev.protover}
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        ep, _, hx = line.partition(" ")
        out = handlers[ep](bytes.fromhex(hx) if hx else b"")
        sys.stdout.write(out.hex() + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
