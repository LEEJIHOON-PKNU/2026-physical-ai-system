"use client";
import Link from "next/link";
import { Alert, fmtDate } from "@/lib/care";

const KIND: Record<string, string> = { fall: "낙상 위험", offline: "센서 끊김", test: "시험" };
const STATUS: Record<string, { text: string; skin: string }> = {
  pending:  { text: "확인 대기", skin: "bg-red-100 text-red-700" },
  ack:      { text: "본인 확인", skin: "bg-emerald-100 text-emerald-800" },
  resolved: { text: "정상 복귀", skin: "bg-slate-200 text-slate-700" },
  reported: { text: "신고 완료", skin: "bg-red-600 text-white" },
};

export function AlertList({ alerts, limit }: { alerts: Alert[]; limit?: number }) {
  const rows = limit ? alerts.slice(0, limit) : alerts;
  if (!rows.length) {
    return (
      <section className="rounded-2xl border border-slate-200 bg-white p-5">
        <h2 className="text-[18px] font-bold">알림 기록</h2>
        <p className="mt-2 text-[15px] text-slate-500">아직 알림이 없습니다. 지금까지 이상이 없었다는 뜻입니다.</p>
      </section>
    );
  }
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5">
      <div className="flex items-baseline justify-between">
        <h2 className="text-[18px] font-bold">알림 기록</h2>
        {limit && alerts.length > limit && <Link href="/history" className="text-[15px] font-semibold text-emerald-700">전체 보기</Link>}
      </div>
      <ul className="mt-3 divide-y divide-slate-100">
        {rows.map((a) => {
          const s = STATUS[a.status] ?? { text: a.status, skin: "bg-slate-200 text-slate-700" };
          return (
            <li key={a.id} className="flex items-start gap-3 py-3">
              <span className={`mt-0.5 shrink-0 rounded-full px-2.5 py-1 text-[13px] font-bold ${s.skin}`}>{s.text}</span>
              <div className="min-w-0 flex-1">
                <p className="text-[16px] font-semibold">{KIND[a.kind] ?? a.kind}</p>
                <p className="text-[14.5px] leading-snug text-slate-600">{a.message}</p>
                <p className="mt-0.5 text-[13px] text-slate-400">
                  {fmtDate(a.t)}{a.ack_by ? ` · ${a.ack_by}` : ""}
                </p>
              </div>
              {a.report && (
                <Link href={`/report/${a.report}`} className="shrink-0 self-center text-[14px] font-semibold text-emerald-700">
                  신고서
                </Link>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
