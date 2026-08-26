"use client";
import Link from "next/link";
import { useCare } from "@/lib/careContext";
import { fmtDate } from "@/lib/care";
import { DayTimeline } from "./DayTimeline";
import { AlertList } from "./AlertList";

export function HistoryPanel() {
  const { me } = useCare();
  if (!me) return <p className="py-10 text-center text-slate-500">불러오는 중…</p>;

  return (
    <div className="space-y-4 py-4">
      <h1 className="px-1 text-[28px] font-black">기록</h1>

      <DayTimeline log={me.timeline} hours={24} />

      <AlertList alerts={me.alerts} />

      <section className="rounded-2xl border border-slate-200 bg-white p-5">
        <h2 className="text-[18px] font-bold">신고 기록</h2>
        {me.reports.length ? (
          <ul className="mt-3 divide-y divide-slate-100">
            {me.reports.map((r) => (
              <li key={r.id} className="flex items-center gap-3 py-3">
                <span className={`shrink-0 rounded-full px-2.5 py-1 text-[13px] font-bold ${r.mode === "auto" ? "bg-red-600 text-white" : "bg-slate-800 text-white"}`}>
                  {r.mode === "auto" ? "자동" : "직접"}
                </span>
                <div className="min-w-0 flex-1">
                  <p className="text-[15.5px] font-semibold">{fmtDate(r.t)}</p>
                  <p className="text-[13.5px] text-slate-500">{deliveryText(r.status)}</p>
                </div>
                <Link href={`/report/${r.id}`} className="shrink-0 text-[15px] font-semibold text-emerald-700">열기</Link>
              </li>
            ))}
          </ul>
        ) : <p className="mt-2 text-[15px] text-slate-500">신고한 적이 없습니다.</p>}
      </section>

      <p className="px-1 pb-2 text-center text-[13.5px] leading-relaxed text-slate-500">
        기록으로 남는 것은 세 가지 상태와 알림뿐입니다. 어떤 행동을 했는지는 저장하지 않습니다.
      </p>
    </div>
  );
}

function deliveryText(status: string): string {
  if (!status.startsWith("sent:")) return "신고서만 만들어 두었습니다";
  const ch = status.slice(5).split(",");
  const parts: string[] = [];
  for (const c of ch) {
    if (c.startsWith("push:")) parts.push(`기기 ${c.slice(5)}대에 알림`);
    else if (c === "ntfy") parts.push("ntfy 전송");
    else if (c === "webhook") parts.push("관제 서버 전송");
  }
  return parts.join(" · ") || "전송 완료";
}
