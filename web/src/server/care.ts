// 상태 모델과 경보. 이 파일이 "사생활 보호" 규칙과 "경보 사다리"를 지키는 곳이다.
//
// 허브는 원본 상태(정지/이동/모션 지수/호흡수 ...)를 올리지만, 클라우드에 남기고
// 화면에 보여 주는 값은 세 가지뿐이다.
//     active    활동 중   (집에 있고 움직임이 정상)
//     away      부재 중   (집에 사람이 없음)
//     fall_risk 낙상 위험 (급격한 움직임 뒤 장시간 정지)
// 무엇을 하고 있었는지(걷기·앉기·눕기·수면·호흡수)는 저장하지 않는다.
//
// 경보는 한 번에 최고 등급으로 가지 않고 계단을 탄다.
//     본인에게 → (ladder_s) → 보호자 전원에게 → (report_s) → 신고서
// 중간에 누구든 "확인했어요" 를 찍으면 거기서 멈춘다.
import { all, Alert, AlertAck, Checkin, Med, now, one, run, Settings, settingsFor, uid, kvGet, kvSet } from "./db";
import { guardiansViewing } from "./auth";
import { pushNtfy, pushToMember, PushBody } from "./push";
import { buildReport, deliverReport } from "./dispatch";
import { guardOf, tripsOf } from "./geo";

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

// ---------------------------------------------------------------- 알림 보내기

/**
 * 알림을 누구에게 보낼지. 사다리의 첫 칸은 본인에게만 가야 하므로 이걸 나눠 둔다.
 *     self       대상자 본인 기기에만
 *     guardians  연결된 보호자 기기에만
 *     all        둘 다
 */
export type Audience = "self" | "guardians" | "all";

export async function pushEveryone(target: string, body: PushBody, critical = false, who: Audience = "all") {
  const s = settingsFor(target);
  if (!s.notify_push) return;
  if (who !== "guardians") await pushToMember(target, body, critical);
  if (who !== "self") {
    for (const g of guardiansViewing(target)) await pushToMember(g.member.id, body, critical);
  }
  if (s.ntfy && who !== "self") await pushNtfy(s.ntfy, body.title, body.body, critical);
}

/** 지금 경보를 눌러 둔 상태인가. 사용자가 스스로 정한 시간이라 존중한다.
 *  다만 낙상만은 억제하지 않는다. 사람이 쓰러진 것을 시간표로 덮을 수는 없다. */
export function suppressed(member: string): boolean {
  const s = settingsFor(member);
  return (s.suppress_until || 0) > now();
}

export function suppress(member: string, minutes: number, reason: string) {
  run("UPDATE settings SET suppress_until=?, suppress_reason=? WHERE member=?",
      now() + Math.max(0, minutes) * 60, reason.slice(0, 60), member);
}

// ---------------------------------------------------------------- 들어오는 값

export type IngestInput = {
  key: string;
  state?: string;            // 허브의 원본 상태 이름
  nodes_online?: number;
  fw?: string;
  still_s?: number;          // 움직임 없이 지난 시간. 무동작 경보의 근거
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

  // 허브가 직접 올린 사건(무동작 등)
  if (input.event && /inactive|still/i.test(input.event.kind)) await raiseInactive(hub.member, input.event.message);
  if (typeof input.still_s === "number") await checkInactive(hub.member, input.still_s);

  await crossCheck(hub.member, next);

  const pending = await sweepDue(hub.member);
  return { ok: true, member: hub.member, status: next, alert: alertId, pending };
}

// ---------------------------------------------------------------- 경보 만들기

type RaiseInput = {
  member: string; kind: string; severity: string; message: string;
  title: string; ladder?: boolean; siren?: boolean; meta?: Record<string, unknown>;
};

export const KIND_TITLE: Record<string, string> = {
  fall: "낙상 위험", inactive: "오래 조용합니다", intrusion: "빈집에 움직임",
  mismatch: "확인이 필요합니다", checkin: "안부 확인에 답이 없습니다", offline: "센서가 조용합니다",
};

