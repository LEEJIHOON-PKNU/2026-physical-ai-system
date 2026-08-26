import { NextRequest } from "next/server";
import { deleteMember, profileOf } from "@/server/auth";
import { one, Member, run } from "@/server/db";
import { bad, fieldsOf, json, readOnly, requireMember, requireView } from "@/server/http";
import { clearSessionCookie } from "@/server/auth";

const EDITABLE = ["name", "birth", "gender", "zip", "addr", "addr_detail", "health", "home_name"];
// 집 좌표. 경계 모드가 "집에서 얼마나 떨어져 있는가"를 재는 기준점이다.
const NUMERIC: Record<string, [number, number]> = {
  home_lat: [-90, 90], home_lon: [-180, 180], home_radius_m: [30, 2000],
};

export async function PUT(req: NextRequest) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  if (v.role !== "owner") return readOnly();
  const m = v.target;
  const body = await req.json().catch(() => ({}));
  const f = fieldsOf(body, EDITABLE);
  const keys = Object.keys(f);
  const sets = keys.map((k) => `${k}=?`);
  const args: unknown[] = keys.map((k) => f[k]);
  for (const [k, [lo, hi]] of Object.entries(NUMERIC)) {
    const v = Number((body as Record<string, unknown>)[k]);
    if (!Number.isFinite(v) || v < lo || v > hi) continue;
    sets.push(`${k}=?`); args.push(v);
  }
  if (!sets.length) return bad("바뀐 내용이 없습니다.");
  if ("name" in f && !f.name) return bad("이름은 비워 둘 수 없습니다.");
  run(`UPDATE members SET ${sets.join(",")} WHERE id=?`, ...args, m.id);
  return json({ ok: true, profile: profileOf(one<Member>("SELECT * FROM members WHERE id=?", m.id)!) });
}

// 계정과 딸린 기록을 전부 지운다. 되돌릴 수 없다.
export async function DELETE(req: NextRequest) {
  const m = await requireMember();
  if (!m) return bad("로그인이 필요합니다.", 401);
  const b = await req.json().catch(() => ({}));
  if (String(b.confirm ?? "") !== m.name) return bad("확인을 위해 이름을 그대로 입력해 주세요.");
  deleteMember(m.id);
  await clearSessionCookie();
  return json({ ok: true });
}
