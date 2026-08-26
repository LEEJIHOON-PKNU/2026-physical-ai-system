// 저장된 내 데이터 전부 보기. 카메라를 안 쓴다고 말하는 제품이라면
// 무엇을 가지고 있는지도 숨기지 않아야 한다.
import { all } from "@/server/db";
import { bad, json, requireView } from "@/server/http";
import { profileOf } from "@/server/auth";

export async function GET() {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const id = v.target.id;
  const count = (t: string) => all(`SELECT 1 FROM ${t} WHERE member=?`, id).length;
  return json({
    profile: profileOf(v.target),
    counts: {
      상태기록: count("status_log"),
      경보: count("alerts"),
      신고서: count("reports"),
      안부확인: count("checkins"),
      약: count("meds"),
      위치판정: count("presence"),
      알림구독: count("subs"),
    },
    notes: [
      "카메라와 마이크는 쓰지 않습니다.",
      "남기는 상태는 활동 중 · 부재 중 · 낙상 위험 세 가지뿐입니다.",
      "폰 위치는 좌표를 저장하지 않고 집까지의 거리와 안팎만 남깁니다.",
      "무엇을 하고 있었는지(걷기 · 앉기 · 눕기 · 호흡수)는 저장하지 않습니다.",
    ],
    presence_sample: all("SELECT t,role,zone,dist_m FROM presence WHERE member=? ORDER BY t DESC LIMIT 20", id),
  });
}