/**
 * 경보 하나의 시간표. 보호자가 손 쓸 시간을 반드시 한 칸은 갖도록 한다.
 *
 * 보호자가 집 밖이면 자동 신고까지의 시간이 짧아지는데(geo 의 report_s), 그 값이
 * 계단 한 칸과 같아지면 보호자 단계가 0초가 되어 곧바로 신고로 넘어간다.
 * 실제로 그렇게 새는 것을 보고 아래 하한을 넣었다.
 */
export function deadlines(a: Alert): { ladderAt: number; reportAt: number } {
  const meta = safeJson(a.meta);
  const ladder = typeof meta.ladder_s === "number" ? meta.ladder_s : 30;
  const reportS = typeof meta.report_s === "number" ? meta.report_s : 60;
  return { ladderAt: a.t + ladder, reportAt: a.t + Math.max(reportS, ladder * 2) };
}

/** 같은 종류로 이미 열린 경보가 있으면 새로 만들지 않는다. */
function openOf(member: string, kind: string): Alert | null {
  return one<Alert>("SELECT * FROM alerts WHERE member=? AND kind=? AND status='pending' ORDER BY t DESC", member, kind);
}

async function raise(input: RaiseInput): Promise<string> {
  const s = settingsFor(input.member);
  const id = uid("a_");
  const t = now();
  const g = guardOf(input.member);
  const ladder = input.ladder !== false;
  const meta = {
    ...(input.meta ?? {}),
    ladder_s: s.ladder_s,
    report_s: g.report_s,
    due: t + (ladder ? s.ladder_s : 0),
  };
  run(`INSERT INTO alerts(id,member,t,kind,severity,status,message,meta,stage)
       VALUES(?,?,?,?,?,'pending',?,?,?)`,
      id, input.member, t, input.kind, input.severity, input.message, JSON.stringify(meta),
      ladder ? "self" : "all");

  const body: PushBody = {
    type: input.kind === "fall" ? "fall" : "status",
    title: input.title,
    body: input.message,
    alert: id,
    url: `/?alert=${id}`,
    siren: input.siren ?? (input.severity === "critical" && !!s.siren),
    t,
  };
  // 사다리의 첫 칸은 본인에게만 간다. 두 번째 칸에서 보호자로 넓어진다.
  await pushEveryone(input.member, body, input.severity === "critical", ladder ? "self" : "all");
  return id;
}

/** 낙상 경보. 계단의 첫 칸에서 시작한다. */
export async function raiseFall(member: string, message?: string): Promise<string> {
  const g = guardOf(member);
  const s = settingsFor(member);
  return raise({
    member, kind: "fall", severity: "critical",
    title: "낙상 위험 감지",
    message: message || "급격한 움직임 뒤 오래 멈춰 있습니다. 낙상일 수 있습니다.",
    meta: { auto_report_s: g.report_s, ladder_s: s.ladder_s },
  });
}

/** 오래 움직임이 없을 때. 규칙만으로 잡히므로 모델과 무관하게 돈다. */
export async function raiseInactive(member: string, message?: string): Promise<string | undefined> {
  if (suppressed(member)) return;
  if (openOf(member, "inactive")) return;
  const s = settingsFor(member);
  return raise({
    member, kind: "inactive", severity: "warning",
    title: "오래 조용합니다",
    message: message || `${s.inactive_h}시간째 움직임이 없습니다. 한번 확인해 주세요.`,
  });
}

async function checkInactive(member: string, still_s: number) {
  const s = settingsFor(member);
  if (still_s >= Math.max(1, s.inactive_h) * 3600) await raiseInactive(member);
  else if (still_s < 300) run("UPDATE alerts SET status='resolved' WHERE member=? AND kind='inactive' AND status='pending'", member);
}

/** 빈집에 사람이 있다. 대상자 폰이 집 밖인데 센서가 활동을 본 경우. */
export async function raiseIntrusion(member: string): Promise<string | undefined> {
  if (suppressed(member) || openOf(member, "intrusion")) return;
  return raise({
    member, kind: "intrusion", severity: "warning",
    title: "빈집에 움직임",
    message: "집을 비우셨는데 집 안에서 움직임이 감지됩니다.",
  });
}

