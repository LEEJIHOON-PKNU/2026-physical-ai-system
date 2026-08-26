import { NextRequest } from "next/server";
import { profileOf } from "@/server/auth";
import { one, Member, run } from "@/server/db";
import { bad, fieldsOf, json, requireMember } from "@/server/http";

const EDITABLE = ["name", "birth", "gender", "zip", "addr", "addr_detail", "health", "home_name"];

export async function PUT(req: NextRequest) {
  const m = await requireMember();
  if (!m) return bad("로그인이 필요합니다.", 401);
  const f = fieldsOf(await req.json().catch(() => ({})), EDITABLE);
  const keys = Object.keys(f);
  if (!keys.length) return bad("바뀐 내용이 없습니다.");
  if ("name" in f && !f.name) return bad("이름은 비워 둘 수 없습니다.");
  run(`UPDATE members SET ${keys.map((k) => `${k}=?`).join(",")} WHERE id=?`, ...keys.map((k) => f[k]), m.id);
  return json({ ok: true, profile: profileOf(one<Member>("SELECT * FROM members WHERE id=?", m.id)!) });
}
