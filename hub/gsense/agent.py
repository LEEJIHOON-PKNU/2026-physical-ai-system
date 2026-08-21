"""Care agent: Claude answers questions about the monitored space using tools
that read the hub's live and historical data.  Also produces the daily summary.

The same tool functions back the MCP server (mcp_server.py), so Claude Desktop /
Claude Code can query the house with identical semantics.
"""
from __future__ import annotations

import json
import os
import time
from typing import Any, Callable

try:
    import anthropic
except ImportError:  # pragma: no cover
    anthropic = None

from .config import ANTHROPIC_MODEL

SYSTEM = """You are the care assistant of GroundingSense, a privacy-preserving home
monitoring system that senses people with Wi-Fi channel state information (CSI)
from 3 ESP32-C6 nodes and 24 GHz mmWave radars. There are no cameras or microphones
in the home; the only camera ever used was during dataset labelling in the lab.

You help a family member or caregiver understand what is happening: presence,
activity, stillness, and fall-suspect events. Use the tools to look at real data
before answering; never invent readings. Be concise, concrete and warm. Answer in
the language the user writes in (Korean by default). When a fall-suspect event is
open, say so first and suggest calling the person or an emergency contact.

States: absent / present_still / moving / fall_suspect.  Radar state: 0 none,
1 moving, 2 static, 3 both.  Distances are centimetres from the nearest node."""


def make_tools(hub) -> tuple[list[dict], dict[str, Callable[..., Any]]]:
    """Tool schemas for the Messages API + the Python callables behind them."""

    def get_state() -> dict:
        return hub.current_state()

    def get_nodes() -> dict:
        return hub.store.snapshot()["nodes"]

    def get_timeline(minutes: int = 60, step_s: int = 60) -> list[dict]:
        return hub.timeline(minutes=minutes, step_s=step_s)

    def get_events(minutes: int = 1440, kinds: list[str] | None = None) -> list[dict]:
        return hub.events(minutes=minutes, kinds=kinds)

    def get_radar(node_id: int | None = None) -> dict:
        snap = hub.store.snapshot()["nodes"]
        if node_id is not None:
            return snap.get(node_id, snap.get(str(node_id), {})).get("radar", {}) or {}
        return {k: v.get("radar") for k, v in snap.items()}

    def acknowledge_alert(event_id: str, note: str = "") -> dict:
        return hub.ack_event(event_id, note)

    def set_threshold(name: str, value: float) -> dict:
        return hub.set_threshold(name, value)

    schemas = [
        {"name": "get_state", "description": "Current fused room state (presence, activity, motion index, radar) right now.",
         "input_schema": {"type": "object", "properties": {}, "additionalProperties": False}, "strict": True},
        {"name": "get_nodes", "description": "Per-node health: online, last radar reading, packet stats, battery.",
         "input_schema": {"type": "object", "properties": {}, "additionalProperties": False}, "strict": True},
        {"name": "get_timeline", "description": "Activity timeline: fraction of time in each state per step over the last N minutes.",
         "input_schema": {"type": "object", "properties": {
             "minutes": {"type": "integer", "minimum": 1, "maximum": 10080, "description": "Look-back window in minutes"},
             "step_s": {"type": "integer", "minimum": 10, "maximum": 3600, "description": "Bucket size in seconds"}},
             "required": ["minutes", "step_s"], "additionalProperties": False}, "strict": True},
        {"name": "get_events", "description": "Alert/event log (fall_suspect, long_stillness, node_offline, presence changes).",
         "input_schema": {"type": "object", "properties": {
             "minutes": {"type": "integer", "minimum": 1, "maximum": 43200},
             "kinds": {"type": ["array", "null"], "items": {"type": "string"}, "description": "Filter by event kind, or null for all"}},
             "required": ["minutes", "kinds"], "additionalProperties": False}, "strict": True},
        {"name": "get_radar", "description": "Latest mmWave radar reading (state, distances, per-gate energies) for one node or all.",
         "input_schema": {"type": "object", "properties": {"node_id": {"type": ["integer", "null"]}},
                          "required": ["node_id"], "additionalProperties": False}, "strict": True},
        {"name": "acknowledge_alert", "description": "Mark an alert as handled by the caregiver.",
         "input_schema": {"type": "object", "properties": {"event_id": {"type": "string"}, "note": {"type": "string"}},
                          "required": ["event_id", "note"], "additionalProperties": False}, "strict": True},
        {"name": "set_threshold", "description": "Tune a detection threshold (motion_on, motion_off, fall_still_s, radar_presence_energy).",
         "input_schema": {"type": "object", "properties": {"name": {"type": "string"}, "value": {"type": "number"}},
                          "required": ["name", "value"], "additionalProperties": False}, "strict": True},
    ]
    impl = {"get_state": get_state, "get_nodes": get_nodes, "get_timeline": get_timeline, "get_events": get_events,
            "get_radar": get_radar, "acknowledge_alert": acknowledge_alert, "set_threshold": set_threshold}
    return schemas, impl


