// 폰 위치로 집 안팎을 가른다. 대상자 폰과 보호자 폰은 하는 일이 다르다.
//
//     대상자 폰   집이 비었는가를 정한다 (빈집 경계, 센서와 교차 대조)
//     보호자 폰   얼마나 빨리 손 쓸 수 있는가를 정한다 (자동 신고까지 기다리는 시간)
//
// 사생활 규칙은 상태와 똑같이 지킨다. 폰이 올린 좌표는 집까지의 거리를 재는 데만
// 쓰고 그 자리에서 버린다. DB 에 남는 것은 집 안 / 집 밖, 10 m 로 뭉갠 거리,
// 위치 정확도뿐이다. 어디에 있었는지는 저장하지 않는다.
import { all, Member, now, one, Presence, run, settingsFor } from "./db";

export type Zone = "home" | "away" | "unknown";
export type Role = "subject" | "guardian";

/** 이만큼 소식이 없으면 어디 있는지 모르는 것으로 본다. */
export const PRESENCE_STALE_S = 30 * 60;
/** 경계선에서 켜졌다 꺼졌다 하지 않도록, 나갈 때는 반경을 넉넉히 본다. */
const LEAVE_FACTOR = 1.6;
/** 위치가 이보다 흐릿하면 경계선 근처에서는 판정을 바꾸지 않는다. */
const FUZZY_M = 200;

export type ZoneState = { zone: Zone; dist_m: number; age_s: number; fresh: boolean };
export type GuardState = {
  mode: string;                 // auto · on · off
  guard: boolean;               // 지금 빈집 경계 모드인가
  subject: ZoneState;
  guardian: ZoneState;
  home_set: boolean;
  radius_m: number;
  report_s: number;             // 지금 적용되는 자동 신고 대기 시간
  why: string;                  // 화면에 그대로 띄우는 한 줄
};

/** 두 좌표 사이 거리(m). 지구를 공으로 보는 하버사인 공식. */
export function haversineM(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const R = 6371008.8;
  const rad = Math.PI / 180;
  const dLat = (lat2 - lat1) * rad, dLon = (lon2 - lon1) * rad;
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(a)));
}

export function prettyDist(m: number): string {
  if (m < 0) return "—";
  if (m < 1000) return `${m} m`;
  return `${(m / 1000).toFixed(1)} km`;
}

function memberRow(member: string): Member | null {
  return one<Member>("SELECT * FROM members WHERE id=?", member);
}

export function homeOf(m: Member): { lat: number; lon: number; radius: number; set: boolean } {
  const lat = Number(m.home_lat) || 0, lon = Number(m.home_lon) || 0;
  const radius = Math.max(30, Math.min(2000, Number(m.home_radius_m) || 150));
  return { lat, lon, radius, set: lat !== 0 || lon !== 0 };
}

export function lastPresence(member: string, role: Role): Presence | null {
  return one<Presence>("SELECT * FROM presence WHERE member=? AND role=? ORDER BY t DESC", member, role);
}

const EMPTY: ZoneState = { zone: "unknown", dist_m: -1, age_s: -1, fresh: false };

export function zoneOf(member: string, role: Role): ZoneState {
  const p = lastPresence(member, role);
  if (!p) return EMPTY;
  const age = Math.max(0, now() - p.t);
  const fresh = age < PRESENCE_STALE_S;
  return {
    zone: fresh ? ((p.zone as Zone) || "unknown") : "unknown",
    dist_m: fresh ? p.dist_m : -1,
    age_s: Math.round(age),
    fresh,
  };
}

/**
 * 폰이 올린 좌표를 받아 집 안인지 밖인지 정하고, 거리만 남긴다.
 * 좌표 자체는 이 함수 밖으로 나가지 않는다.
 */
