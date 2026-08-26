import { bad, json, requireMember } from "@/server/http";
import { loadMe } from "@/server/view";

export async function GET() {
  const m = await requireMember();
  if (!m) return bad("로그인이 필요합니다.", 401);
  return json((await loadMe())!);
}
