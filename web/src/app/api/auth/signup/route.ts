import { NextRequest } from "next/server";
import { createMember, createSession, profileOf, redeemInvite, setSessionCookie } from "@/server/auth";
import { bad, json } from "@/server/http";

export async function POST(req: NextRequest) {
  const b = await req.json().catch(() => ({}));
  const invite = String(b.invite ?? "").trim();
  // 보호자는 초대 코드로 들어온다. 자기 집 주소도 허브도 필요 없다.
  const need = invite ? (["name", "phone", "password"] as const) : (["name", "phone", "password", "addr"] as const);
  for (const k of need) if (!b[k] || String(b[k]).trim().length === 0) {
    return bad(invite ? "이름 · 휴대폰 번호 · 비밀번호를 넣어 주세요." : "이름 · 휴대폰 번호 · 비밀번호 · 주소는 반드시 넣어야 합니다.");
  }
  if (String(b.password).length < 6) return bad("비밀번호는 6자 이상으로 정해 주세요.");
  try {
    const m = createMember({
      phone: String(b.phone), password: String(b.password), name: String(b.name),
      birth: String(b.birth ?? ""), gender: String(b.gender ?? ""), zip: String(b.zip ?? ""),
      addr: String(b.addr ?? ""), addr_detail: String(b.addr_detail ?? ""), health: String(b.health ?? ""),
      home_name: String(b.home_name ?? ""),
      noHub: !!invite,
    });
    if (invite) {
      const r = redeemInvite(invite, m.id);
      if (!r.ok) return bad(r.error);
    }
    await setSessionCookie(createSession(m.id, req.headers.get("user-agent") ?? ""));
    return json({ ok: true, profile: profileOf(m) });
  } catch (e) {
    return bad(e instanceof Error ? e.message : "가입에 실패했습니다.");
  }
}
