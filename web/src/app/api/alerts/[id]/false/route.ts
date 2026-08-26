// "이건 아니에요". 잘못 울린 경보를 사람이 되돌린다.
// 되돌린 기록은 숨기지 않고 화면에 남긴다.
import { NextRequest } from "next/server";
import { markFalse } from "@/server/care";
import { bad, json, requireView } from "@/server/http";

export async function POST(req: NextRequest, ctx: { params: Promise<{ id: string }> }) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const { id } = await ctx.params;
  void req;
  const a = markFalse(v.target.id, id, v.me.name);
  if (!a) return bad("알림을 찾을 수 없습니다.", 404);
  return json({ ok: true, alert: a });
}
