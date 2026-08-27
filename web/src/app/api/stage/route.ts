// 발표 화면에 띄울 "지금 방 안" 을 넘기는 곳.
//
// 아이패드가 /stage 를 열어 카메라를 켜면 이 곳으로 사진 한 장씩 올린다.
// 발표를 띄운 노트북(윈도우여도 된다)은 여기서 그 사진을 계속 받아 간다.
// 노트북에 카메라를 꽂거나 미러링을 걸 필요가 없다.
//
// 서버 한 대가 계속 떠 있는 곳에서 가장 잘 돈다. 서버가 여러 대로 흩어지는
// 배포에서는 올린 쪽과 받는 쪽이 다른 대에 붙어 사진이 끊길 수 있다.
import { NextRequest } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

type Frame = { data: string; t: number };
const g = globalThis as unknown as { __gsStage?: Map<string, Frame> };
const frames = (g.__gsStage ??= new Map<string, Frame>());

const KEEP_MS = 15_000;      // 이만큼 지난 사진은 없는 것으로 본다
const MAX_CHARS = 900_000;   // 한 장이 이보다 크면 받지 않는다

export async function POST(req: NextRequest) {
  let body: { room?: string; data?: string };
  try { body = await req.json(); } catch { return Response.json({ error: "형식이 아닙니다." }, { status: 400 }); }

  const room = (body.room ?? "").trim().slice(0, 40) || "demo";
  const data = body.data ?? "";
  if (!data.startsWith("data:image/")) return Response.json({ error: "사진이 아닙니다." }, { status: 400 });
  if (data.length > MAX_CHARS) return Response.json({ error: "사진이 너무 큽니다." }, { status: 413 });

  frames.set(room, { data, t: Date.now() });
  return Response.json({ ok: true });
}

export async function GET(req: NextRequest) {
  const room = (new URL(req.url).searchParams.get("room") ?? "demo").trim().slice(0, 40) || "demo";
  const f = frames.get(room);
  const live = !!f && Date.now() - f.t < KEEP_MS;
  return Response.json(
    { data: live ? f!.data : null, t: f?.t ?? 0, live },
    {
      headers: {
        "cache-control": "no-store",
        // 발표를 내 노트북(http)에서 띄우고 사진은 공개 주소로 올 때가 있다.
        // 읽기만 하는 값이라 어디서든 받아 갈 수 있게 열어 둔다.
        "access-control-allow-origin": "*",
      },
    },
  );
}
