// Hub connection helpers. The hub (hub/main.py) serves REST + WS on :8000.
export type RoomState = {
  hub?: { node_id: number; ip: string };
  alert?: boolean;
  lab?: string;
  state: "absent" | "present_still" | "moving" | "fall_suspect";
  activity: string;
  confidence: number;
  motion_index: number;
  presence_score: number;
  radar_state: number;
  radar_distance_cm: number;
  n_links: number;
  n_radars: number;
  t: number;
  model: string;
  recording?: boolean;
  session_id?: string | null;
  nodes_online?: number;
  jerk?: number;
  radar_static_e?: number;
  radar_moving_e?: number;
  thresholds?: { on: number; off: number };
  links?: Record<string, number>;
  // v0.5 (ESP hub + lab station)
  vitals?: { bpm: number; conf: number; node: number };
  cadence_hz?: number;
  periodicity?: number;
  still_s?: number;
  inactivity_min?: number;
  zone?: { node: number; name: string; score: number };
  people?: number;
  sleep?: { state: "awake" | "resting" | "asleep" | "restless"; minutes: number; tracking?: boolean; night?: boolean; mode?: string; since?: number };
  armed?: boolean;
  intrusion?: boolean;
  fw?: string;
};

export const ACTIVITY_LABEL: Record<string, string> = {
  empty: "비어 있음", still: "가만히 있음", walk: "걷는 중", run: "뛰는 중", lie: "눕기", sit: "앉기", fall: "낙상",
  // legacy values a not-yet-retrained model or older firmware could still send
  stand: "서 있음", walking: "걷는 중",
};
export const SLEEP_LABEL: Record<string, string> = { awake: "깨어 있음", resting: "휴식", asleep: "수면 중", restless: "뒤척임" };

export type Radar = {
  state: number; eng: number; mov_cm: number; mov_e: number; stat_cm: number; stat_e: number;
  det_cm: number; gates_m: number[]; gates_s: number[]; light: number; out: number; n: number;
};

export type NodeInfo = {
  node_id: number; name: string; age_s: number; online: boolean; addr: string | null; role?: "hub" | "sensor"; ip?: string;
  radar: Radar | null; radar_age_s: number | null;
  stats: { uptime_s: number; csi_rx_total: number; csi_dropped: number; udp_sent: number; probe_tx: number;
           probe_hz: number; wifi_rssi: number; phy_mode: number; bat_mv: number; free_heap_kb: number; radar_frames: number } | null;
};

export type LinkInfo = { bins: number; rate_hz: number; count: number; rssi: number | null; age_s: number | null; fmt: string };

export type HubEvent = {
  id: string; t: number; iso: string; kind: string; severity: "info" | "warning" | "critical";
  message: string; ack: boolean; [k: string]: unknown;
};

export type TimelineBucket = {
  t: number; iso: string; absent: number; present_still: number; moving: number; fall_suspect: number; motion: number; samples: number;
};

export function hubBase(): string {
  if (typeof window === "undefined") return process.env.NEXT_PUBLIC_HUB_URL ?? "http://127.0.0.1:8000";
  // ?hub=<주소> 로 열면 그 값을 기억한다. 발표에 남의 노트북을 쓸 때 주소 하나만
  // 열면 되도록 두는 길이다(scripts/present_up.sh 가 이 형태로 주소를 찍는다).
  const q = new URLSearchParams(window.location.search).get("hub");
  if (q) {
    const url = (/^https?:\/\//.test(q) ? q : `http://${q}`).replace(/\/+$/, "");
    window.localStorage.setItem("gs.hub", url);
    return url;
  }
  const saved = window.localStorage.getItem("gs.hub");
  if (saved) return saved;
  if (process.env.NEXT_PUBLIC_HUB_URL) return process.env.NEXT_PUBLIC_HUB_URL;
  // Default: the elected ESP hub via mDNS.  The lab station (laptop) is http://<laptop>:8000.
  return "http://groundingsense.local";
}

export function wsUrl(): string {
  return hubBase().replace(/^http/, "ws") + "/ws";
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(hubBase() + path, { ...init, headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) } });
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return (await r.json()) as T;
}

export const STATE_LABEL: Record<RoomState["state"], string> = {
  absent: "부재",
  present_still: "재실 · 정지",
  moving: "활동 중",
  fall_suspect: "낙상 의심",
};

export const STATE_COLOR: Record<RoomState["state"], string> = {
  absent: "bg-slate-700 text-slate-200",
  present_still: "bg-sky-600 text-white",
  moving: "bg-emerald-600 text-white",
  fall_suspect: "bg-red-600 text-white animate-pulse",
};

export const PHY_NAME: Record<number, string> = { 0: "LR", 1: "11b", 2: "11g", 3: "11a", 4: "HT20", 5: "HT40", 6: "HE20", 7: "VHT20" };
