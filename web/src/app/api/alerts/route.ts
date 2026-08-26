import { all, Alert } from "@/server/db";
import { bad, json, requireView } from "@/server/http";

export async function GET() {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  return json({ alerts: all<Alert>("SELECT * FROM alerts WHERE member=? ORDER BY t DESC LIMIT 100", v.target.id) });
}
