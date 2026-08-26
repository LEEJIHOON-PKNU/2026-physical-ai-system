// 앱에 넣을 링크 하나. 이걸 붙여 넣으면 어디서든 상태가 보인다.
import { NextRequest } from "next/server";
import { headers } from "next/headers";
import crypto from "node:crypto";
import { one, Member, run } from "@/server/db";
import { bad, json, readOnly, requireView } from "@/server/http";

function ensureKey(m: Member): string {
  if (m.view_key) return m.view_key;
  const k = crypto.randomBytes(5).toString("base64url");   // 8자 안팎, 불러 주기 좋은 길이
  run("UPDATE members SET view_key=? WHERE id=?", k, m.id);
  return k;
}

/** 터널이나 프록시 뒤에서는 req.url 이 내부 주소다. 밖에서 보이는 주소를 만든다. */
async function publicBase(req: NextRequest): Promise<string> {
  if (process.env.GS_PUBLIC_URL) return process.env.GS_PUBLIC_URL.replace(/\/+$/, "");
  const h = await headers();
  const host = h.get("x-forwarded-host") || h.get("host");
  if (host) {
    const proto = (h.get("x-forwarded-proto") ?? "").split(",")[0].trim()
      || (host.includes("localhost") || /^\d/.test(host) ? "http" : "https");
    return `${proto}://${host}`;
  }
  return new URL(req.url).origin;
}

export async function GET(req: NextRequest) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const m = one<Member>("SELECT * FROM members WHERE id=?", v.target.id)!;
  const key = ensureKey(m);
  const base = await publicBase(req);
  return json({ code: key, url: `${base}/api/room?k=${key}`, base });
}

// 열쇠를 새로 만든다. 예전 링크는 그 자리에서 못 쓰게 된다.
export async function POST() {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  if (v.role !== "owner") return readOnly();
  const k = crypto.randomBytes(5).toString("base64url");
  run("UPDATE members SET view_key=? WHERE id=?", k, v.target.id);
  return json({ ok: true, code: k });
}
