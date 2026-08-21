"""MCP server exposing the hub to Claude Desktop / Claude Code.

    claude mcp add groundingsense -- /path/to/hub/.venv/bin/python /path/to/hub/mcp_server.py
Talks to a running hub over HTTP (GS_HUB_URL, default http://127.0.0.1:8000).
"""
from __future__ import annotations

import os

import httpx
from mcp.server.fastmcp import FastMCP

HUB = os.environ.get("GS_HUB_URL", "http://127.0.0.1:8000")
mcp = FastMCP("groundingsense")


def _get(path: str, **params):
    r = httpx.get(f"{HUB}{path}", params=params, timeout=10)
    r.raise_for_status()
    return r.json()


def _post(path: str, json=None, **params):
    r = httpx.post(f"{HUB}{path}", json=json, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


@mcp.tool()
def get_state() -> dict:
    """Current fused room state: presence, activity, motion index, radar, recording status."""
    return _get("/api/state")


@mcp.tool()
def get_nodes() -> dict:
    """Per-node health and last radar reading (3 ESP32-C6 CSI nodes)."""
    return _get("/api/nodes")


@mcp.tool()
def get_timeline(minutes: int = 60, step_s: int = 60) -> list:
    """Activity timeline buckets (fractions of absent/present_still/moving/fall_suspect)."""
    return _get("/api/timeline", minutes=minutes, step_s=step_s)


@mcp.tool()
def get_events(minutes: int = 1440, kinds: str = "") -> list:
    """Alert log. kinds: comma separated filter (fall_suspect,long_stillness,node_offline,presence)."""
    return _get("/api/events", minutes=minutes, kinds=kinds or None)


@mcp.tool()
def acknowledge_alert(event_id: str, note: str = "") -> dict:
    """Mark an alert as handled."""
    return _post(f"/api/events/{event_id}/ack", note=note)


@mcp.tool()
def start_recording(name: str = "") -> dict:
    """Start a labelled data-collection session on the hub."""
    return _post("/api/record/start", json={"name": name})


@mcp.tool()
def stop_recording() -> dict:
    """Stop the current data-collection session."""
    return _post("/api/record/stop")


@mcp.tool()
def send_node_command(node: str, cmd: dict) -> dict:
    """Send a JSON command to a node (e.g. {"probe_hz": 100}, {"led": "on"}, {"radar": "restart"})."""
    return _post(f"/api/nodes/{node}/cmd", json={"cmd": cmd})


if __name__ == "__main__":
    mcp.run()
