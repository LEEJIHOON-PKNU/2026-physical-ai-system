import { one, Report } from "@/server/db";
import { bad, json, requireMember } from "@/server/http";

export async function GET(_req: Request, ctx: { params: Promise<{ id: string }> }) {
  const m = await requireMember();
  if (!m) return bad("로그인이 필요합니다.", 401);
  const { id } = await ctx.params;
  const r = one<Report>("SELECT * FROM reports WHERE id=? AND member=?", id, m.id);
  if (!r) return bad("신고 기록을 찾을 수 없습니다.", 404);
  return json({ report: r });
}