/** 집에 계신데 센서가 아무도 없다고 한다. 열 분 넘게 이어질 때만 올린다. */
export async function raiseMismatch(member: string): Promise<string | undefined> {
  if (suppressed(member) || openOf(member, "mismatch")) return;
  return raise({
    member, kind: "mismatch", severity: "warning",
    title: "확인이 필요합니다",
    message: "집에 계신 것 같은데 센서에는 움직임이 잡히지 않습니다.",
  });
}

const MISMATCH_HOLD_S = 600;

/** 센서 판정과 폰 위치를 맞춰 본다. 어긋나는 순간이 사고일 때가 있다. */
export async function crossCheck(member: string, status: CareStatus) {
  const s = settingsFor(member);
  if (!s.cross_check) return;
  const g = guardOf(member);
  const sub = g.subject;
  if (!sub.fresh) return;                       // 위치를 모르면 대조하지 않는다

  if (sub.zone === "away" && status === "active") { await raiseIntrusion(member); return; }
  run("UPDATE alerts SET status='resolved' WHERE member=? AND kind='intrusion' AND status='pending'", member);

  const k = `mismatch:${member}`;
  if (sub.zone === "home" && status === "away") {
    const since = Number(kvGet(k) || 0);
    if (!since) { kvSet(k, String(now())); return; }
    if (now() - since >= MISMATCH_HOLD_S) await raiseMismatch(member);
  } else {
    kvSet(k, "0");
    run("UPDATE alerts SET status='resolved' WHERE member=? AND kind='mismatch' AND status='pending'", member);
  }
}

// ---------------------------------------------------------------- 확인과 사다리

/** "괜찮아요" 확인. 자동 신고를 멈춘다. */
export function ackAlert(member: string, alertId: string, by: string): Alert | null {
  const a = one<Alert>("SELECT * FROM alerts WHERE id=? AND member=?", alertId, member);
  if (!a) return null;
  if (a.status === "pending") run("UPDATE alerts SET status='ack', ack_t=?, ack_by=? WHERE id=?", now(), by.slice(0, 40), alertId);
  return one<Alert>("SELECT * FROM alerts WHERE id=?", alertId);
}

/** "제가 확인했어요" 도장. 여러 사람이 찍을 수 있고, 다른 보호자에게 보인다. */
export function stampAlert(alertId: string, member: string, name: string, note = ""): AlertAck[] {
  run("INSERT INTO alert_acks(id,alert,member,name,t,note) VALUES(?,?,?,?,?,?)",
      uid("k_"), alertId, member, name.slice(0, 20), now(), note.slice(0, 100));
  return acksOf(alertId);
}

export function acksOf(alertId: string): AlertAck[] {
  return all<AlertAck>("SELECT * FROM alert_acks WHERE alert=? ORDER BY t", alertId);
}

/** 이 경보가 잘못 울렸다고 표시한다. 다음 학습에 쓸 표시이기도 하다. */
export function markFalse(member: string, alertId: string, by: string): Alert | null {
  const a = one<Alert>("SELECT * FROM alerts WHERE id=? AND member=?", alertId, member);
  if (!a) return null;
  const meta = safeJson(a.meta);
  meta.false_alarm = true; meta.false_by = by.slice(0, 20); meta.false_t = now();
  run("UPDATE alerts SET status='false', ack_t=?, ack_by=?, meta=? WHERE id=?",
      now(), by.slice(0, 40), JSON.stringify(meta), alertId);
  return one<Alert>("SELECT * FROM alerts WHERE id=?", alertId);
}

export function falseAlarmsToday(member: string): number {
  const t0 = startOfDay(now());
  return all<Alert>("SELECT id FROM alerts WHERE member=? AND status='false' AND t>=?", member, t0).length;
}

export function resolveOpenFalls(member: string, why: string) {
  run("UPDATE alerts SET status='resolved', ack_t=?, ack_by=? WHERE member=? AND kind='fall' AND status='pending'",
      now(), "자동 " + why, member);
}

