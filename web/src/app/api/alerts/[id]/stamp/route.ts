// "제가 확인했어요" 도장. 다른 보호자에게 보여 중복 출동을 막는다.
import { NextRequest } from "next/server";
import { acksOf, stampAlert } from "@/server/care";
import { bad, json, requireView } from "@/server/http";

export async function POST(req: NextRequest, ctx: { params: Promise<{ id: string }> }) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const { id } = await ctx.params;
  const b = await req.json().catch(() => ({}));
  return json({ ok: true, acks: stampAlert(id, v.me.id, v.me.name, String(b.note ?? "")) });
}

export async function GET(_req: NextRequest, ctx: { params: Promise<{ id: string }> }) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const { id } = await ctx.params;
  return json({ acks: acksOf(id) });
}
