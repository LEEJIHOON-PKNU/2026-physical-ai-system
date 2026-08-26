import { NextRequest } from "next/server";
import { ackAlert } from "@/server/care";
import { bad, json, requireMember } from "@/server/http";

export async function POST(req: NextRequest, ctx: { params: Promise<{ id: string }> }) {
  const m = await requireMember();
  if (!m) return bad("로그인이 필요합니다.", 401);
  const { id } = await ctx.params;
  const by = (await req.json().catch(() => ({}))).by ?? "본인";
  const a = ackAlert(m.id, id, String(by));
  if (!a) return bad("알림을 찾을 수 없습니다.", 404);
  return json({ ok: true, alert: a });
}
