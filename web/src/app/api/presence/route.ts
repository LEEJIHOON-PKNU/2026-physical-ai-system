// 폰이 집 안인지 밖인지 알려 주는 곳. 좌표는 받아서 거리만 재고 버린다.
import { NextRequest } from "next/server";
import { guardOf, reportPresence, Role } from "@/server/geo";
import { bad, json, requireMember } from "@/server/http";
import { viewOf } from "@/server/auth";

export async function GET() {
  const m = await requireMember();
  if (!m) return bad("로그인이 필요합니다.", 401);
  const v = viewOf(m);
  return json(guardOf(v.target.id));
}

export async function POST(req: NextRequest) {
  const m = await requireMember();
  if (!m) return bad("로그인이 필요합니다.", 401);
  const v = viewOf(m);
  const b = await req.json().catch(() => ({}));
  const lat = Number(b.lat), lon = Number(b.lon);
  const acc = Number.isFinite(Number(b.acc)) ? Number(b.acc) : -1;
  if (!Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) {
    return bad("위치 값이 올바르지 않습니다.");
  }
  // 보호자 계정이 올린 위치는 언제나 보호자 자리에 들어간다. 본인 계정은 폰마다 고른다.
  const asked = b.role === "guardian" || b.role === "subject" ? (b.role as Role) : "subject";
  const role: Role = v.role === "guardian" ? "guardian" : asked;
  const device = String(b.device ?? "").slice(0, 40);
  return json(reportPresence(v.target.id, role, device, lat, lon, acc));
}
