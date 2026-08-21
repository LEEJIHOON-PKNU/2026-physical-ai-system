"""MQTT bridge: team broker (grounding/...) <-> lab station.

The laptop is the *lab station* (recording + training); the deployed hub is an
ESP node elected over ESP-NOW.  Nodes learn the lab address from
grounding/lab/addr and stream raw CSI only while grounding/lab/cmd says
{"record": true}.

Subscribes to node telemetry/radar/status for the dashboard, publishes the
hub's address (so nodes learn where to stream), the fused room state and
alert events.  Runs paho in its own thread; thread-safe handoff via callbacks.
"""
from __future__ import annotations

import json
import threading
import time
from typing import Callable, Optional

try:
    import paho.mqtt.client as mqtt
except ImportError:  # pragma: no cover
    mqtt = None

from .store import Store


class Bridge:
    def __init__(self, store: Store, host: str, port: int, base: str, advertise: str):
        self.store = store
        self.host, self.port, self.base = host, port, base
        self.advertise = advertise               # "ip:port" for grounding/hub/addr
        self.client = None
        self.connected = False
        self.node_names: dict[int, str] = {}     # node_id -> DEVICE_NAME (from telemetry)
        self.telemetry: dict[str, dict] = {}     # name -> last telemetry json
        self.status: dict[str, str] = {}
        self.on_command: Optional[Callable[[dict], None]] = None
        self._lock = threading.Lock()

    # ---------------------------------------------------------------- lifecycle
    def start(self) -> None:
        if mqtt is None:
            print("[mqtt] paho-mqtt not installed; bridge disabled")
            return
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="gsense-hub", clean_session=True)
        c.will_set(f"{self.base}/hub/status", "offline", retain=True)
        c.on_connect = self._on_connect
        c.on_disconnect = self._on_disconnect
        c.on_message = self._on_message
        c.reconnect_delay_set(1, 10)
        self.client = c
        try:
            c.connect_async(self.host, self.port, keepalive=30)
            c.loop_start()
        except Exception as e:  # noqa: BLE001
            print(f"[mqtt] connect failed: {e}")

    def stop(self) -> None:
        if self.client:
            try:
                self.client.publish(f"{self.base}/hub/status", "offline", retain=True)
                self.client.loop_stop(); self.client.disconnect()
            except Exception:
                pass

    def _on_connect(self, client, userdata, flags, reason_code, properties=None):
        self.connected = True
        print(f"[mqtt] connected to {self.host}:{self.port}")
        client.subscribe(f"{self.base}/+/telemetry")
        client.subscribe(f"{self.base}/+/radar")
        client.subscribe(f"{self.base}/+/status")
        client.subscribe(f"{self.base}/lab/cmd")
        client.publish(f"{self.base}/hub/status", "online", retain=True)
        client.publish(f"{self.base}/lab/addr", self.advertise, retain=True)

    def _on_disconnect(self, client, userdata, flags, reason_code, properties=None):
        self.connected = False

    def _on_message(self, client, userdata, msg):
        parts = msg.topic.split("/")
        if len(parts) < 3 or parts[0] != self.base:
            return
        name, kind = parts[1], parts[2]
        payload = msg.payload.decode("utf-8", "ignore")
        if name in ("hub", "lab"):
            if kind == "cmd" and self.on_command:
                try:
                    self.on_command(json.loads(payload))
                except Exception:
                    pass
            return
        with self._lock:
            if kind == "status":
                self.status[name] = payload
            elif kind == "telemetry":
                try:
                    d = json.loads(payload); d["_t"] = time.time()
                    self.telemetry[name] = d
                    nid = int(d.get("node_id", 0))
                    if nid:
                        self.node_names[nid] = name
                        with self.store.lock:
                            n = self.store.nodes.get(nid)
                            if n is not None:
                                n.name = name
                except (json.JSONDecodeError, ValueError):
                    pass

    # ----------------------------------------------------------------- publish
    def publish(self, topic: str, payload, retain: bool = False) -> None:
        if not self.client or not self.connected:
            return
        if not isinstance(payload, (str, bytes)):
            payload = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        self.client.publish(f"{self.base}/{topic}", payload, retain=retain)

    def publish_state(self, state: dict) -> None:
        self.publish("hub/state", state, retain=True)

    def publish_event(self, event: dict) -> None:
        self.publish("hub/event", event)

    def command_node(self, name: str, cmd: dict) -> None:
        self.publish(f"{name}/cmd", cmd)

    def command_all(self, cmd: dict) -> None:
        self.publish("lab/cmd", cmd)

    def snapshot(self) -> dict:
        with self._lock:
            return {"connected": self.connected, "broker": f"{self.host}:{self.port}",
                    "status": dict(self.status), "telemetry": dict(self.telemetry)}
