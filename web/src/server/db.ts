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
};
export type Guardian = { id: string; member: string; name: string; relation: string; phone: string; notify: number };
export type Sub = { id: string; member: string; endpoint: string; p256dh: string; auth: string; ua: string; created: number; fails: number };
export type Alert = {
  id: string; member: string; t: number; kind: string; severity: string; status: string;
  message: string; ack_t: number | null; ack_by: string | null; meta: string; report: string | null;
};
export type Report = { id: string; member: string; alert: string | null; t: number; mode: string; status: string; body: string; meta: string };
export type Settings = {
  member: string; auto_report_s: number; notify_site: number; notify_push: number;
  siren: number; quiet_from: string; quiet_to: string; ntfy: string;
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
CREATE TABLE IF NOT EXISTS kv (k TEXT PRIMARY KEY, v TEXT);
`;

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
