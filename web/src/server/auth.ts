// 회원 가입 · 로그인 · 세션. 외부 인증 서비스 없이 표준 라이브러리만 쓴다.
import crypto from "node:crypto";
import { cookies, headers } from "next/headers";
import { all, Guardian, Invite, Link, Member, now, one, run, Settings, settingsFor, uid } from "./db";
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

/**
 * 세션 쿠키. secure 를 켜면 https 로만 나가는데, 같은 Wi-Fi 의 노트북을
 * http://<IP>:3000 으로 여는 시연에서는 그러면 로그인이 아예 안 걸린다.
 * NODE_ENV 가 아니라 실제로 들어온 요청이 https 였는지로 정한다.
 */
export async function setSessionCookie(token: string) {
  let https = false;
  try {
    const h = await headers();
    https = (h.get("x-forwarded-proto") ?? "").split(",")[0].trim() === "https";
  } catch { /* 헤더를 못 읽는 자리 */ }
  (await cookies()).set(COOKIE, token, {
    httpOnly: true, sameSite: "lax", path: "/",
    secure: https,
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

// ------------------------------------------------------------------ 보호자 연결
// 보호자도 자기 번호로 로그인한다. 초대 코드를 넣으면 links 에 한 줄이 생기고,
// 그때부터 대상자의 화면을 읽기 전용으로 본다. 자기 허브가 없는 계정이 보호자다.

export type ViewRole = "owner" | "guardian";
export type ViewContext = { me: Member; target: Member; role: ViewRole; links: Link[] };

export function linksOf(viewer: string): Link[] {
  return all<Link>("SELECT * FROM links WHERE viewer=? ORDER BY created", viewer);
}

export function guardiansViewing(target: string): { member: Member; link: Link }[] {
  const rows = all<Link>("SELECT * FROM links WHERE target=? ORDER BY created", target);
  const out: { member: Member; link: Link }[] = [];
  for (const l of rows) {
    const m = one<Member>("SELECT * FROM members WHERE id=?", l.viewer);
    if (m) out.push({ member: publicMember(m), link: l });
  }
  return out;
}

/** 지금 이 사람이 볼 화면의 주인. 자기 허브가 없고 연결이 있으면 보호자로 본다. */
export function viewOf(m: Member): ViewContext {
  const links = linksOf(m.id);
  const ownHub = one("SELECT key FROM hubs WHERE member=?", m.id);
  if (!ownHub && links.length) {
    const t = one<Member>("SELECT * FROM members WHERE id=?", links[0].target);
    if (t) return { me: m, target: t, role: "guardian", links };
  }
  return { me: m, target: m, role: "owner", links };
}

/** 여섯 자리 초대 코드. 사람이 불러 주고 받아 적을 수 있어야 한다. */
export function createInvite(target: string, name = ""): Invite {
  run("DELETE FROM invites WHERE target=? AND used_by IS NULL AND expires < ?", target, now());
  let code = "";
  for (let i = 0; i < 20; i++) {
    const c = String(crypto.randomInt(0, 1000000)).padStart(6, "0");
    if (!one("SELECT code FROM invites WHERE code=?", c)) { code = c; break; }
  }
  if (!code) throw new Error("코드를 만들지 못했습니다. 잠시 뒤 다시 시도해 주세요.");
  run("INSERT INTO invites(code,target,name,created,expires) VALUES(?,?,?,?,?)",
      code, target, name.trim().slice(0, 20), now(), now() + 7 * 86400);
  return one<Invite>("SELECT * FROM invites WHERE code=?", code)!;
}

export function invitesOf(target: string): Invite[] {
  return all<Invite>("SELECT * FROM invites WHERE target=? ORDER BY created DESC LIMIT 10", target);
}

/** 초대 코드 쓰기. 이미 연결되어 있으면 조용히 성공으로 본다. */
export function redeemInvite(code: string, viewer: string): { ok: true; target: string } | { ok: false; error: string } {
  const inv = one<Invite>("SELECT * FROM invites WHERE code=?", (code || "").replace(/[^0-9]/g, ""));
  if (!inv) return { ok: false, error: "그런 초대 코드가 없습니다." };
  if (inv.expires < now()) return { ok: false, error: "기한이 지난 초대 코드입니다." };
  if (inv.target === viewer) return { ok: false, error: "자기 자신은 연결할 수 없습니다." };
  if (inv.used_by && inv.used_by !== viewer) return { ok: false, error: "이미 사용된 초대 코드입니다." };
  run("INSERT OR IGNORE INTO links(id,viewer,target,role,created) VALUES(?,?,?,'guardian',?)",
      uid("l_"), viewer, inv.target, now());
  run("UPDATE invites SET used_by=?, used_t=? WHERE code=?", viewer, now(), inv.code);
  return { ok: true, target: inv.target };
}

export function unlink(viewer: string, target: string) {
  run("DELETE FROM links WHERE viewer=? AND target=?", viewer, target);
}

/** 회원과 딸린 모든 것을 지운다. 되돌릴 수 없다. */
export function deleteMember(id: string) {
  for (const t of ["guardians", "status_log", "alerts", "reports", "subs", "checkins", "meds", "med_log", "presence"]) {
    run(`DELETE FROM ${t} WHERE member=?`, id);
  }
  run("DELETE FROM hubs WHERE member=?", id);
  run("DELETE FROM settings WHERE member=?", id);
  run("DELETE FROM auth_sessions WHERE member=?", id);
  run("DELETE FROM links WHERE viewer=? OR target=?", id, id);
  run("DELETE FROM invites WHERE target=? OR used_by=?", id, id);
  run("DELETE FROM members WHERE id=?", id);
}

export function newHubKey(): string {
  // 사람이 옮겨 적을 수 있는 길이. 펌웨어 secrets.h 와 허브 설정 화면에 들어간다.
  return "hub_" + crypto.randomBytes(12).toString("base64url");
}

/** 회원 한 명 만들기. 허브 연결 키도 같이 발급한다(펌웨어에 넣는 값). */
export function createMember(input: {
  phone: string; password: string; name: string; birth?: string; gender?: string;
  zip?: string; addr: string; addr_detail?: string; health?: string; home_name?: string;
  noHub?: boolean;          // 보호자 계정은 자기 허브를 갖지 않는다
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
  if (!input.noHub) {
    run("INSERT INTO hubs(key,member,name,created,last_seen,status,since,online) VALUES(?,?,?,?,?,?,?,?)",
        newHubKey(), id, "우리 집 허브", now(), 0, "unknown", now(), 0);
  }
  return one<Member>("SELECT * FROM members WHERE id=?", id)!;
}
