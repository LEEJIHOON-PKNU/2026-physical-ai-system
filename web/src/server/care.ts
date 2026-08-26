// 상태 모델과 낙상 처리. 이 파일이 "사생활 보호" 규칙을 지키는 곳이다.
//
// 허브는 원본 상태(정지/이동/모션 지수/호흡수 ...)를 올리지만, 클라우드에 남기고
// 화면에 보여 주는 값은 세 가지뿐이다.
//     active    활동 중   (집에 있고 움직임이 정상)
//     away      부재 중   (집에 사람이 없음)
//     fall_risk 낙상 위험 (급격한 움직임 뒤 장시간 정지)
// 무엇을 하고 있었는지(걷기·앉기·눕기·수면·호흡수)는 저장하지 않는다.
import { all, Alert, now, one, run, Settings, settingsFor, uid } from "./db";
import { pushNtfy, pushToMember } from "./push";
import { buildReport, deliverReport } from "./dispatch";

export type CareStatus = "active" | "away" | "fall_risk" | "unknown";

export const STATUS_KO: Record<CareStatus, string> = {
  active: "활동 중",
  away: "부재 중",
  fall_risk: "낙상 위험",
  unknown: "확인 불가",
};

export const STATUS_HINT: Record<CareStatus, string> = {
  active: "집 안에서 평소처럼 지내고 있습니다.",
  away: "집 안에 사람이 없습니다.",
  fall_risk: "쓰러졌을 수 있습니다. 지금 확인이 필요합니다.",
  unknown: "허브에서 값이 올라오지 않습니다. 전원과 인터넷을 확인하세요.",
};

/** 허브의 원본 상태 이름을 공개용 세 가지로 줄인다. */
export function coarse(raw: string): CareStatus {
  switch (raw) {
    case "fall_suspect": case "fall": case "fall_risk": return "fall_risk";
    case "absent": case "empty": case "away": return "away";
    case "present_still": case "moving": case "active": case "still": case "walk": case "run": case "sit": case "lie":
      return "active";
    default: return "unknown";
  }
}

/** 허브 연결이 끊겼다고 볼 시간. 허브는 5초마다 올린다. */
export const HUB_TIMEOUT_S = 150;

export type HubSnapshot = {
  key: string; member: string; name: string; last_seen: number;
  status: CareStatus; since: number; online: number; nodes: number; fw: string;
};

export function hubsOf(member: string): HubSnapshot[] {
  return all<HubSnapshot>("SELECT key,member,name,last_seen,status,since,online,nodes,fw FROM hubs WHERE member=? ORDER BY created", member);
}

/** 회원 한 명의 지금 상태. 허브가 여러 대면 가장 위험한 쪽을 대표값으로 쓴다. */
export function statusOf(member: string): { status: CareStatus; since: number; updated: number; hubs: HubSnapshot[]; online: boolean } {
  const hubs = hubsOf(member);
  const t = now();
  let status: CareStatus = "unknown";
  let since = t, updated = 0, online = false;
  const rank: Record<CareStatus, number> = { fall_risk: 3, active: 2, away: 1, unknown: 0 };
  for (const h of hubs) {
    const live = h.last_seen > 0 && t - h.last_seen < HUB_TIMEOUT_S;
    const s: CareStatus = live ? h.status : "unknown";
    if (live) online = true;
    updated = Math.max(updated, h.last_seen);
    if (rank[s] > rank[status]) { status = s; since = h.since || t; }
  }
  return { status, since, updated, hubs, online };
}

export type IngestInput = {
  key: string;
  state?: string;            // 허브의 원본 상태 이름
  nodes_online?: number;
  fw?: string;
  event?: { kind: string; severity?: string; message?: string; t?: number };
};

export type IngestResult = { ok: true; member: string; status: CareStatus; alert?: string; pending?: number } | { ok: false; error: string };