class CareAgent:
    def __init__(self, hub, model: str = ANTHROPIC_MODEL):
        self.hub = hub
        self.model = model
        self.schemas, self.impl = make_tools(hub)
        self.client = anthropic.Anthropic() if anthropic is not None else None
        self.sessions: dict[str, list[dict]] = {}

    @property
    def available(self) -> bool:
        if self.client is None:
            return False
        return bool(os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")
                    or os.path.exists(os.path.expanduser("~/.config/anthropic")))

    def _run_tool(self, name: str, inp: dict) -> tuple[str, bool]:
        fn = self.impl.get(name)
        if fn is None:
            return f"unknown tool {name}", True
        try:
            out = fn(**inp)
            return json.dumps(out, ensure_ascii=False, default=str)[:20000], False
        except Exception as e:  # noqa: BLE001
            return f"tool error: {e}", True

    def chat(self, session_id: str, user_text: str, max_rounds: int = 8) -> dict:
        """One user turn; runs the tool loop until Claude answers in text."""
        if self.client is None:
            return {"text": "anthropic SDK가 설치되어 있지 않습니다.", "tools_used": [], "error": "no_sdk"}
        history = self.sessions.setdefault(session_id, [])
        history.append({"role": "user", "content": user_text})
        tools_used: list[str] = []
        context = {"now_iso": time.strftime("%Y-%m-%d %H:%M:%S"), "state": self.hub.current_state()}
        system = [{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}},
                  {"type": "text", "text": "Live context (refreshed per turn): " + json.dumps(context, ensure_ascii=False, default=str)}]
        response = None
        for _ in range(max_rounds):
            try:
                response = self.client.beta.messages.create(
                    model=self.model, max_tokens=4096, system=system, tools=self.schemas, messages=history,
                    thinking={"type": "adaptive"}, output_config={"effort": "medium"},
                    betas=["server-side-fallback-2026-07-01"], fallbacks="default")
            except anthropic.RateLimitError as e:
                return {"text": "잠시 후 다시 시도해 주세요 (rate limit).", "tools_used": tools_used, "error": str(e)}
            except anthropic.APIStatusError as e:
                return {"text": f"API 오류: {e.message}", "tools_used": tools_used, "error": str(e)}
            except anthropic.APIConnectionError as e:
                return {"text": "네트워크 오류로 Claude에 연결하지 못했습니다.", "tools_used": tools_used, "error": str(e)}
            if response.stop_reason == "refusal":
                history.pop()
                return {"text": "이 요청에는 답변할 수 없습니다.", "tools_used": tools_used, "error": "refusal"}
            history.append({"role": "assistant", "content": response.content})
            tool_uses = [b for b in response.content if b.type == "tool_use"]
            if response.stop_reason != "tool_use" or not tool_uses:
                break
            results = []
            for tu in tool_uses:
                out, is_err = self._run_tool(tu.name, dict(tu.input or {}))
                tools_used.append(tu.name)
                results.append({"type": "tool_result", "tool_use_id": tu.id, "content": out, "is_error": is_err})
            history.append({"role": "user", "content": results})
        text = "".join(b.text for b in (response.content if response else []) if b.type == "text")
        # keep sessions bounded
        if len(history) > 40:
            del history[:len(history) - 40]
        return {"text": text, "tools_used": tools_used, "model": getattr(response, "model", self.model)}

    def daily_summary(self, minutes: int = 1440) -> dict:
        prompt = (f"지난 {minutes // 60}시간 동안의 활동을 보호자용 요약으로 작성해 주세요. "
                  "get_timeline, get_events, get_nodes 도구로 실제 데이터를 확인한 뒤, "
                  "1) 한 줄 총평 2) 활동 패턴(재실/이동/정지 비율, 주요 시간대) 3) 이상 징후/알림 "
                  "4) 센서 상태 5) 권장 조치 순으로 5~8문장, 한국어로.")
        return self.chat(f"summary-{int(time.time())}", prompt)
