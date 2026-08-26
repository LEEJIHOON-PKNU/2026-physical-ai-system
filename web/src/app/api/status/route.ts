// 대시보드와 앱이 2초마다 부르는 가벼운 엔드포인트.
import { acksOf, deadlines, openAlert, openCheckin, statusOf, tick } from "@/server/care";
import { bad, json, requireView } from "@/server/http";
import { now } from "@/server/db";
import { guardOf } from "@/server/geo";

export async function GET() {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const id = v.target.id;
  await tick(id);
  const s = statusOf(id);
  const a = openAlert(id);
  return json({
    status: s.status, since: s.since, updated: s.updated, online: s.online,
    hubs: s.hubs.map((h) => ({ key: h.key.slice(0, 8) + "\u2026", name: h.name, status: h.status, last_seen: h.last_seen, nodes: h.nodes, fw: h.fw })),
    alert: a ? {
      id: a.id, t: a.t, kind: a.kind, severity: a.severity, status: a.status, stage: a.stage,
      message: a.message, report: a.report,
      remain_s: Math.max(0, Math.round(deadlines(a).reportAt - now())),
      acks: acksOf(a.id),
    } : null,
    guard: guardOf(id),
    checkin: openCheckin(id),
    t: now(),
  });
}
