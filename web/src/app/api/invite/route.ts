// 보호자 초대. 여섯 자리 코드를 불러 주면 보호자가 자기 폰에서 넣는다.
import { NextRequest } from "next/server";
import { createInvite, invitesOf, redeemInvite, unlink } from "@/server/auth";
import { bad, json, readOnly, requireMember, requireView } from "@/server/http";

export async function GET() {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  return json({ invites: v.role === "owner" ? invitesOf(v.target.id) : [] });
}

export async function POST(req: NextRequest) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const b = await req.json().catch(() => ({}));

  // 코드를 넣는 쪽. 누구나 할 수 있다.
  if (typeof b.code === "string" && b.code.trim()) {
    const r = redeemInvite(b.code, v.me.id);
    if (!r.ok) return bad(r.error);
    return json({ ok: true, target: r.target });
  }

  // 코드를 만드는 쪽. 대상자 본인만.
  if (v.role !== "owner") return readOnly();
  return json({ ok: true, invite: createInvite(v.target.id, String(b.name ?? "")) });
}

export async function DELETE(req: NextRequest) {
  const m = await requireMember();
  if (!m) return bad("로그인이 필요합니다.", 401);
  const target = new URL(req.url).searchParams.get("target") ?? "";
  unlink(m.id, target);
  return json({ ok: true });
}
