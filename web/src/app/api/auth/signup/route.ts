import { NextRequest } from "next/server";
import { createMember, createSession, profileOf, setSessionCookie } from "@/server/auth";
import { bad, json } from "@/server/http";

export async function POST(req: NextRequest) {
  const b = await req.json().catch(() => ({}));
  const need = ["name", "phone", "password", "addr"] as const;
  for (const k of need) if (!b[k] || String(b[k]).trim().length === 0) return bad("이름 · 휴대폰 번호 · 비밀번호 · 주소는 반드시 넣어야 합니다.");
  if (String(b.password).length < 6) return bad("비밀번호는 6자 이상으로 정해 주세요.");
  try {
    const m = createMember({
      phone: String(b.phone), password: String(b.password), name: String(b.name),
      birth: String(b.birth ?? ""), gender: String(b.gender ?? ""), zip: String(b.zip ?? ""),
      addr: String(b.addr), addr_detail: String(b.addr_detail ?? ""), health: String(b.health ?? ""),
      home_name: String(b.home_name ?? ""),
    });
    await setSessionCookie(createSession(m.id, req.headers.get("user-agent") ?? ""));
    return json({ ok: true, profile: profileOf(m) });
  } catch (e) {
    return bad(e instanceof Error ? e.message : "가입에 실패했습니다.");
  }
}
