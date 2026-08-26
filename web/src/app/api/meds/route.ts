// 약 복용. 시각은 "08:00,20:00" 처럼 쉼표로 둔다.
import { NextRequest } from "next/server";
import { medsOf, medsToday, takeMed } from "@/server/care";
import { now, run, uid } from "@/server/db";
import { bad, json, requireView } from "@/server/http";

export async function GET() {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  return json({ meds: medsOf(v.target.id), today: medsToday(v.target.id) });
}

export async function POST(req: NextRequest) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const id = v.target.id;
  const b = await req.json().catch(() => ({}));

  if (b.action === "take") {
    takeMed(id, String(b.med ?? ""), String(b.slot ?? ""), b.taken !== false);
    return json({ ok: true, today: medsToday(id) });
  }
  const name = String(b.name ?? "").trim();
  if (!name) return bad("약 이름을 넣어 주세요.");
  const times = String(b.times ?? "").split(",").map((x) => x.trim())
    .filter((x) => /^\d{1,2}:\d{2}$/.test(x)).join(",");
  if (!times) return bad("시각을 08:00 처럼 넣어 주세요.");
  run("INSERT INTO meds(id,member,name,dose,times,active,created) VALUES(?,?,?,?,?,1,?)",
      uid("d_"), id, name.slice(0, 30), String(b.dose ?? "").slice(0, 20), times, now());
  return json({ ok: true, meds: medsOf(id), today: medsToday(id) });
}

export async function DELETE(req: NextRequest) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const id = new URL(req.url).searchParams.get("id") ?? "";
  run("UPDATE meds SET active=0 WHERE id=? AND member=?", id, v.target.id);
  return json({ ok: true, meds: medsOf(v.target.id), today: medsToday(v.target.id) });
}
