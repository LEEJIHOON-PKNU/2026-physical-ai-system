// 회원 가입 · 로그인 · 세션. 외부 인증 서비스 없이 표준 라이브러리만 쓴다.
import crypto from "node:crypto";
import { cookies } from "next/headers";
import { all, Guardian, Member, now, one, run, Settings, settingsFor, uid } from "./db";
import type { CareStatus } from "./care";

const COOKIE = "gs_session";
const SESSION_DAYS = 90;

export function hashPassword(pw: string): string {
  const salt = crypto.randomBytes(16);
  const key = crypto.scryptSync(pw, salt, 32, { N: 16384, r: 8, p: 1 });
  return `scrypt$${salt.toString("base64url")}$${key.toString("base64url")}`;
}

export function verifyPassword(pw: string, stored: string): boolean {
  const [scheme, saltB64, keyB64] = stored.split("$");
  if (scheme !== "scrypt" || !saltB64 || !keyB64) return false;
  const key = crypto.scryptSync(pw, Buffer.from(saltB64, "base64url"), 32, { N: 16384, r: 8, p: 1 });
  const want = Buffer.from(keyB64, "base64url");
  return key.length === want.length && crypto.timingSafeEqual(key, want);
}

/** 휴대폰 번호를 숫자만 남긴 표준형으로. 로그인 아이디이자 신고서에 실리는 연락처. */
export function normalizePhone(raw: string): string {
  return (raw || "").replace(/[^0-9]/g, "");
}
export function prettyPhone(raw: string): string {
  const d = normalizePhone(raw);
  if (d.length === 11) return `${d.slice(0, 3)}-${d.slice(3, 7)}-${d.slice(7)}`;
  if (d.length === 10) return `${d.slice(0, 3)}-${d.slice(3, 6)}-${d.slice(6)}`;
  return raw;
}

export function createSession(memberId: string, ua = ""): string {
  const token = crypto.randomBytes(32).toString("base64url");
  run("INSERT INTO auth_sessions(token,member,created,expires,ua) VALUES(?,?,?,?,?)",
      token, memberId, now(), now() + SESSION_DAYS * 86400, ua.slice(0, 200));
  return token;
}

export async function setSessionCookie(token: string) {
  (await cookies()).set(COOKIE, token, {
    httpOnly: true, sameSite: "lax", path: "/",
    secure: process.env.NODE_ENV === "production",
    maxAge: SESSION_DAYS * 86400,
  });
}

export async function clearSessionCookie() {
  const jar = await cookies();
  const token = jar.get(COOKIE)?.value;
  if (token) run("DELETE FROM auth_sessions WHERE token=?", token);
  jar.delete(COOKIE);
}

export async function currentMember(): Promise<Member | null> {
  const token = (await cookies()).get(COOKIE)?.value;
  if (!token) return null;
  // 데이터베이스를 열 수 없는 환경(쓰기 금지 파일시스템 등)에서도 소개 화면은 떠야 한다.
  try { return memberByToken(token); } catch { return null; }
}

export function memberByToken(token: string): Member | null {
  const s = one<{ member: string; expires: number }>("SELECT member,expires FROM auth_sessions WHERE token=?", token);
  if (!s) return null;
  if (s.expires < now()) { run("DELETE FROM auth_sessions WHERE token=?", token); return null; }
  return one<Member>("SELECT * FROM members WHERE id=?", s.member);
}

export type HubRow = { key: string; member: string; name: string; last_seen: number; status: CareStatus; since: number; online: number; nodes: number; fw: string };
export type Profile = { member: Member; guardians: Guardian[]; settings: Settings; hubs: HubRow[] };

/** 비밀번호 해시는 어떤 응답에도 실리면 안 된다. 여기서 한 번 걸러 낸다. */
export function publicMember(m: Member): Member {
  const { pw: _pw, ...safe } = m as Member & { pw?: string };
  void _pw;
  return safe as Member;
}

export function profileOf(m: Member): Profile {
  return {
    member: publicMember(m),
    guardians: all<Guardian>("SELECT * FROM guardians WHERE member=? ORDER BY created", m.id),
    settings: settingsFor(m.id),
    hubs: all<HubRow>("SELECT key,member,name,last_seen,status,since,online,nodes,fw FROM hubs WHERE member=? ORDER BY created", m.id),
  };
}

export function newHubKey(): string {
  // 사람이 옮겨 적을 수 있는 길이. 펌웨어 secrets.h 와 허브 설정 화면에 들어간다.
  return "hub_" + crypto.randomBytes(12).toString("base64url");
}

/** 회원 한 명 만들기. 허브 연결 키도 같이 발급한다(펌웨어에 넣는 값). */
export function createMember(input: {
  phone: string; password: string; name: string; birth?: string; gender?: string;
  zip?: string; addr: string; addr_detail?: string; health?: string; home_name?: string;
}): Member {
  const phone = normalizePhone(input.phone);
  if (one("SELECT id FROM members WHERE phone=?", phone)) throw new Error("이미 가입된 휴대폰 번호입니다.");
  const id = uid("m_");
  run(`INSERT INTO members(id,phone,pw,name,birth,gender,zip,addr,addr_detail,health,home_name,created)
       VALUES(?,?,?,?,?,?,?,?,?,?,?,?)`,
      id, phone, hashPassword(input.password), input.name.trim(), input.birth ?? "", input.gender ?? "",
      input.zip ?? "", input.addr.trim(), input.addr_detail ?? "", input.health ?? "",
      input.home_name || "우리 집", now());
  run("INSERT OR IGNORE INTO settings(member) VALUES(?)", id);
  run("INSERT INTO hubs(key,member,name,created,last_seen,status,since,online) VALUES(?,?,?,?,?,?,?,?)",
      newHubKey(), id, "우리 집 허브", now(), 0, "unknown", now(), 0);
  return one<Member>("SELECT * FROM members WHERE id=?", id)!;
}