/**
 * 계단을 한 칸씩 올린다. 요청이 올 때마다 돌기 때문에 별도 스케줄러가 필요 없다.
 *     self      본인에게만 알렸다
 *     guardians 보호자 전원에게 넓혔다
 *     신고서    낙상만. 나머지는 보호자 단계에서 멈춘다
 */
export async function sweepDue(member: string): Promise<number> {
  const open = all<Alert>("SELECT * FROM alerts WHERE member=? AND status='pending'", member);
  let pending = 0;
  for (const a of open) {
    const { ladderAt, reportAt } = deadlines(a);
    const stage = a.stage || "self";
    const t = now();

    if (stage === "self" && t >= ladderAt) {
      run("UPDATE alerts SET stage='guardians' WHERE id=?", a.id);
      await pushEveryone(member, {
        type: a.kind === "fall" ? "fall" : "status",
        title: a.kind === "fall" ? "낙상 위험 (보호자 확인 요청)" : (KIND_TITLE[a.kind] ?? "확인이 필요합니다"),
        body: `${a.message}\n본인 확인이 없어 보호자에게 알립니다.`,
        alert: a.id, url: `/?alert=${a.id}`, siren: a.severity === "critical", t,
      }, a.severity === "critical", "guardians");
      pending++;
      continue;
    }
    if (a.kind === "fall" && t >= reportAt) {
      const rep = buildReport(member, { mode: "auto", alert: a.id, reason: a.message });
      run("UPDATE alerts SET status='reported', stage='report', report=? WHERE id=?", rep.id, a.id);
      await deliverReport(rep);
      continue;
    }
    pending++;
  }
  return pending;
}

/**
 * 지금 화면에 띄워야 할 경보. 가장 최근 것 하나만 본다.
 * 본인이 "괜찮습니다"를 눌렀거나 스스로 일어난 뒤에는, 상태가 아직 낙상으로 보이더라도
 * 같은 일로 다시 경보를 울리지 않는다. 새 사건이 나면 새 경보가 생긴다.
 */
export function openAlert(member: string): Alert | null {
  const kinds = "('fall','inactive','intrusion','mismatch','checkin')";
  const pending = all<Alert>(
    `SELECT * FROM alerts WHERE member=? AND status='pending' AND kind IN ${kinds} ORDER BY t DESC`, member);
  if (pending.length) {
    // 낙상이 다른 무엇보다 먼저다. 안부 확인 때문에 낙상 카드가 가려지면 안 된다.
    const rank: Record<string, number> = { fall: 3, intrusion: 2, inactive: 2, mismatch: 1, checkin: 1 };
    pending.sort((a, b) => (rank[b.kind] ?? 0) - (rank[a.kind] ?? 0) || b.t - a.t);
    return pending[0];
  }
  const latestFall = one<Alert>("SELECT * FROM alerts WHERE member=? AND kind='fall' ORDER BY t DESC", member);
  if (latestFall?.status === "reported" && statusOf(member).status === "fall_risk") return latestFall;
  return null;
}

/** 허브가 조용해지면 한 번만 알린다. 전원이 빠졌거나 인터넷이 끊긴 경우다. */
export async function sweepOffline(member: string): Promise<void> {
  const t = now();
  const hubs = hubsOf(member);
  const everSeen = hubs.some((h) => h.last_seen > 0);
  const anyLive = hubs.some((h) => h.last_seen > 0 && t - h.last_seen < HUB_TIMEOUT_S);
  if (!everSeen || anyLive) return;
  if (openOf(member, "offline")) return;
  const id = uid("a_");
  run(`INSERT INTO alerts(id,member,t,kind,severity,status,message,meta,stage)
       VALUES(?,?,?,'offline','warning','pending',?,'{}','all')`,
      id, member, t, "센서에서 값이 올라오지 않습니다. 허브 전원과 인터넷을 확인해 주세요.");
  await pushEveryone(member, {
    type: "offline", title: "센서가 조용합니다",
    body: "허브에서 값이 올라오지 않습니다. 전원과 인터넷을 확인해 주세요.",
    url: "/", t,
  }, false, "all");
}

