// 경보 억제 시간. "오늘 오후엔 손님이 오심" 같은 상황을 사람이 미리 알려 준다.
// 낙상은 억제하지 않는다.
import { NextRequest } from "next/server";
import { suppress } from "@/server/care";
import { run, settingsFor } from "@/server/db";
import { bad, json, requireView } from "@/server/http";

export async function POST(req: NextRequest) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const b = await req.json().catch(() => ({}));
  const minutes = Math.max(0, Math.min(1440, Number(b.minutes ?? 0)));
  if (!minutes) {
    run("UPDATE settings SET suppress_until=0, suppress_reason='' WHERE member=?", v.target.id);
  } else {
    suppress(v.target.id, minutes, String(b.reason ?? "잠시 꺼 둠"));
  }
  return json({ ok: true, settings: settingsFor(v.target.id) });
}
