"use client";
import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import {
  Alert, apiJson, CareStatus, Checkin, DaySummary, Invite, MedSlot, Profile, Report,
  StatusPayload, Trip, Viewer,
} from "./care";
import { startSiren, stopSiren } from "./siren";
import { hasSubscription, pushState, PushState, registerServiceWorker } from "./pushClient";
import { GeoState, useGeofence } from "./useGeofence";

export type Me = {
  role: "owner" | "guardian";
  profile: Profile;
  viewer: Viewer;
  viewers: Viewer[];
  invites: Invite[];
  status: StatusPayload;
  alert: Alert | null;
  alerts: Alert[];
  reports: Report[];
  timeline: { t: number; status: CareStatus }[];
  summary: DaySummary;
  trips: Trip[];
  meds: MedSlot[];
};

type Ctx = {
  me: Me | null;
  live: StatusPayload | null;
  loading: boolean;
  status: CareStatus;
  owner: boolean;
  push: { state: PushState; subscribed: boolean };
  geo: GeoState;
  refreshMe: () => Promise<void>;
  refreshPush: () => Promise<void>;
  ack: (id: string) => Promise<void>;
  stamp: (id: string, note?: string) => Promise<void>;
  markFalse: (id: string) => Promise<void>;
  report: (input: { reason?: string; note?: string; alert?: string | null }) => Promise<Report>;
  answerCheckin: (id: string, answer?: string) => Promise<void>;
  askCheckin: () => Promise<void>;
  takeMed: (med: string, slot: string, taken: boolean) => Promise<void>;
  setSuppress: (minutes: number, reason: string) => Promise<void>;
  demo: (action: string, extra?: Record<string, unknown>) => Promise<void>;
  silence: () => void;
  silenced: boolean;
};

const CareCtx = createContext<Ctx | null>(null);
export const useCare = () => {
  const c = useContext(CareCtx);
  if (!c) throw new Error("CareProvider 안에서만 쓸 수 있습니다.");
  return c;
};

export function CareProvider({ initial, children }: { initial: Me | null; children: React.ReactNode }) {
  const [me, setMe] = useState<Me | null>(initial);
  const [live, setLive] = useState<StatusPayload | null>(initial?.status ?? null);
  const [loading, setLoading] = useState(!initial);
  const [push, setPush] = useState<{ state: PushState; subscribed: boolean }>({ state: "default", subscribed: false });
  const [silenced, setSilenced] = useState(false);
  const lastStatus = useRef<CareStatus | null>(initial?.status.status ?? null);
  const geo = useGeofence(!!me);

  const refreshMe = useCallback(async () => {
    try {
      const m = await apiJson<Me>("/api/me");
      setMe(m); setLive(m.status);
    } catch { setMe(null); }
    finally { setLoading(false); }
  }, []);

  const refreshPush = useCallback(async () => {
    setPush({ state: pushState(), subscribed: await hasSubscription().catch(() => false) });
  }, []);

  // 상태 폴링. 허브가 클라우드로 올린 값을 2초마다 받아 온다.
  useEffect(() => {
    if (!initial) void refreshMe();
    let alive = true;
    const tick = async () => {
      try {
        const s = await apiJson<StatusPayload>("/api/status");
        if (!alive) return;
        setLive(s);
        if (s.status !== lastStatus.current) {
          if (s.status === "fall_risk") setSilenced(false);
          lastStatus.current = s.status;
          void refreshMe();
        }
      } catch { /* 로그인이 풀렸거나 잠시 끊긴 상태 */ }
    };
    void tick();
    const id = setInterval(tick, 2000);
    return () => { alive = false; clearInterval(id); };
  }, [initial, refreshMe]);

  // 서비스 워커 등록 + 푸시가 올 때 화면 경보도 같이 울리기
  useEffect(() => {
    void registerServiceWorker().then(refreshPush);
    if (!("serviceWorker" in navigator)) return;
    const onMsg = (ev: MessageEvent) => {
      const d = ev.data as { gs?: string; payload?: { type?: string } };
      if (d?.gs === "push" && (d.payload?.type === "fall" || d.payload?.type === "emergency")) {
        setSilenced(false);
        void refreshMe();
      }
      if (d?.gs === "push") void refreshMe();
    };
    navigator.serviceWorker.addEventListener("message", onMsg);
    return () => navigator.serviceWorker.removeEventListener("message", onMsg);
  }, [refreshPush]);

  const status: CareStatus = live?.status ?? "unknown";
  const alarmOn = status === "fall_risk" && !silenced && !!me?.profile.settings.siren
    && live?.alert?.stage !== "self";        // 조용한 첫 칸에서는 사이렌을 울리지 않는다

  useEffect(() => {
    if (alarmOn) startSiren(); else stopSiren();
    return () => stopSiren();
  }, [alarmOn]);

  const ack = useCallback(async (id: string) => {
    await apiJson(`/api/alerts/${id}/ack`, { method: "POST", body: JSON.stringify({}) });
    setSilenced(true); stopSiren();
    await refreshMe();
  }, [refreshMe]);

  const stamp = useCallback(async (id: string, note = "") => {
    await apiJson(`/api/alerts/${id}/stamp`, { method: "POST", body: JSON.stringify({ note }) });
    await refreshMe();
  }, [refreshMe]);

  const markFalse = useCallback(async (id: string) => {
    await apiJson(`/api/alerts/${id}/false`, { method: "POST", body: JSON.stringify({}) });
    setSilenced(true); stopSiren();
    await refreshMe();
  }, [refreshMe]);

  const report = useCallback(async (input: { reason?: string; note?: string; alert?: string | null }) => {
    const r = await apiJson<{ report: Report }>("/api/emergency", { method: "POST", body: JSON.stringify(input) });
    await refreshMe();
    return r.report;
  }, [refreshMe]);

  const answerCheckin = useCallback(async (id: string, answer = "괜찮습니다") => {
    await apiJson("/api/checkin", { method: "POST", body: JSON.stringify({ id, answer }) });
    await refreshMe();
  }, [refreshMe]);

  const askCheckin = useCallback(async () => {
    await apiJson("/api/checkin", { method: "POST", body: JSON.stringify({ action: "ask" }) });
    await refreshMe();
  }, [refreshMe]);

  const takeMed = useCallback(async (med: string, slot: string, taken: boolean) => {
    await apiJson("/api/meds", { method: "POST", body: JSON.stringify({ action: "take", med, slot, taken }) });
    await refreshMe();
  }, [refreshMe]);

  const setSuppress = useCallback(async (minutes: number, reason: string) => {
    await apiJson("/api/suppress", { method: "POST", body: JSON.stringify({ minutes, reason }) });
    await refreshMe();
  }, [refreshMe]);

  const demo = useCallback(async (action: string, extra: Record<string, unknown> = {}) => {
    await apiJson("/api/demo", { method: "POST", body: JSON.stringify({ action, ...extra }) });
    await refreshMe();
  }, [refreshMe]);

  const silence = useCallback(() => { setSilenced(true); stopSiren(); }, []);

  return (
    <CareCtx.Provider value={{
      me, live, loading, status, owner: me?.role !== "guardian", push, geo,
      refreshMe, refreshPush, ack, stamp, markFalse, report,
      answerCheckin, askCheckin, takeMed, setSuppress, demo, silence, silenced,
    }}>
      {children}
    </CareCtx.Provider>
  );
}

export type { Checkin };
