// 앱이 로그인 없이 상태만 읽는 곳.
//
// 폰이 집 Wi-Fi 안에 있어야만 되는 서비스는 서비스가 아니다. 허브가 공유기를 통해
// 여기로 올리고, 앱은 어디에 있든 이 주소를 읽는다.
//
// 나가는 것은 상태 세 가지와 마지막 확인 시각, 그리고 사건 몇 줄뿐이다.
// 이름도 주소도 나가지 않는다. 열쇠는 읽기 전용이라 이걸로는 아무것도 바꿀 수 없다.
import { NextRequest } from "next/server";
import { all, Alert, Member, now, one } from "@/server/db";
import { statusOf, statusTimeline, tick } from "@/server/care";
import { bad, json } from "@/server/http";

export async function GET(req: NextRequest) {
  const k = (new URL(req.url).searchParams.get("k") ?? "").trim();
  if (!k) return bad("연결 코드가 없습니다.", 400);

  const m = one<Member>("SELECT * FROM members WHERE view_key=? AND view_key<>''", k);
  if (!m) return bad("그런 연결 코드가 없습니다.", 404);

  await tick(m.id);
  const s = statusOf(m.id);

  // 가족이 보고 싶은 건 경보만이 아니다. 나가시고 들어오신 것도 소식이다.
  const line = statusTimeline(m.id, 24);
  const comings = line
    .map((p, i) => ({ p, prev: i > 0 ? line[i - 1].status : null }))
    .filter(({ p, prev }) => prev !== null && p.status !== prev && (p.status === "away" || p.status === "active"))
    .map(({ p }) => ({
      id: `s_${Math.round(p.t)}`, t: p.t,
      kind: p.status === "away" ? "went_out" : "came_home",
      severity: "info", status: "resolved",
      message: p.status === "away" ? "집을 비우셨어요" : "집에 들어오셨어요",
    }));

  const alerts = all<Alert>(
    "SELECT id,t,kind,severity,status,message FROM alerts WHERE member=? AND status<>'false' ORDER BY t DESC LIMIT 20", m.id
  ).map((a) => ({ id: a.id, t: a.t, kind: a.kind, severity: a.severity, status: a.status, message: a.message }));

  return json({
    home: m.home_name || "우리 집",
    status: s.status,                 // active | away | fall_risk | unknown
    since: s.since,
    updated: s.updated,
    online: s.online,
    nodes: s.hubs.reduce((n, h) => Math.max(n, h.nodes), 0),
    events: [...alerts, ...comings].sort((a, b) => b.t - a.t).slice(0, 20),
    timeline: line,
    t: now(),
  });
}