/**
 * 허브 -> 클라우드. 라우터를 통해 올라오므로 폰이 같은 Wi-Fi 에 없어도 된다.
 * 상태가 바뀌면 기록하고, 낙상이면 경보를 만든다.
 */
export async function ingest(input: IngestInput): Promise<IngestResult> {
  const hub = one<{ key: string; member: string; status: string; since: number }>(
    "SELECT key,member,status,since FROM hubs WHERE key=?", input.key);
  if (!hub) return { ok: false, error: "등록되지 않은 허브 키입니다." };

  const t = now();
  const wasStale = !!one("SELECT key FROM hubs WHERE key=? AND (last_seen=0 OR ?-last_seen>?)", input.key, t, HUB_TIMEOUT_S);
  const next = input.state ? coarse(input.state) : (hub.status as CareStatus);
  const changed = next !== hub.status;

  run(`UPDATE hubs SET last_seen=?, status=?, since=?, online=1,
         nodes=COALESCE(?, nodes), fw=COALESCE(?, fw) WHERE key=?`,
      t, next, changed ? t : (hub.since || t),
      input.nodes_online ?? null, input.fw ? input.fw.slice(0, 24) : null, input.key);

  if (changed) run("INSERT INTO status_log(member,t,status) VALUES(?,?,?)", hub.member, t, next);

  let alertId: string | undefined;
  const fallEvent = input.event && /fall/i.test(input.event.kind);
  if ((changed && next === "fall_risk") || fallEvent) {
    const open = one<Alert>("SELECT * FROM alerts WHERE member=? AND kind='fall' AND status='pending' ORDER BY t DESC", hub.member);
    if (!open) alertId = await raiseFall(hub.member, input.event?.message);
    else alertId = open.id;
  }
  // 다시 움직이기 시작했다면 본인이 일어난 것이다. 아직 신고 전이면 취소한다.
  if (changed && next === "active") resolveOpenFalls(hub.member, "다시 움직이기 시작했습니다.");
  if (wasStale) run("UPDATE alerts SET status='resolved' WHERE member=? AND kind='offline' AND status='pending'", hub.member);

  const pending = await sweepDue(hub.member);
  return { ok: true, member: hub.member, status: next, alert: alertId, pending };
}

/** 낙상 경보를 만들고 모든 기기에 강제 알림을 보낸다. */
export async function raiseFall(member: string, message?: string): Promise<string> {
  const s = settingsFor(member);
  const id = uid("a_");
  const t = now();
  run(`INSERT INTO alerts(id,member,t,kind,severity,status,message,meta)
       VALUES(?,?,?,'fall','critical','pending',?,?)`,
      id, member, t, message || "급격한 움직임 뒤 오래 멈춰 있습니다. 낙상일 수 있습니다.",
      JSON.stringify({ auto_report_s: s.auto_report_s, due: t + s.auto_report_s }));
  await notifyAlert(member, id, s);
  return id;
}

async function notifyAlert(member: string, alertId: string, s: Settings) {
  const a = one<Alert>("SELECT * FROM alerts WHERE id=?", alertId);
  if (!a) return;
  const secs = s.auto_report_s;
  const body: Parameters<typeof pushToMember>[1] = {
    type: "fall",
    title: "낙상 위험 감지",
    body: `${a.message}\n${secs}초 안에 확인하지 않으면 자동으로 신고서가 만들어집니다.`,
    alert: alertId,
    status: "fall_risk",
    url: `/?alert=${alertId}`,
    siren: !!s.siren,
    t: a.t,
  };
  if (s.notify_push) await pushToMember(member, body, true);
  if (s.ntfy) await pushNtfy(s.ntfy, "낙상 위험 감지", body.body, true);
}

/** "괜찮아요" 확인. 자동 신고를 멈춘다. */
export function ackAlert(member: string, alertId: string, by: string): Alert | null {
  const a = one<Alert>("SELECT * FROM alerts WHERE id=? AND member=?", alertId, member);
  if (!a) return null;
  if (a.status === "pending") run("UPDATE alerts SET status='ack', ack_t=?, ack_by=? WHERE id=?", now(), by.slice(0, 40), alertId);
  return one<Alert>("SELECT * FROM alerts WHERE id=?", alertId);
}

