import { NextRequest } from "next/server";
import { createSession, normalizePhone, profileOf, setSessionCookie, verifyPassword } from "@/server/auth";
import { one, Member } from "@/server/db";
import { bad, json } from "@/server/http";

export async function POST(req: NextRequest) {
  const b = await req.json().catch(() => ({}));
  const phone = normalizePhone(String(b.phone ?? ""));
  const m = one<Member & { pw: string }>("SELECT * FROM members WHERE phone=?", phone);
  if (!m || !verifyPassword(String(b.password ?? ""), m.pw)) return bad("휴대폰 번호 또는 비밀번호가 맞지 않습니다.", 401);
  await setSessionCookie(createSession(m.id, req.headers.get("user-agent") ?? ""));
  return json({ ok: true, profile: profileOf(m) });
}