// ---------------------------------------------------------------- 안부 확인

function startOfDay(t: number): number {
  const d = new Date(t * 1000);
  d.setHours(0, 0, 0, 0);
  return d.getTime() / 1000;
}
function dayKey(t: number): string {
  const d = new Date(t * 1000);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
}
function todayAt(hhmm: string): number | null {
  const m = /^(\d{1,2}):(\d{2})$/.exec(hhmm || "");
  if (!m) return null;
  const d = new Date();
  d.setHours(Number(m[1]), Number(m[2]), 0, 0);
  return d.getTime() / 1000;
}

export function openCheckin(member: string): Checkin | null {
  return one<Checkin>("SELECT * FROM checkins WHERE member=? AND status='pending' ORDER BY t DESC", member);
}

/** 시간이 되면 안부를 묻고, 답이 없으면 보호자에게 넘긴다. 센서와 완전히 무관하게 돈다. */
export async function checkinTick(member: string): Promise<void> {
  const s = settingsFor(member);
  const t = now();

  // 답이 없는 채로 기한이 지난 것
  const pending = openCheckin(member);
  if (pending && t >= pending.due) {
    run("UPDATE checkins SET status='missed' WHERE id=?", pending.id);
    if (!openOf(member, "checkin")) {
      await raise({
        member, kind: "checkin", severity: "warning",
        title: "안부 확인에 답이 없습니다",
        message: "안부 확인을 보냈는데 응답이 없습니다. 연락해 보시는 게 좋겠습니다.",
      });
    }
    return;
  }
  if (pending) return;

  const at = todayAt(s.checkin_at);
  if (at === null || t < at) return;
  const key = `checkin:${member}`;
  if (kvGet(key) === dayKey(t)) return;
  kvSet(key, dayKey(t));

  const id = uid("c_");
  const wait = Math.max(5, s.checkin_wait_min) * 60;
  run("INSERT INTO checkins(id,member,t,due,status) VALUES(?,?,?,?,'pending')", id, member, t, t + wait);
  await pushEveryone(member, {
    type: "status", title: "안부 확인",
    body: "괜찮으신가요? 눌러서 알려 주세요.",
    checkin: id, url: `/?checkin=${id}`, t,
  }, false, "self");
}

export function answerCheckin(member: string, id: string, answer: string): Checkin | null {
  const c = one<Checkin>("SELECT * FROM checkins WHERE id=? AND member=?", id, member);
  if (!c) return null;
  run("UPDATE checkins SET status='ok', answered_t=?, answer=? WHERE id=?", now(), answer.slice(0, 40), id);
  run("UPDATE alerts SET status='resolved' WHERE member=? AND kind='checkin' AND status='pending'", member);
  return one<Checkin>("SELECT * FROM checkins WHERE id=?", id);
}

/** 아침에 한 줄. 경보만 있는 앱은 무소식이 불안하다. */
export async function morningTick(member: string): Promise<void> {
  const s = settingsFor(member);
  const at = todayAt(s.morning_at);
  if (at === null || now() < at) return;
  const key = `morning:${member}`;
  if (kvGet(key) === dayKey(now())) return;
  kvSet(key, dayKey(now()));
  const sum = daySummary(member);
  await pushEveryone(member, {
    type: "status", title: "오늘의 안부",
    body: sum.active_min > 0
      ? `오늘도 평소처럼 움직이고 계십니다. 활동 ${Math.round(sum.active_min)}분, 외출 ${sum.trips}회.`
      : "오늘도 별일 없이 지내고 계십니다.",
    url: "/", t: now(),
  }, false, "all");
}

// ---------------------------------------------------------------- 약 복용

export function medsOf(member: string): Med[] {
  return all<Med>("SELECT * FROM meds WHERE member=? AND active=1 ORDER BY created", member);
}

export type MedSlot = { med: Med; slot: string; taken: boolean; at: number };

