import { NextRequest } from "next/server";
import { dropSubscription, saveSubscription } from "@/server/push";
import { bad, json, requireMember } from "@/server/http";

export async function POST(req: NextRequest) {
  const m = await requireMember();
  if (!m) return bad("로그인이 필요합니다.", 401);
  const b = await req.json().catch(() => ({}));
  if (!b?.endpoint || !b?.keys?.p256dh || !b?.keys?.auth) return bad("구독 정보가 올바르지 않습니다.");
  saveSubscription(m.id, b, req.headers.get("user-agent") ?? "");
  return json({ ok: true });
}

export async function DELETE(req: NextRequest) {
  const m = await requireMember();
  if (!m) return bad("로그인이 필요합니다.", 401);
  const b = await req.json().catch(() => ({}));
  if (typeof b.endpoint === "string") dropSubscription(b.endpoint);
  return json({ ok: true });
}
