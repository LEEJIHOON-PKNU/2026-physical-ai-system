"use client";
import { CareStatus } from "@/lib/care";

const BAR: Record<CareStatus, string> = {
  active: "bg-emerald-500", away: "bg-slate-300", fall_risk: "bg-red-500", unknown: "bg-amber-300",
};
const NAME: Record<CareStatus, string> = { active: "활동 중", away: "부재 중", fall_risk: "낙상 위험", unknown: "확인 불가" };

/** 하루 기록. 남는 것은 세 가지 색뿐이라 무엇을 했는지는 알 수 없다. */
export function DayTimeline({ log, hours = 24 }: { log: { t: number; status: CareStatus }[]; hours?: number }) {
  const end = Date.now() / 1000;
  const start = end - hours * 3600;
  const points = log.filter((p) => p.t >= start - 3600).sort((a, b) => a.t - b.t);
  const segs: { status: CareStatus; from: number; to: number }[] = [];
  for (let i = 0; i < points.length; i++) {
    const from = Math.max(start, points[i].t);
    const to = i + 1 < points.length ? points[i + 1].t : end;
    if (to > from) segs.push({ status: points[i].status, from, to });
  }
  if (!segs.length) segs.push({ status: "unknown", from: start, to: end });
  const span = end - start;
  const total: Record<string, number> = {};
  for (const s of segs) total[s.status] = (total[s.status] ?? 0) + (s.to - s.from);

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5">
      <h2 className="text-[18px] font-bold">최근 {hours}시간</h2>
      <div className="mt-3 flex h-7 w-full overflow-hidden rounded-full bg-slate-100">
        {segs.map((s, i) => (
          <div key={i} className={BAR[s.status]} style={{ width: `${((s.to - s.from) / span) * 100}%` }}
               title={`${NAME[s.status]} ${Math.round((s.to - s.from) / 60)}분` } />
        ))}
      </div>
      <div className="mt-2 flex justify-between text-[13px] text-slate-500">
        <span>{hours}시간 전</span><span>지금</span>
      </div>
      <ul className="mt-3 flex flex-wrap gap-x-5 gap-y-1.5 text-[14px]">
        {(["active", "away", "fall_risk", "unknown"] as CareStatus[]).filter((k) => total[k]).map((k) => (
          <li key={k} className="flex items-center gap-2 text-slate-700">
            <span className={`h-3 w-3 rounded-sm ${BAR[k]}`} />
            {NAME[k]} <b className="tabular-nums">{fmtSpan(total[k])}</b>
          </li>
        ))}
      </ul>
    </section>
  );
}

function fmtSpan(sec: number): string {
  const m = Math.round(sec / 60);
  if (m < 60) return `${m}분`;
  return `${Math.floor(m / 60)}시간 ${m % 60}분`;
}