/** 오늘 먹어야 할 것과 먹은 것. 시각은 "08:00,20:00" 처럼 쉼표로 둔다. */
export function medsToday(member: string): MedSlot[] {
  const day = dayKey(now());
  const taken = new Set(all<{ med: string; slot: string }>(
    "SELECT med,slot FROM med_log WHERE member=? AND day=?", member, day).map((r) => `${r.med}|${r.slot}`));
  const out: MedSlot[] = [];
  for (const m of medsOf(member)) {
    for (const slot of (m.times || "").split(",").map((x) => x.trim()).filter(Boolean)) {
      const at = todayAt(slot);
      out.push({ med: m, slot, taken: taken.has(`${m.id}|${slot}`), at: at ?? 0 });
    }
  }
  return out.sort((a, b) => a.at - b.at);
}

export function takeMed(member: string, medId: string, slot: string, taken: boolean) {
  const day = dayKey(now());
  if (taken) {
    run(`INSERT INTO med_log(id,member,med,day,slot,taken_t) VALUES(?,?,?,?,?,?)
         ON CONFLICT(med,day,slot) DO UPDATE SET taken_t=excluded.taken_t`,
        uid("g_"), member, medId, day, slot, now());
  } else {
    run("DELETE FROM med_log WHERE med=? AND day=? AND slot=?", medId, day, slot);
  }
}

/** 먹을 시각이 지났는데 표시가 없으면 한 번 알린다. */
export async function medsTick(member: string): Promise<void> {
  const t = now();
  for (const s of medsToday(member)) {
    if (s.taken || !s.at || t < s.at || t - s.at > 3600) continue;
    const key = `med:${s.med.id}:${s.slot}:${dayKey(t)}`;
    if (kvGet(key)) continue;
    kvSet(key, "1");
    await pushEveryone(member, {
      type: "status", title: "약 드실 시간입니다",
      body: `${s.slot} ${s.med.name}${s.med.dose ? ` (${s.med.dose})` : ""}`,
      url: "/", t,
    }, false, "self");
  }
}

// ---------------------------------------------------------------- 요약

export type DaySummary = {
  day: string; active_min: number; away_min: number; night_min: number;
  trips: number; alerts: number; false_alarms: number;
};

/** 상태 세 가지만으로 만든 하루 요약. 새 데이터를 올리지 않아도 나온다. */
export function daySummary(member: string, at = now()): DaySummary {
  const t0 = startOfDay(at), t1 = Math.min(now(), t0 + 86400);
  const rows = all<{ t: number; status: CareStatus }>(
    "SELECT t,status FROM status_log WHERE member=? AND t<? ORDER BY t", member, t1);
  let active = 0, away = 0, night = 0;
  let cur: CareStatus = "unknown", curT = t0;
  for (const r of rows) {
    if (r.t <= t0) { cur = r.status; continue; }
    const span = r.t - Math.max(curT, t0);
    if (span > 0) { if (cur === "active") { active += span; if (isNight(curT)) night += span; } else if (cur === "away") away += span; }
    cur = r.status; curT = r.t;
  }
  const tail = t1 - Math.max(curT, t0);
  if (tail > 0) { if (cur === "active") { active += tail; if (isNight(curT)) night += tail; } else if (cur === "away") away += tail; }

  const alerts = all<Alert>("SELECT id FROM alerts WHERE member=? AND t>=? AND t<?", member, t0, t1).length;
  return {
    day: dayKey(t0),
    active_min: Math.round(active / 60), away_min: Math.round(away / 60), night_min: Math.round(night / 60),
    trips: tripsOf(member, 24).length,
    alerts, false_alarms: falseAlarmsToday(member),
  };
}

function isNight(t: number): boolean {
  const h = new Date(t * 1000).getHours();
  return h < 6 || h >= 23;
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

/** 화면을 그릴 때마다 한 번 도는 정리. 스케줄러 없이 이걸로 버틴다. */
export async function tick(member: string): Promise<void> {
  await sweepDue(member);
  await sweepOffline(member);
  await checkinTick(member);
  await medsTick(member);
  await morningTick(member);
}

export type { Settings };
