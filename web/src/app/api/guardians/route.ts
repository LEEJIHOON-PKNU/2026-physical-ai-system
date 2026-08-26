import { NextRequest } from "next/server";
import { normalizePhone, profileOf } from "@/server/auth";
import { now, run, uid } from "@/server/db";
import { bad, json, requireView } from "@/server/http";

export async function POST(req: NextRequest) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const m = v.target;
  const b = await req.json().catch(() => ({}));
  const phone = normalizePhone(String(b.phone ?? ""));
  if (!phone) return bad("보호자 연락처를 넣어 주세요.");
  run("INSERT INTO guardians(id,member,name,relation,phone,notify,created) VALUES(?,?,?,?,?,?,?)",
      uid("g_"), m.id, String(b.name ?? "보호자").trim(), String(b.relation ?? "").trim(), phone, b.notify === false ? 0 : 1, now());
  return json({ ok: true, profile: profileOf(m) });
}

export async function DELETE(req: NextRequest) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const m = v.target;
  const id = new URL(req.url).searchParams.get("id") ?? "";
  run("DELETE FROM guardians WHERE id=? AND member=?", id, m.id);
  return json({ ok: true, profile: profileOf(m) });
}
