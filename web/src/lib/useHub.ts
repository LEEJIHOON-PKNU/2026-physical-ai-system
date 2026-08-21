"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, HubEvent, LinkInfo, NodeInfo, RoomState, wsUrl } from "./hub";

export type HubData = {
  connected: boolean;
  state: RoomState | null;
  nodes: Record<string, NodeInfo>;
  links: Record<string, LinkInfo>;
  events: HubEvent[];
  lastLabel: { t: number; label: string } | null;
  history: { t: number; motion: number; state: RoomState["state"] }[];
  refreshEvents: () => Promise<void>;
};

export function useHub(): HubData {
  const [connected, setConnected] = useState(false);
  const [state, setState] = useState<RoomState | null>(null);
  const [nodes, setNodes] = useState<Record<string, NodeInfo>>({});
  const [links, setLinks] = useState<Record<string, LinkInfo>>({});
  const [events, setEvents] = useState<HubEvent[]>([]);
  const [lastLabel, setLastLabel] = useState<{ t: number; label: string } | null>(null);
  const [history, setHistory] = useState<HubData["history"]>([]);
  const wsRef = useRef<WebSocket | null>(null);
  const retry = useRef(1000);

  const refreshEvents = useCallback(async () => {
    try {
      setEvents(await api<HubEvent[]>("/api/events?minutes=1440&limit=100"));
    } catch { /* hub down */ }
  }, []);

  // Polling keeps working against the ESP hub (no WebSocket there); the lab
  // station additionally pushes over /ws for lower latency.
  useEffect(() => {
    let alive = true;
    const pollState = async () => {
      try {
        const s = await api<RoomState>("/api/state");
        if (!alive) return;
        setConnected(true);
        setState(s);
        setHistory((h) => (h.length && h[h.length - 1].t === s.t ? h : [...h.slice(-600), { t: s.t, motion: s.motion_index, state: s.state }]));
      } catch { if (alive) setConnected(false); }
    };
    const pollNodes = async () => {
      try {
        const n = await api<{ nodes: Record<string, NodeInfo>; links: Record<string, LinkInfo> }>("/api/nodes");
        if (!alive) return;
        setNodes(n.nodes ?? {}); setLinks(n.links ?? {});
      } catch { /* hub down */ }
    };
    void pollState(); void pollNodes(); void refreshEvents();
    const a = setInterval(pollState, 1000), b = setInterval(pollNodes, 2000), c = setInterval(refreshEvents, 5000);
    return () => { alive = false; clearInterval(a); clearInterval(b); clearInterval(c); };
  }, [refreshEvents]);

  useEffect(() => {
    let closed = false;
    let timer: ReturnType<typeof setTimeout> | null = null;
    let failures = 0;
    const connect = () => {
      if (closed || failures >= 3) return;          // ESP hub: give up on WS, polling carries on
      let ws: WebSocket;
      try { ws = new WebSocket(wsUrl()); } catch { failures++; timer = setTimeout(connect, retry.current); return; }
      wsRef.current = ws;
      ws.onopen = () => { retry.current = 1000; failures = 0; };
      ws.onclose = () => {
        failures++;
        if (!closed) { timer = setTimeout(connect, retry.current); retry.current = Math.min(retry.current * 2, 10000); }
      };
      ws.onerror = () => ws.close();
      ws.onmessage = (ev) => {
        const m = JSON.parse(ev.data);
        switch (m.type) {
          case "hello": setState(m.state); setNodes(m.nodes ?? {}); break;
          case "state": {
            const s: RoomState = m.state; setState(s);
            setHistory((h) => (h.length && h[h.length - 1].t === s.t ? h : [...h.slice(-600), { t: s.t, motion: s.motion_index, state: s.state }]));
            break;
          }
          case "nodes": setNodes(m.nodes ?? {}); setLinks(m.links ?? {}); break;
          case "event": setEvents((es) => [m.event, ...es.filter((e) => e.id !== m.event.id)].slice(0, 200)); break;
          case "label": setLastLabel({ t: m.label.t, label: m.label.label }); break;
          default: break;
        }
      };
    };
    connect();
    return () => { closed = true; if (timer) clearTimeout(timer); wsRef.current?.close(); };
  }, [refreshEvents]);

  return { connected, state, nodes, links, events, lastLabel, history, refreshEvents };
}
