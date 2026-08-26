"""랩 스테이션 -> 케어 사이트.

허브(ESP 노드)가 직접 올리는 것과 같은 값을 랩 스테이션에서도 올린다. 시뮬레이터로
시연하거나 노트북이 추론을 맡을 때 쓴다. 보내는 것은 상태 이름 하나와 사건뿐이고,
원본 CSI 나 특징 벡터는 나가지 않는다.

    GS_CLOUD_URL=https://groundingsense.vercel.app/api/ingest
    GS_CLOUD_KEY=hub_XXXXXXXXXXXX     (케어 사이트 > 내 정보 > 허브 연결)

둘 다 비어 있으면 아무 일도 하지 않는다.
"""
from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request

PERIOD_S = 5.0          # 평상시 보고 간격
MIN_GAP_S = 0.9         # 상태가 튀어도 이보다 자주는 보내지 않는다
TIMEOUT_S = 4.0


class CloudLink:
    def __init__(self, url: str = "", key: str = "", fw: str = "lab") -> None:
        self.url = url or os.environ.get("GS_CLOUD_URL", "")
        self.key = key or os.environ.get("GS_CLOUD_KEY", "")
        self.fw = fw
        self.sent = 0
        self.failed = 0
        self.last_error = ""
        self.last_ok = 0.0
        self._last_try = 0.0
        self._last_state = ""
        self._lock = threading.Lock()

    @property
    def enabled(self) -> bool:
        return bool(self.url and self.key)

    def status(self) -> dict:
        return {"enabled": self.enabled, "url": self.url, "sent": self.sent,
                "failed": self.failed, "last_error": self.last_error,
                "last_ok_s": round(time.time() - self.last_ok, 1) if self.last_ok else None}

    # ------------------------------------------------------------------ 보내기
    def _post(self, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        req = urllib.request.Request(self.url, data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                if 200 <= r.status < 300:
                    self.sent += 1
                    self.last_ok = time.time()
                    self.last_error = ""
                else:
                    self.failed += 1
                    self.last_error = f"http {r.status}"
        except urllib.error.HTTPError as e:
            self.failed += 1
            self.last_error = f"http {e.code}"
        except Exception as e:  # noqa: BLE001
            self.failed += 1
            self.last_error = str(e)[:60]

    def _send_async(self, payload: dict) -> None:
        threading.Thread(target=self._post, args=(payload,), daemon=True).start()

    def push_state(self, state: str, nodes_online: int = 0, still_s: float = 0.0) -> None:
        """매 홉 불러도 된다. 상태가 바뀌면 즉시, 아니면 PERIOD_S 마다 나간다.

        still_s 는 움직임 없이 지난 시간이다. 케어 사이트가 이 값으로 "오래 조용함"
        경보를 만든다. 낙상 모델과 무관하게 규칙만으로 도는 안전망이다."""
        if not self.enabled:
            return
        with self._lock:
            now = time.time()
            changed = state != self._last_state
            if changed and now - self._last_try < MIN_GAP_S:
                return
            if not changed and now - self._last_try < PERIOD_S:
                return
            self._last_try = now
            self._last_state = state
        self._send_async({"key": self.key, "state": state, "nodes_online": int(nodes_online),
                          "fw": self.fw, "still_s": round(float(still_s), 1)})

    def push_event(self, kind: str, severity: str, message: str, state: str, nodes_online: int = 0) -> None:
        """낙상 같은 사건은 다음 주기를 기다리지 않는다."""
        if not self.enabled:
            return
        with self._lock:
            self._last_try = time.time()
            self._last_state = state
        self._send_async({"key": self.key, "state": state, "nodes_online": int(nodes_online), "fw": self.fw,
                          "event": {"kind": kind, "severity": severity, "message": message}})
