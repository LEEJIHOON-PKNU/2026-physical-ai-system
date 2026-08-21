"use client";
import { useEffect, useState } from "react";
import { api, TimelineBucket } from "@/lib/hub";

export function Timeline({ minutes = 60, step = 60 }: { minutes?: number; step?: number }) {
  const [rows, setRows] = useState<TimelineBucket[]>([]);
  useEffect(() => {
    let alive = true;
    const tick = async () => { try { const d = await api<TimelineBucket[]>(`/api/timeline?minutes=${minutes}&step_s=${step}`); if (alive) setRows(d); } catch { /* */ } };
    void tick(); const id = setInterval(tick, 5000);
    return () => { alive = false; clearInterval(id); };
  }, [minutes, step]);
  return (
    <div className="rounded-xl border border-slate-700 bg-slate-900 p-3">
      <h3 className="text-sm font-semibold">활동 타임라인 <span className="text-slate-500">최근 {minutes}분 · {step}s 버킷</span></h3>
      <div className="mt-2 flex h-24 items-end gap-[2px]">
        {rows.length === 0 && <p className="text-xs text-slate-500">데이터 없음</p>}
        {rows.map((b) => (
          <div key={b.t} className="flex h-full flex-1 flex-col-reverse overflow-hidden rounded-sm bg-slate-800" title={`${b.iso}  이동 ${Math.round(b.moving * 100)}% · 정지 ${Math.round(b.present_still * 100)}% · 부재 ${Math.round(b.absent * 100)}%`}>
            <div className="bg-emerald-500" style={{ height: `${b.moving * 100}%` }} />
            <div className="bg-sky-500" style={{ height: `${b.present_still * 100}%` }} />
            <div className="bg-red-500" style={{ height: `${b.fall_suspect * 100}%` }} />
          </div>
        ))}
      </div>
      <div className="mt-1 flex justify-between text-[10px] text-slate-500"><span>{rows[0]?.iso ?? ""}</span><span className="space-x-2"><i className="inline-block h-2 w-2 bg-emerald-500" /> 이동 <i className="inline-block h-2 w-2 bg-sky-500" /> 정지 <i className="inline-block h-2 w-2 bg-red-500" /> 낙상의심</span><span>{rows.at(-1)?.iso ?? ""}</span></div>
    </div>
  );
}
