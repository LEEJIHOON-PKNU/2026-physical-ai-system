// 대시보드와 앱이 2초마다 부르는 가벼운 엔드포인트. 상태 세 가지와 열린 경보만 준다.
import { openAlert, safeJson, statusOf, sweepDue, sweepOffline } from "@/server/care";
import { bad, json, requireMember } from "@/server/http";
import { now } from "@/server/db";

export async function GET() {
  const m = await requireMember();
  if (!m) return bad("로그인이 필요합니다.", 401);
  await sweepDue(m.id);
  await sweepOffline(m.id);
  const s = statusOf(m.id);
  const a = openAlert(m.id);
  const due = a ? (safeJson(a.meta).due as number | undefined) : undefined;
  return json({
    status: s.status, since: s.since, updated: s.updated, online: s.online,
    hubs: s.hubs.map((h) => ({ key: h.key.slice(0, 8) + "…", name: h.name, status: h.status, last_seen: h.last_seen, nodes: h.nodes, fw: h.fw })),
    alert: a ? { id: a.id, t: a.t, status: a.status, message: a.message, report: a.report, remain_s: due ? Math.max(0, Math.round(due - now())) : 0 } : null,
    t: now(),
  });
}
