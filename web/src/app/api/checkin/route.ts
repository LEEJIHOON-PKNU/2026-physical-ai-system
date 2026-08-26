// 안부 확인. 센서와 무관하게 도는 마지막 그물이다.
import { NextRequest } from "next/server";
import { answerCheckin, checkinTick, openCheckin, pushEveryone } from "@/server/care";
import { now, run, uid } from "@/server/db";
import { bad, json, requireView } from "@/server/http";

export async function GET() {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  await checkinTick(v.target.id);
  return json({ checkin: openCheckin(v.target.id) });
}

export async function POST(req: NextRequest) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const id = v.target.id;
  const b = await req.json().catch(() => ({}));

  // 보호자가 지금 바로 물어보기
  if (b.action === "ask") {
    const cid = uid("c_");
    const t = now();
    run("INSERT INTO checkins(id,member,t,due,status) VALUES(?,?,?,?,'pending')", cid, id, t, t + 30 * 60);
    await pushEveryone(id, {
      type: "status", title: "안부 확인",
      body: `${v.me.name} 님이 안부를 물었습니다. 괜찮으신가요?`,
      checkin: cid, url: `/?checkin=${cid}`, t,
    }, false, "self");
    return json({ ok: true, checkin: openCheckin(id) });
  }

  const c = answerCheckin(id, String(b.id ?? ""), String(b.answer ?? "괜찮습니다"));
  if (!c) return bad("확인할 안부가 없습니다.", 404);
  return json({ ok: true, checkin: c });
}
