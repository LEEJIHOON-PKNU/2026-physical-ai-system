"use client";
// 오늘 하루 한 줄. 경보만 있는 앱은 무소식이 불안하다.
import { useCare } from "@/lib/careContext";
import { fmtMin } from "@/lib/care";

export function SummaryCard() {
  const { me } = useCare();
  const s = me?.summary;
  if (!s) return null;
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5">
      <h2 className="text-[18px] font-bold">오늘</h2>
      <div className="mt-3 grid grid-cols-3 gap-2">
        <Cell label="활동" value={fmtMin(s.active_min)} />
        <Cell label="외출" value={`${s.trips}회`} sub={s.away_min ? fmtMin(s.away_min) : ""} />
        <Cell label="밤 활동" value={s.night_min ? fmtMin(s.night_min) : "없음"} />
      </div>
      {(s.alerts > 0 || s.false_alarms > 0) && (
        <p className="mt-3 text-[14.5px] text-slate-600">
          오늘 알림 {s.alerts}건
          {s.false_alarms > 0 && <span className="text-amber-700"> · 그중 잘못 울린 것 {s.false_alarms}건</span>}
        </p>
      )}
    </section>
  );
}

function Cell({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="rounded-xl bg-slate-100 px-3 py-3 text-center">
      <p className="text-[13px] text-slate-500">{label}</p>
      <p className="text-[19px] font-bold">{value}</p>
      {sub && <p className="text-[12.5px] text-slate-500">{sub}</p>}
    </div>
  );
}
