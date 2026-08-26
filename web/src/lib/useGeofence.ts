"use client";
// 폰이 집 안인지 밖인지 서버에 알린다.
//
// 좌표는 서버가 거리를 재는 데만 쓰고 그 자리에서 버린다. 여기서도 저장하지 않는다.
// 브라우저는 화면이 보이는 동안에만 위치를 준다. 그래서 앱을 열 때와 눈에 띄게
// 움직였을 때만 보내고, 그 사이는 마지막 판정을 유지한다.
import { useCallback, useEffect, useRef, useState } from "react";
import { apiJson, GuardState } from "./care";

const MIN_MOVE_M = 40;         // 이만큼 움직여야 다시 보낸다
const MIN_GAP_MS = 60_000;     // 가만히 있어도 1분에 한 번은 보낸다
const DEVICE_KEY = "gs.device";
const ROLE_KEY = "gs.role";

export type PhoneRole = "subject" | "guardian" | "none";
export type GeoState = {
  role: PhoneRole;
  permission: PermissionState | "unsupported";
  guard: GuardState | null;
  error: string;
  last: { lat: number; lon: number; acc: number } | null;
  setRole: (r: PhoneRole) => void;
  ask: () => void;
  saveHome: () => Promise<void>;
};

function deviceId(): string {
  if (typeof window === "undefined") return "";
  let d = window.localStorage.getItem(DEVICE_KEY);
  if (!d) { d = Math.random().toString(36).slice(2, 12); window.localStorage.setItem(DEVICE_KEY, d); }
  return d;
}

function metres(a: { lat: number; lon: number }, b: { lat: number; lon: number }): number {
  const R = 6371008.8, rad = Math.PI / 180;
  const dLat = (b.lat - a.lat) * rad, dLon = (b.lon - a.lon) * rad;
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * rad) * Math.cos(b.lat * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}

export function useGeofence(enabled: boolean): GeoState {
  const [role, setRoleState] = useState<PhoneRole>("none");
  const [permission, setPermission] = useState<PermissionState | "unsupported">("prompt");
  const [guard, setGuard] = useState<GuardState | null>(null);
  const [error, setError] = useState("");
  const [last, setLast] = useState<{ lat: number; lon: number; acc: number } | null>(null);
  const sentAt = useRef(0);
  const sentPos = useRef<{ lat: number; lon: number } | null>(null);

  useEffect(() => {
    const saved = window.localStorage.getItem(ROLE_KEY);
    if (saved === "subject" || saved === "guardian" || saved === "none") setRoleState(saved);
    if (!("geolocation" in navigator)) { setPermission("unsupported"); return; }
    navigator.permissions?.query({ name: "geolocation" as PermissionName })
      .then((p) => { setPermission(p.state); p.onchange = () => setPermission(p.state); })
      .catch(() => { /* 권한 API 가 없는 브라우저 */ });
  }, []);

  const setRole = useCallback((r: PhoneRole) => {
    window.localStorage.setItem(ROLE_KEY, r);
    setRoleState(r);
    sentAt.current = 0; sentPos.current = null;
  }, []);

  const report = useCallback(async (lat: number, lon: number, acc: number) => {
    try {
      const g = await apiJson<GuardState>("/api/presence", {
        method: "POST",
        body: JSON.stringify({ lat, lon, acc, role, device: deviceId() }),
      });
      setGuard(g); setError("");
    } catch (e) { setError(e instanceof Error ? e.message : "위치를 보내지 못했습니다."); }
  }, [role]);

  const onFix = useCallback((pos: GeolocationPosition) => {
    const { latitude: lat, longitude: lon, accuracy: acc } = pos.coords;
    setLast({ lat, lon, acc });
    const moved = !sentPos.current || metres(sentPos.current, { lat, lon }) >= MIN_MOVE_M;
    const stale = Date.now() - sentAt.current >= MIN_GAP_MS;
    if (!moved && !stale) return;
    sentPos.current = { lat, lon }; sentAt.current = Date.now();
    void report(lat, lon, acc);
  }, [report]);

  const ask = useCallback(() => {
    if (!("geolocation" in navigator)) { setPermission("unsupported"); return; }
    navigator.geolocation.getCurrentPosition(onFix,
      (e) => setError(e.code === 1 ? "위치 권한이 꺼져 있습니다." : "위치를 읽지 못했습니다."),
      { enableHighAccuracy: false, timeout: 20000, maximumAge: 60000 });
  }, [onFix]);

  // 지켜보기. 화면이 보이는 동안만 돈다.
  useEffect(() => {
    if (!enabled || role === "none" || !("geolocation" in navigator)) return;
    let id: number | null = null;
    const start = () => {
      if (id !== null) return;
      id = navigator.geolocation.watchPosition(onFix,
        (e) => { if (e.code === 1) setPermission("denied"); },
        { enableHighAccuracy: false, timeout: 30000, maximumAge: 60000 });
    };
    const stop = () => { if (id !== null) { navigator.geolocation.clearWatch(id); id = null; } };
    const onVis = () => (document.visibilityState === "visible" ? start() : stop());
    onVis();
    document.addEventListener("visibilitychange", onVis);
    return () => { document.removeEventListener("visibilitychange", onVis); stop(); };
  }, [enabled, role, onFix]);

  // 지금 있는 자리를 집으로 저장한다.
  const saveHome = useCallback(async () => {
    await new Promise<void>((resolve, reject) => {
      navigator.geolocation.getCurrentPosition(async (pos) => {
        try {
          await apiJson("/api/account", {
            method: "PUT",
            body: JSON.stringify({ home_lat: pos.coords.latitude, home_lon: pos.coords.longitude }),
          });
          sentAt.current = 0; sentPos.current = null;
          await report(pos.coords.latitude, pos.coords.longitude, pos.coords.accuracy);
          resolve();
        } catch (e) { reject(e); }
      }, (e) => reject(new Error(e.code === 1 ? "위치 권한이 꺼져 있습니다." : "위치를 읽지 못했습니다.")),
         { enableHighAccuracy: true, timeout: 20000 });
    });
  }, [report]);

  return { role, permission, guard, error, last, setRole, ask, saveHome };
}
