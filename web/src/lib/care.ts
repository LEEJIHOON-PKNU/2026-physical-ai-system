// 클라이언트에서 쓰는 상태 이름과 색. 서버(src/server/care.ts)와 같은 세 가지만 다룬다.
export type CareStatus = "active" | "away" | "fall_risk" | "unknown";

export const STATUS_KO: Record<CareStatus, string> = {
  active: "활동 중", away: "부재 중", fall_risk: "낙상 위험", unknown: "확인 불가",
};
export const STATUS_HINT: Record<CareStatus, string> = {
  active: "집 안에서 평소처럼 지내고 있습니다.",
  away: "집 안에 사람이 없습니다.",
  fall_risk: "쓰러졌을 수 있습니다. 지금 확인이 필요합니다.",
  unknown: "허브에서 값이 올라오지 않습니다. 전원과 인터넷을 확인해 주세요.",
};
export const STATUS_SKIN: Record<CareStatus, { card: string; dot: string; text: string; ring: string }> = {
  active:    { card: "bg-emerald-600", dot: "bg-emerald-300", text: "text-emerald-700", ring: "ring-emerald-200" },
  away:      { card: "bg-slate-600",   dot: "bg-slate-300",   text: "text-slate-700",   ring: "ring-slate-200" },
  fall_risk: { card: "bg-red-600",     dot: "bg-red-200",     text: "text-red-700",     ring: "ring-red-200" },
  unknown:   { card: "bg-amber-600",   dot: "bg-amber-200",   text: "text-amber-700",   ring: "ring-amber-200" },
};

export type Member = {
  id: string; phone: string; name: string; birth: string; gender: string;
  zip: string; addr: string; addr_detail: string; health: string; home_name: string; created: number;
  home_lat: number; home_lon: number; home_radius_m: number;
};
export type Guardian = { id: string; member: string; name: string; relation: string; phone: string; notify: number };
export type Settings = {
  member: string; auto_report_s: number; notify_site: number; notify_push: number;
  siren: number; quiet_from: string; quiet_to: string; ntfy: string;
  guard_mode: string; guard_report_s: number; cross_check: number;
  checkin_at: string; checkin_wait_min: number; morning_at: string; ladder_s: number;
  inactive_h: number; sensitivity: number; suppress_until: number; suppress_reason: string;
  big_text: number; demo: number;
};
export type Zone = "home" | "away" | "unknown";
export type ZoneState = { zone: Zone; dist_m: number; age_s: number; fresh: boolean };
export type GuardState = {
  mode: string; guard: boolean; subject: ZoneState; guardian: ZoneState;
  home_set: boolean; radius_m: number; report_s: number; why: string;
};
export type AlertAck = { id: string; alert: string; member: string; name: string; t: number; note: string };
export type Checkin = { id: string; member: string; t: number; due: number; status: string; answered_t: number | null; answer: string };
export type Med = { id: string; member: string; name: string; dose: string; times: string; active: number; created: number };
export type MedSlot = { med: Med; slot: string; taken: boolean; at: number };
export type Invite = { code: string; target: string; name: string; created: number; expires: number; used_by: string | null; used_t: number | null };
export type DaySummary = {
  day: string; active_min: number; away_min: number; night_min: number;
  trips: number; alerts: number; false_alarms: number;
};
export type Trip = { left: number; back: number | null };
export type Viewer = { id: string; name: string };
export type HubRow = { key: string; name: string; last_seen: number; status: CareStatus; nodes: number; fw: string };
export type Profile = { member: Member; guardians: Guardian[]; settings: Settings; hubs: HubRow[] };
export type Alert = {
  id: string; member: string; t: number; kind: string; severity: string; status: string;
  message: string; ack_t: number | null; ack_by: string | null; report: string | null;
  stage?: string; meta?: string;
};
export const ALERT_KO: Record<string, string> = {
  fall: "낙상 위험", inactive: "오래 조용함", intrusion: "빈집에 움직임",
  mismatch: "확인 필요", checkin: "안부 확인 무응답", offline: "센서 조용함",
};
export const ALERT_STATUS_KO: Record<string, string> = {
  pending: "확인 대기", ack: "확인함", resolved: "해소됨", reported: "신고함", false: "잘못 울림",
};
export type Report = { id: string; member: string; alert: string | null; t: number; mode: string; status: string; body?: string };
export type OpenAlert = {
  id: string; t: number; kind: string; severity: string; status: string; stage: string;
  message: string; report: string | null; remain_s: number; acks: AlertAck[];
};
export type StatusPayload = {
  status: CareStatus; since: number; updated: number; online: boolean;
  hubs: { key: string; name: string; status: CareStatus; last_seen: number; nodes: number; fw: string }[];
  alert: OpenAlert | null;
  guard: GuardState;
  checkin: Checkin | null;
  t: number;
};

export function fmtClock(t: number): string {
  if (!t) return "—";
  const d = new Date(t * 1000);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${p(d.getHours())}:${p(d.getMinutes())}`;
}
export function fmtDate(t: number): string {
  if (!t) return "—";
  const d = new Date(t * 1000);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}. ${p(d.getMonth() + 1)}. ${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}
export function since(t: number, from = Date.now() / 1000): string {
  if (!t) return "—";
  const s = Math.max(0, Math.round(from - t));
  if (s < 60) return `${s}초 전부터`;
  if (s < 3600) return `${Math.floor(s / 60)}분 전부터`;
  if (s < 86400) return `${Math.floor(s / 3600)}시간 전부터`;
  return `${Math.floor(s / 86400)}일 전부터`;
}
export function prettyPhone(raw: string): string {
  const d = (raw || "").replace(/[^0-9]/g, "");
  if (d.length === 11) return `${d.slice(0, 3)}-${d.slice(3, 7)}-${d.slice(7)}`;
  if (d.length === 10) return `${d.slice(0, 3)}-${d.slice(3, 6)}-${d.slice(6)}`;
  return raw;
}

export async function apiJson<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error((data as { error?: string }).error || `${r.status} ${r.statusText}`);
  return data as T;
}

export function prettyDist(m: number): string {
  if (m < 0) return "—";
  if (m < 1000) return `${m} m`;
  return `${(m / 1000).toFixed(1)} km`;
}
export function fmtMin(min: number): string {
  if (min < 60) return `${min}분`;
  const h = Math.floor(min / 60), r = min % 60;
  return r ? `${h}시간 ${r}분` : `${h}시간`;
}
