// 기록 내보내기. 보호자가 병원에 들고 갈 수 있게 CSV 로 준다.
import { all } from "@/server/db";
import { bad, requireView } from "@/server/http";

const esc = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;
const stamp = (t: number) => {
  const d = new Date(t * 1000); const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
};

export async function GET() {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  const id = v.target.id;
  const lines = ["구분,시각,내용,상태"];
  for (const r of all<{ t: number; status: string }>("SELECT t,status FROM status_log WHERE member=? ORDER BY t DESC LIMIT 2000", id)) {
    lines.push(["상태", esc(stamp(r.t)), esc(r.status), ""].join(","));
  }
  for (const a of all<{ t: number; kind: string; message: string; status: string }>(
    "SELECT t,kind,message,status FROM alerts WHERE member=? ORDER BY t DESC LIMIT 500", id)) {
    lines.push(["경보", esc(stamp(a.t)), esc(`${a.kind} ${a.message}`), esc(a.status)].join(","));
  }
  for (const c of all<{ t: number; status: string; answer: string }>(
    "SELECT t,status,answer FROM checkins WHERE member=? ORDER BY t DESC LIMIT 500", id)) {
    lines.push(["안부", esc(stamp(c.t)), esc(c.answer), esc(c.status)].join(","));
  }
  return new Response("﻿" + lines.join("\n"), {
    headers: {
      "Content-Type": "text/csv; charset=utf-8",
      "Content-Disposition": `attachment; filename="groundingsense.csv"`,
    },
  });
}
