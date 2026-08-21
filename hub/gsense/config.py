"""Hub settings: environment variables override the defaults."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("GS_DATA_DIR", ROOT / "data"))

UDP_HOST = os.environ.get("GS_UDP_HOST", "0.0.0.0")
UDP_PORT = int(os.environ.get("GS_UDP_PORT", "5005"))
API_HOST = os.environ.get("GS_API_HOST", "0.0.0.0")
API_PORT = int(os.environ.get("GS_API_PORT", "8000"))
HTTPS_PORT = int(os.environ.get("GS_HTTPS_PORT", "8443"))          # 0 = disable TLS listener
CERT_DIR = Path(os.environ.get("GS_CERT_DIR", ROOT / "certs"))
DB_PATH = Path(os.environ.get("GS_DB_PATH", DATA_DIR / "gsense.db"))
STATIC_DIR = ROOT / "static"
ML_DIR = ROOT.parent / "ml"
FIRMWARE_DIR = ROOT.parent / "firmware" / "csi-node"

MQTT_HOST = os.environ.get("MQTT_HOST", "192.168.0.35")
MQTT_PORT = int(os.environ.get("MQTT_PORT", "1883"))
MQTT_BASE = os.environ.get("MQTT_BASE", "grounding")
MQTT_ENABLED = os.environ.get("GS_MQTT", "1") != "0"

# The IP the nodes should stream to.  Auto-detected when empty.
HUB_ADVERTISE_IP = os.environ.get("GS_ADVERTISE_IP", "")

# Inference
WINDOW_S = float(os.environ.get("GS_WINDOW_S", "2.0"))
HOP_S = float(os.environ.get("GS_HOP_S", "0.5"))
MODEL_PATH = os.environ.get("GS_MODEL", str(ROOT.parent / "ml" / "models" / "latest.pkl"))

# LLM agent
ANTHROPIC_MODEL = os.environ.get("GS_CLAUDE_MODEL", "claude-sonnet-5")
