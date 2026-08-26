"use client";
import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { apiJson, Alert, CareStatus, Profile, Report, StatusPayload } from "./care";
import { startSiren, stopSiren } from "./siren";
import { hasSubscription, pushState, PushState, registerServiceWorker } from "./pushClient";

export type Me = {
  profile: Profile;
  status: StatusPayload;
  alert: Alert | null;
  alerts: Alert[];
  reports: Report[];
  timeline: { t: number; status: CareStatus }[];
};

type Ctx = {
  me: Me | null;
  live: StatusPayload | null;
  loading: boolean;
  status: CareStatus;
  push: { state: PushState; subscribed: boolean };
  refreshMe: () => Promise<void>;
  refreshPush: () => Promise<void>;
  ack: (id: string) => Promise<void>;
  report: (input: { reason?: string; note?: string; alert?: string | null }) => Promise<Report>;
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
    };
    navigator.serviceWorker.addEventListener("message", onMsg);
    return () => navigator.serviceWorker.removeEventListener("message", onMsg);
  }, [refreshPush]);

  const status: CareStatus = live?.status ?? "unknown";
  const alarmOn = status === "fall_risk" && !silenced && !!me?.profile.settings.siren;

  useEffect(() => {
    if (alarmOn) startSiren(); else stopSiren();
    return () => stopSiren();
  }, [alarmOn]);

  const ack = useCallback(async (id: string) => {
    await apiJson(`/api/alerts/${id}/ack`, { method: "POST", body: JSON.stringify({ by: "본인" }) });
    setSilenced(true); stopSiren();
    await refreshMe();
  }, [refreshMe]);

  const report = useCallback(async (input: { reason?: string; note?: string; alert?: string | null }) => {
    const r = await apiJson<{ report: Report }>("/api/emergency", { method: "POST", body: JSON.stringify(input) });
    await refreshMe();
    return r.report;
  }, [refreshMe]);

  const silence = useCallback(() => { setSilenced(true); stopSiren(); }, []);

  return (
    <CareCtx.Provider value={{ me, live, loading, status, push, refreshMe, refreshPush, ack, report, silence, silenced }}>
      {children}
    </CareCtx.Provider>
  );
}
