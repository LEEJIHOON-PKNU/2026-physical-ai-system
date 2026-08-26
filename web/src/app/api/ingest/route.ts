// 허브 -> 클라우드. 허브는 집 공유기를 통해 이 주소로 5초마다 올린다.
// 폰이 같은 Wi-Fi 에 없어도 되고, 공유기에 포트를 열 필요도 없다.
import { NextRequest } from "next/server";
import { ingest } from "@/server/care";
import { bad, json } from "@/server/http";

export async function POST(req: NextRequest) {
  const b = await req.json().catch(() => ({}));
  const key = String(b.key ?? req.headers.get("x-hub-key") ?? "").trim();
  if (!key) return bad("허브 키가 없습니다.", 401);
  const r = await ingest({
    key,
    state: typeof b.state === "string" ? b.state : undefined,
    nodes_online: typeof b.nodes_online === "number" ? b.nodes_online : undefined,
    fw: typeof b.fw === "string" ? b.fw : undefined,
    still_s: typeof b.still_s === "number" ? b.still_s : undefined,
    event: b.event && typeof b.event.kind === "string" ? b.event : undefined,
  });
  if (!r.ok) return bad(r.error, 403);
  return json(r);
}

// 허브 펌웨어가 연결을 확인할 때 쓴다.
export async function GET() {
  return json({ ok: true, service: "groundingsense-ingest" });
}