export function resolveOpenFalls(member: string, why: string) {
  run("UPDATE alerts SET status='resolved', ack_t=?, ack_by=? WHERE member=? AND kind='fall' AND status='pending'",
      now(), "자동 " + why, member);
}

/** 확인 시간이 지난 낙상 경보를 신고로 올린다. 요청이 올 때마다 돌기 때문에 별도 스케줄러가 필요 없다. */
export async function sweepDue(member: string): Promise<number> {
  const open = all<Alert>("SELECT * FROM alerts WHERE member=? AND kind='fall' AND status='pending'", member);
  let pending = 0;
  for (const a of open) {
    const meta = safeJson(a.meta);
    const due = typeof meta.due === "number" ? meta.due : a.t + 60;
    if (now() >= due) {
      const rep = buildReport(member, { mode: "auto", alert: a.id, reason: a.message });
      run("UPDATE alerts SET status='reported', report=? WHERE id=?", rep.id, a.id);
      await deliverReport(rep);
    } else pending++;
  }
  return pending;
}

/**
 * 지금 화면에 띄워야 할 낙상 경보. 가장 최근 것 하나만 본다.
 * 본인이 "괜찮습니다"를 눌렀거나 스스로 일어난 뒤에는, 상태가 아직 낙상으로 보이더라도
 * 같은 일로 다시 경보를 울리지 않는다. 새 사건이 나면 새 경보가 생긴다.
 */
export function openAlert(member: string): Alert | null {
  const latest = one<Alert>("SELECT * FROM alerts WHERE member=? AND kind='fall' ORDER BY t DESC", member);
  if (!latest) return null;
  if (latest.status === "pending") return latest;
  // 신고까지 간 경보는 아직 쓰러져 있는 동안만 화면에 남긴다.
  if (latest.status === "reported" && statusOf(member).status === "fall_risk") return latest;
  return null;
}

/** 허브가 조용해지면 한 번만 알린다. 전원이 빠졌거나 인터넷이 끊긴 경우다. */
export async function sweepOffline(member: string): Promise<void> {
  const t = now();
  const hubs = hubsOf(member);
  const everSeen = hubs.some((h) => h.last_seen > 0);
  const anyLive = hubs.some((h) => h.last_seen > 0 && t - h.last_seen < HUB_TIMEOUT_S);
  if (!everSeen || anyLive) return;
  const open = one<Alert>("SELECT * FROM alerts WHERE member=? AND kind='offline' AND status='pending'", member);
  if (open) return;
  const id = uid("a_");
  run(`INSERT INTO alerts(id,member,t,kind,severity,status,message,meta)
       VALUES(?,?,?,'offline','warning','pending',?,'{}')`,
      id, member, t, "센서에서 값이 올라오지 않습니다. 허브 전원과 인터넷을 확인해 주세요.");
  const s = settingsFor(member);
  if (s.notify_push) {
    await pushToMember(member, {
      type: "offline", title: "센서가 조용합니다",
      body: "허브에서 값이 올라오지 않습니다. 전원과 인터넷을 확인해 주세요.",
      url: "/", t,
    }, false);
  }
}

export function safeJson(s: string | null | undefined): Record<string, unknown> {
  try { return s ? JSON.parse(s) : {}; } catch { return {}; }
}

/** 사생활 보호 타임라인. 상태 세 가지만, 분 단위로. */
export function statusTimeline(member: string, hours = 24): { t: number; status: CareStatus }[] {
  const t0 = now() - hours * 3600;
  return all<{ t: number; status: CareStatus }>(
    "SELECT t,status FROM status_log WHERE member=? AND t>=? ORDER BY t", member, t0);
}
