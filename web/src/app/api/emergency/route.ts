// 긴급 신고 버튼. 회원 정보의 주소가 자동으로 실린다.
import { NextRequest } from "next/server";
import { buildReport, deliverReport, EMERGENCY_NUMBER } from "@/server/dispatch";
import { bad, json, requireView } from "@/server/http";
import { run } from "@/server/db";

export async function POST(req: NextRequest) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const m = v.target;
  if (!m.addr) return bad("주소가 등록되어 있지 않습니다. 회원 정보에서 주소를 먼저 넣어 주세요.", 428);
  const b = await req.json().catch(() => ({}));
  const rep = buildReport(m.id, {
    mode: "manual",
    alert: typeof b.alert === "string" ? b.alert : null,
    reason: typeof b.reason === "string" ? b.reason : undefined,
    note: typeof b.note === "string" ? b.note : undefined,
  });
  if (typeof b.alert === "string" && b.alert) run("UPDATE alerts SET status='reported', report=? WHERE id=? AND member=?", rep.id, b.alert, m.id);
  const sent = await deliverReport(rep);
  return json({ ok: true, report: sent, call: EMERGENCY_NUMBER });
}
