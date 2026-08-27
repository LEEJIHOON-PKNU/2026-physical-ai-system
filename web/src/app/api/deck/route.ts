// 발표 위치를 한 곳에 둔다. 대본을 넘기면 발표 화면도 같이 넘어간다.
//
//   GET   지금 위치 { started, slide, step, seq }
//   POST  위치를 바꾼다. seq 가 하나 올라간다.
//
// 대본과 발표 화면이 서로 다른 기기에 있어도 되게 서버를 거친다.
// 서버 한 대가 계속 떠 있는 곳(터널·자체 호스팅)에서만 제대로 돈다.
import { NextRequest } from "next/server";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

type Where = { started: boolean; slide: number; step: number; seq: number; t: number };
const g = globalThis as unknown as { __gsDeck?: Where };
const at = (g.__gsDeck ??= { started: false, slide: 0, step: 0, seq: 0, t: Date.now() });

export async function GET() {
  return Response.json(at, { headers: { "cache-control": "no-store" } });
}

export async function POST(req: NextRequest) {
  let body: { started?: boolean; slide?: number; step?: number };
  try { body = await req.json(); } catch { return Response.json({ error: "형식이 아닙니다." }, { status: 400 }); }

  const n = (v: unknown, max: number) => Math.max(0, Math.min(max, Math.round(Number(v) || 0)));
  at.started = body.started ?? true;
  at.slide = n(body.slide, 99);
  at.step = n(body.step, 20);
  at.seq += 1;
  at.t = Date.now();
  return Response.json(at, { headers: { "cache-control": "no-store" } });
}