export function reportPresence(member: string, role: Role, device: string,
                               lat: number, lon: number, acc = -1): GuardState {
  const m = memberRow(member);
  if (!m) return guardOf(member);
  const home = homeOf(m);
  if (!home.set) return guardOf(member);

  const d = haversineM(home.lat, home.lon, lat, lon);
  const prev = lastPresence(member, role);
  const wasHome = prev?.zone === "home";

  let zone: Zone;
  if (acc > FUZZY_M && Math.abs(d - home.radius) < acc && prev && prev.zone !== "unknown") {
    zone = prev.zone as Zone;                    // 너무 흐릿하다. 판정을 바꾸지 않는다.
  } else if (wasHome) {
    zone = d > home.radius * LEAVE_FACTOR ? "away" : "home";
  } else {
    zone = d <= home.radius ? "home" : "away";
  }

  const t = now();
  const dist = Math.round(d / 10) * 10;
  const a = acc >= 0 ? Math.round(acc) : -1;
  const changed = !prev || prev.zone !== zone;
  // 같은 자리에 오래 있으면 행을 늘리지 않는다. 바뀔 때와 1분에 한 번만 남긴다.
  if (changed || !prev || t - prev.t > 60) {
    run("INSERT INTO presence(member,t,role,device,zone,dist_m,acc_m,source) VALUES(?,?,?,?,?,?,?,?)",
        member, t, role, device.slice(0, 40), zone, dist, a, "gps");
    run("DELETE FROM presence WHERE member=? AND t < ?", member, t - 7 * 86400);
  } else {
    run("UPDATE presence SET t=?, dist_m=?, acc_m=?, device=? WHERE id=?", t, dist, a, device.slice(0, 40), prev.id);
  }
  return guardOf(member);
}

/** 지금 경계 모드인가. 모든 판단이 이 함수 하나를 거친다. */
export function guardOf(member: string): GuardState {
  const s = settingsFor(member);
  const m = memberRow(member);
  const home = m ? homeOf(m) : { lat: 0, lon: 0, radius: 150, set: false };
  const subject = zoneOf(member, "subject");
  const guardian = zoneOf(member, "guardian");
  const mode = s.guard_mode || "auto";

  let guard: boolean, why: string;
  if (mode === "off") {
    guard = false;
    why = "경계 모드를 꺼 두었습니다.";
  } else if (mode === "on") {
    guard = true;
    why = "항상 경계로 설정해 두었습니다.";
  } else if (!home.set) {
    guard = false;
    why = "집 위치를 아직 저장하지 않아 자동으로 켤 수 없습니다.";
  } else if (subject.zone === "away") {
    guard = true;
    why = subject.dist_m >= 0 ? `집에서 ${prettyDist(subject.dist_m)} 떨어져 계십니다. 빈집을 지킵니다.`
                              : "집을 비우셨습니다. 빈집을 지킵니다.";
  } else if (subject.zone === "home") {
    guard = false;
    why = "지금 집에 계십니다.";
  } else {
    guard = false;
    why = "폰 위치를 받지 못해 센서만으로 봅니다.";
  }

  // 보호자가 멀리 있으면 손 쓰는 데 오래 걸린다. 자동 신고를 앞당긴다.
  const far = guardian.fresh && guardian.zone === "away";
  const report_s = far ? Math.min(s.guard_report_s || 30, s.auto_report_s) : s.auto_report_s;

  return {
    mode, guard, subject, guardian,
    home_set: home.set, radius_m: home.radius, report_s, why,
  };
}

/** 낙상이 났을 때 자동 신고까지 기다릴 시간. */
export function reportSecondsFor(member: string): number {
  return guardOf(member).report_s;
}

/** 오늘 집을 드나든 기록. 거리와 안팎만 남아 있다. */
export function presenceLog(member: string, role: Role = "subject", hours = 24): Presence[] {
  return all<Presence>("SELECT * FROM presence WHERE member=? AND role=? AND t>=? ORDER BY t",
                       member, role, now() - hours * 3600);
}

/** "오늘 14:20 외출, 16:05 귀가" 로 만들 수 있는 형태. */
export type Trip = { left: number; back: number | null };
export function tripsOf(member: string, hours = 24): Trip[] {
  const rows = presenceLog(member, "subject", hours);
  const trips: Trip[] = [];
  let prev: string | null = null;
  for (const r of rows) {
    if (r.zone === "away" && prev !== "away") trips.push({ left: r.t, back: null });
    if (r.zone === "home" && prev === "away" && trips.length) trips[trips.length - 1].back = r.t;
    prev = r.zone;
  }
  return trips;
}
