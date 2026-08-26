import { NextRequest } from "next/server";
import { ackAlert, stampAlert } from "@/server/care";
import { bad, json, requireView } from "@/server/http";

export async function POST(req: NextRequest, ctx: { params: Promise<{ id: string }> }) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const { id } = await ctx.params;
  const by = (await req.json().catch(() => ({}))).by ?? (v.role === "owner" ? "본인" : v.me.name);
  const a = ackAlert(v.target.id, id, String(by));
  if (!a) return bad("알림을 찾을 수 없습니다.", 404);
  stampAlert(id, v.me.id, v.me.name, "괜찮다고 확인");
  return json({ ok: true, alert: a });
}
