// 허브 연결 키 관리. 이 키를 펌웨어(secrets.h) 나 허브 설정 화면에 넣으면
// 허브가 공유기를 통해 클라우드로 상태를 올리기 시작한다.
import { NextRequest } from "next/server";
import { newHubKey, profileOf } from "@/server/auth";
import { all, now, run, uid } from "@/server/db";
import { bad, json, readOnly, requireView } from "@/server/http";

export async function GET() {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  if (v.role !== "owner") return readOnly();
  const m = v.target;
  const hubs = all<{ key: string; name: string; last_seen: number; status: string; nodes: number; fw: string }>(
    "SELECT key,name,last_seen,status,nodes,fw FROM hubs WHERE member=? ORDER BY created", m.id);
  const base = process.env.GS_PUBLIC_URL || "";
  return json({ hubs, ingest_url: `${base}/api/ingest` });
}

export async function POST(req: NextRequest) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  if (v.role !== "owner") return readOnly();
  const m = v.target;
  const b = await req.json().catch(() => ({}));
  if (b.action === "new") {
    const key = newHubKey();
    run("INSERT INTO hubs(key,member,name,created,last_seen,status,since,online) VALUES(?,?,?,?,0,'unknown',?,0)",
        key, m.id, String(b.name ?? "허브").trim() || "허브", now(), now());
    return json({ ok: true, key, profile: profileOf(m) });
  }
  if (b.action === "rotate" && typeof b.key === "string") {
    const key = newHubKey();
    run("UPDATE hubs SET key=?, last_seen=0, online=0 WHERE key=? AND member=?", key, b.key, m.id);
    return json({ ok: true, key, profile: profileOf(m) });
  }
  if (b.action === "rename" && typeof b.key === "string") {
    run("UPDATE hubs SET name=? WHERE key=? AND member=?", String(b.name ?? "").trim() || "허브", b.key, m.id);
    return json({ ok: true, profile: profileOf(m) });
  }
  if (b.action === "delete" && typeof b.key === "string") {
    run("DELETE FROM hubs WHERE key=? AND member=?", b.key, m.id);
    return json({ ok: true, profile: profileOf(m) });
  }
  void uid;
  return bad("알 수 없는 요청입니다.");
}
