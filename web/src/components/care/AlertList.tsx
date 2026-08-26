"use client";
import Link from "next/link";
import { useState } from "react";
import { Alert, ALERT_KO, fmtDate } from "@/lib/care";
import { useCare } from "@/lib/careContext";

const STATUS: Record<string, { text: string; skin: string }> = {
  pending:  { text: "확인 대기", skin: "bg-red-100 text-red-700" },
  ack:      { text: "확인함", skin: "bg-emerald-100 text-emerald-800" },
  resolved: { text: "정상 복귀", skin: "bg-slate-200 text-slate-700" },
  reported: { text: "신고 완료", skin: "bg-red-600 text-white" },
  false:    { text: "잘못 울림", skin: "bg-amber-100 text-amber-800" },
};

export function AlertList({ alerts, limit }: { alerts: Alert[]; limit?: number }) {
  const { markFalse } = useCare();
  const [busy, setBusy] = useState("");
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
          const canUndo = a.status !== "false" && a.status !== "reported";
          return (
            <li key={a.id} className="flex items-start gap-3 py-3">
              <span className={`mt-0.5 shrink-0 rounded-full px-2.5 py-1 text-[13px] font-bold ${s.skin}`}>{s.text}</span>
              <div className="min-w-0 flex-1">
                <p className="text-[16px] font-semibold">{ALERT_KO[a.kind] ?? a.kind}</p>
                <p className="text-[14.5px] leading-snug text-slate-600">{a.message}</p>
                <p className="mt-0.5 text-[13px] text-slate-400">
                  {fmtDate(a.t)}{a.ack_by ? ` · ${a.ack_by}` : ""}
                </p>
                {canUndo && (
                  <button
                    onClick={async () => { setBusy(a.id); try { await markFalse(a.id); } finally { setBusy(""); } }}
                    disabled={busy === a.id}
                    className="mt-1.5 rounded-lg bg-slate-100 px-2.5 py-1 text-[13.5px] font-semibold text-slate-600 disabled:opacity-60">
                    {busy === a.id ? "…" : "이건 아니에요"}
                  </button>
                )}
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
