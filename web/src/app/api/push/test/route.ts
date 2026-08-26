import { pushNtfy, pushToMember } from "@/server/push";
import { settingsFor, now } from "@/server/db";
import { bad, json, requireMember } from "@/server/http";

export async function POST() {
  const m = await requireMember();
  if (!m) return bad("로그인이 필요합니다.", 401);
  const s = settingsFor(m.id);
  const r = await pushToMember(m.id, {
    type: "test",
    title: "경보 시험",
    body: "실제 낙상이 감지되면 이 자리에 같은 알림이 뜹니다. 화면이 꺼져 있어도 소리와 진동이 옵니다.",
    url: "/",
    siren: !!s.siren,
    t: now(),
  }, true);
  if (s.ntfy) await pushNtfy(s.ntfy, "경보 시험", "GroundingSense 경보 시험입니다.", true);
  if (!r.sent) return bad("등록된 기기가 없습니다. 알림 켜기를 먼저 눌러 주세요.", 409);
  return json({ ok: true, ...r });
}
