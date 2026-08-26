// SQLite store for the care service (회원 · 보호자 · 알림 · 신고 · 푸시 구독).
//
// Node 22+ ships SQLite in the standard library, so the care server needs no
// database add-on: one file on the machine that runs the site.
//   GS_DATA_DIR=/path   원하는 곳에 두고 싶을 때
//   기본값 web/.data (Vercel 처럼 쓰기 금지 파일시스템이면 /tmp 로 내려간다)
import { DatabaseSync } from "node:sqlite";
import { existsSync, mkdirSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import crypto from "node:crypto";

export type Member = {
  id: string; phone: string; name: string; birth: string; gender: string;
  zip: string; addr: string; addr_detail: string; health: string; home_name: string; created: number;
  home_lat: number; home_lon: number; home_radius_m: number;
  view_key: string;
};
export type Guardian = { id: string; member: string; name: string; relation: string; phone: string; notify: number };
export type Sub = { id: string; member: string; endpoint: string; p256dh: string; auth: string; ua: string; created: number; fails: number };
export type Alert = {
  id: string; member: string; t: number; kind: string; severity: string; status: string;
  message: string; ack_t: number | null; ack_by: string | null; meta: string; report: string | null;
  stage: string;
};
export type Report = { id: string; member: string; alert: string | null; t: number; mode: string; status: string; body: string; meta: string };
export type Settings = {
  member: string; auto_report_s: number; notify_site: number; notify_push: number;
  siren: number; quiet_from: string; quiet_to: string; ntfy: string;
  guard_mode: string; guard_report_s: number; cross_check: number;
  checkin_at: string; checkin_wait_min: number; morning_at: string; ladder_s: number;
  inactive_h: number; sensitivity: number; suppress_until: number; suppress_reason: string;
  big_text: number; demo: number;
};
export type Link = { id: string; viewer: string; target: string; role: string; created: number };
export type Invite = { code: string; target: string; name: string; created: number; expires: number; used_by: string | null; used_t: number | null };
export type AlertAck = { id: string; alert: string; member: string; name: string; t: number; note: string };
export type Checkin = { id: string; member: string; t: number; due: number; status: string; answered_t: number | null; answer: string };
export type Med = { id: string; member: string; name: string; dose: string; times: string; active: number; created: number };
export type MedLog = { id: string; member: string; med: string; day: string; slot: string; taken_t: number };
/** 폰이 집 안인지 밖인지. 좌표는 남기지 않고 집까지의 거리만 남긴다.
 *  role 은 그 폰이 누구 것인지다. subject = 대상자, guardian = 보호자. */
export type Presence = {
  id: number; member: string; t: number; role: string; device: string;
  zone: string; dist_m: number; acc_m: number; source: string;
};

const SCHEMA = `
CREATE TABLE IF NOT EXISTS members (
  id TEXT PRIMARY KEY, phone TEXT UNIQUE NOT NULL, pw TEXT NOT NULL, name TEXT NOT NULL,
  birth TEXT DEFAULT '', gender TEXT DEFAULT '', zip TEXT DEFAULT '', addr TEXT DEFAULT '',
  addr_detail TEXT DEFAULT '', health TEXT DEFAULT '', home_name TEXT DEFAULT '우리 집', created REAL
);
CREATE TABLE IF NOT EXISTS guardians (
  id TEXT PRIMARY KEY, member TEXT NOT NULL, name TEXT, relation TEXT, phone TEXT, notify INTEGER DEFAULT 1, created REAL
);
CREATE INDEX IF NOT EXISTS guardians_member ON guardians(member);
CREATE TABLE IF NOT EXISTS auth_sessions (
  token TEXT PRIMARY KEY, member TEXT NOT NULL, created REAL, expires REAL, ua TEXT
);
CREATE TABLE IF NOT EXISTS subs (
  id TEXT PRIMARY KEY, member TEXT NOT NULL, endpoint TEXT UNIQUE NOT NULL, p256dh TEXT, auth TEXT,
  ua TEXT, created REAL, last_ok REAL, fails INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS subs_member ON subs(member);
CREATE TABLE IF NOT EXISTS hubs (
  key TEXT PRIMARY KEY, member TEXT NOT NULL, name TEXT, created REAL, last_seen REAL,
  status TEXT DEFAULT 'unknown', since REAL, online INTEGER DEFAULT 0, nodes INTEGER DEFAULT 0, fw TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS hubs_member ON hubs(member);
CREATE TABLE IF NOT EXISTS status_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, member TEXT NOT NULL, t REAL, status TEXT
);
CREATE INDEX IF NOT EXISTS status_log_member_t ON status_log(member, t);
CREATE TABLE IF NOT EXISTS alerts (
  id TEXT PRIMARY KEY, member TEXT NOT NULL, t REAL, kind TEXT, severity TEXT, status TEXT,
  message TEXT, ack_t REAL, ack_by TEXT, meta TEXT DEFAULT '{}', report TEXT
);
CREATE INDEX IF NOT EXISTS alerts_member_t ON alerts(member, t);
CREATE TABLE IF NOT EXISTS reports (
  id TEXT PRIMARY KEY, member TEXT NOT NULL, alert TEXT, t REAL, mode TEXT, status TEXT,
  body TEXT, meta TEXT DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS reports_member_t ON reports(member, t);
CREATE TABLE IF NOT EXISTS settings (
  member TEXT PRIMARY KEY, auto_report_s INTEGER DEFAULT 60, notify_site INTEGER DEFAULT 1,
  notify_push INTEGER DEFAULT 1, siren INTEGER DEFAULT 1, quiet_from TEXT DEFAULT '', quiet_to TEXT DEFAULT '',
  ntfy TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS presence (
  id INTEGER PRIMARY KEY AUTOINCREMENT, member TEXT NOT NULL, t REAL,
  role TEXT DEFAULT 'subject', device TEXT DEFAULT '',
  zone TEXT DEFAULT 'unknown', dist_m INTEGER DEFAULT -1, acc_m INTEGER DEFAULT -1, source TEXT DEFAULT 'gps'
);
CREATE INDEX IF NOT EXISTS presence_member_t ON presence(member, role, t);
-- 보호자가 자기 계정으로 대상자 화면을 보는 연결. viewer -> target.
CREATE TABLE IF NOT EXISTS links (
  id TEXT PRIMARY KEY, viewer TEXT NOT NULL, target TEXT NOT NULL, role TEXT DEFAULT 'guardian', created REAL
);
CREATE UNIQUE INDEX IF NOT EXISTS links_pair ON links(viewer, target);
CREATE INDEX IF NOT EXISTS links_target ON links(target);
CREATE TABLE IF NOT EXISTS invites (
  code TEXT PRIMARY KEY, target TEXT NOT NULL, name TEXT DEFAULT '', created REAL, expires REAL, used_by TEXT, used_t REAL
);
CREATE INDEX IF NOT EXISTS invites_target ON invites(target);
-- "제가 확인했어요" 도장. 한 경보에 여러 사람이 찍을 수 있다.
CREATE TABLE IF NOT EXISTS alert_acks (
  id TEXT PRIMARY KEY, alert TEXT NOT NULL, member TEXT, name TEXT, t REAL, note TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS alert_acks_alert ON alert_acks(alert);
CREATE TABLE IF NOT EXISTS checkins (
  id TEXT PRIMARY KEY, member TEXT NOT NULL, t REAL, due REAL, status TEXT DEFAULT 'pending',
  answered_t REAL, answer TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS checkins_member_t ON checkins(member, t);
CREATE TABLE IF NOT EXISTS meds (
  id TEXT PRIMARY KEY, member TEXT NOT NULL, name TEXT, dose TEXT DEFAULT '', times TEXT DEFAULT '',
  active INTEGER DEFAULT 1, created REAL
);
CREATE INDEX IF NOT EXISTS meds_member ON meds(member);
CREATE TABLE IF NOT EXISTS med_log (
  id TEXT PRIMARY KEY, member TEXT NOT NULL, med TEXT, day TEXT, slot TEXT, taken_t REAL
);
CREATE UNIQUE INDEX IF NOT EXISTS med_log_slot ON med_log(med, day, slot);
CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT);
`;

// 이미 만들어진 care.db 에는 CREATE TABLE IF NOT EXISTS 가 새 칸을 넣어 주지 않는다.
// 없는 칸만 붙인다. 예전 행은 기본값으로 읽힌다.
const ADDED: [string, string, string][] = [
  ["members", "home_lat", "REAL DEFAULT 0"],
  ["members", "home_lon", "REAL DEFAULT 0"],
  ["members", "home_radius_m", "INTEGER DEFAULT 150"],
  ["members", "view_key", "TEXT DEFAULT ''"],   // 앱이 로그인 없이 상태만 읽는 열쇠
  ["settings", "guard_mode", "TEXT DEFAULT 'auto'"],
  ["settings", "guard_report_s", "INTEGER DEFAULT 30"],
  ["settings", "cross_check", "INTEGER DEFAULT 1"],
  ["presence", "role", "TEXT DEFAULT 'subject'"],
  ["presence", "device", "TEXT DEFAULT ''"],
  ["settings", "checkin_at", "TEXT DEFAULT ''"],          // "10:00" 이면 매일 그 시각에 안부를 묻는다
  ["settings", "checkin_wait_min", "INTEGER DEFAULT 30"],  // 이 시간 안에 답이 없으면 보호자에게
  ["settings", "morning_at", "TEXT DEFAULT ''"],           // 아침 안심 알림 시각
  ["settings", "ladder_s", "INTEGER DEFAULT 30"],          // 경보 사다리 한 칸의 길이
  ["settings", "inactive_h", "INTEGER DEFAULT 3"],         // 이만큼 조용하면 무동작 경보
  ["settings", "sensitivity", "INTEGER DEFAULT 2"],        // 1 낮게 2 보통 3 민감하게
  ["settings", "suppress_until", "REAL DEFAULT 0"],        // 경보 억제 끝나는 시각
  ["settings", "suppress_reason", "TEXT DEFAULT ''"],
  ["settings", "big_text", "INTEGER DEFAULT 0"],
  ["settings", "demo", "INTEGER DEFAULT 0"],
  ["alerts", "stage", "TEXT DEFAULT ''"],                  // 사다리 어디까지 갔는지
];

function migrate(d: DatabaseSync) {
  for (const [table, col, decl] of ADDED) {
    const cols = (d.prepare(`PRAGMA table_info(${table})`).all() as { name: string }[]).map((r) => r.name);
    if (!cols.includes(col)) d.exec(`ALTER TABLE ${table} ADD COLUMN ${col} ${decl}`);
  }
}

function dataDir(): string {
  const wanted = process.env.GS_DATA_DIR || path.join(process.cwd(), ".data");
  try {
    if (!existsSync(/* turbopackIgnore: true */ wanted)) mkdirSync(/* turbopackIgnore: true */ wanted, { recursive: true });
    return wanted;
  } catch {
    const fallback = path.join(tmpdir(), "groundingsense");
    if (!existsSync(/* turbopackIgnore: true */ fallback)) mkdirSync(/* turbopackIgnore: true */ fallback, { recursive: true });
    return fallback;
  }
}

let _db: DatabaseSync | null = null;

export function db(): DatabaseSync {
  if (_db) return _db;
  const file = path.join(dataDir(), "care.db");
  const d = new DatabaseSync(file);
  d.exec("PRAGMA journal_mode=WAL");
  d.exec("PRAGMA foreign_keys=ON");
  d.exec(SCHEMA);
  migrate(d);
  _db = d;
  return d;
}

export const uid = (prefix = "") => prefix + crypto.randomBytes(9).toString("base64url");
export const now = () => Date.now() / 1000;

// ---------------------------------------------------------------- small helpers
type Row = Record<string, unknown>;

// node:sqlite 는 프로토타입이 없는 객체로 행을 돌려준다. 리액트 서버 컴포넌트는
// 그런 값을 화면 쪽으로 넘기지 못하므로 여기서 평범한 객체로 바꿔 둔다.
const plain = <T>(row: unknown): T => ({ ...(row as object) }) as T;

export function all<T = Row>(sql: string, ...args: unknown[]): T[] {
  return (db().prepare(sql).all(...(args as never[])) as unknown[]).map((r) => plain<T>(r));
}
export function one<T = Row>(sql: string, ...args: unknown[]): T | null {
  const r = db().prepare(sql).get(...(args as never[]));
  return r === undefined || r === null ? null : plain<T>(r);
}
export function run(sql: string, ...args: unknown[]) {
  return db().prepare(sql).run(...(args as never[]));
}

export function kvGet(k: string): string | null {
  return one<{ v: string }>("SELECT v FROM kv WHERE k=?", k)?.v ?? null;
}
export function kvSet(k: string, v: string) {
  run("INSERT INTO kv(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", k, v);
}

export function settingsFor(member: string): Settings {
  let s = one<Settings>("SELECT * FROM settings WHERE member=?", member);
  if (!s) {
    run("INSERT OR IGNORE INTO settings(member) VALUES(?)", member);
    s = one<Settings>("SELECT * FROM settings WHERE member=?", member)!;
  }
  return s;
}
