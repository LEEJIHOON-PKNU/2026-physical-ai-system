"use client";
import { CareStatus, fmtClock, since, STATUS_HINT, STATUS_KO } from "@/lib/care";

const SKIN: Record<CareStatus, string> = {
  active: "from-emerald-600 to-emerald-700",
  away: "from-slate-600 to-slate-700",
  fall_risk: "from-red-600 to-red-700",
  unknown: "from-amber-600 to-amber-700",
};

export function StatusCard({ status, sinceT, updated, online, home }: {
  status: CareStatus; sinceT: number; updated: number; online: boolean; home: string;
}) {
  return (
    <section className={`rounded-3xl bg-gradient-to-b ${SKIN[status]} p-6 text-white shadow-lg`}>
      <div className="flex items-start justify-between gap-3">
        <p className="text-[15px] font-semibold opacity-90">{home}</p>
        <span className="inline-flex items-center gap-1.5 rounded-full bg-black/20 px-3 py-1 text-[13px] font-semibold">
          <span className={`h-2 w-2 rounded-full ${online ? "bg-lime-300" : "bg-white/50"}`} />
          {online ? "센서 연결됨" : "센서 끊김"}
        </span>
      </div>

      <div className="mt-5 flex items-center gap-4">
        <StatusGlyph status={status} />
        <div>
          <h1 className="text-[44px] font-black leading-none tracking-tight">{STATUS_KO[status]}</h1>
          <p className="mt-2 text-[17px] leading-snug opacity-95">{STATUS_HINT[status]}</p>
        </div>
      </div>

      <div className="mt-5 grid grid-cols-2 gap-3">
        <Cell label="이 상태가 된 때" value={sinceT ? `${fmtClock(sinceT)}` : "—"} sub={sinceT ? since(sinceT) : ""} />
        <Cell label="마지막 확인" value={updated ? fmtClock(updated) : "—"} sub={updated ? since(updated).replace("부터", "") : "값이 올라온 적 없음"} />
      </div>

      <p className="mt-4 text-[13.5px] leading-relaxed opacity-85">
        보이는 것은 이 세 가지뿐입니다. 무엇을 하고 있었는지, 어느 방에 있었는지는 저장하지 않습니다.
      </p>
    </section>
  );
}

function Cell({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="rounded-2xl bg-black/20 px-4 py-3">
      <p className="text-[13px] opacity-80">{label}</p>
      <p className="text-[22px] font-bold tabular-nums">{value}</p>
      {sub && <p className="text-[13px] opacity-80">{sub}</p>}
    </div>
  );
}

function StatusGlyph({ status }: { status: CareStatus }) {
  const common = { width: 68, height: 68, viewBox: "0 0 48 48", fill: "none", stroke: "currentColor", strokeWidth: 2.6, strokeLinecap: "round" as const, strokeLinejoin: "round" as const };
  if (status === "fall_risk") {
    return <svg {...common} className="shrink-0 opacity-95"><circle cx="12" cy="16" r="4.4" /><path d="M8 34h22" /><path d="M16 22 30 30" /><path d="M22 26l-6 6" /><path d="M38 12v12M38 30v1.5" /></svg>;
  }
  if (status === "away") {
    return <svg {...common} className="shrink-0 opacity-95"><path d="M8 22 24 9l16 13" /><path d="M12 20v18h24V20" /><path d="M20 38v-9h8v9" /></svg>;
  }
  if (status === "unknown") {
    return <svg {...common} className="shrink-0 opacity-95"><circle cx="24" cy="24" r="15" /><path d="M19 19a5 5 0 1 1 5 6v2" /><circle cx="24" cy="33" r="1.2" fill="currentColor" /></svg>;
  }
  return <svg {...common} className="shrink-0 opacity-95"><circle cx="24" cy="11" r="4.6" /><path d="M24 17v13" /><path d="M24 30l-6 10M24 30l6 10" /><path d="M15 21h18" /></svg>;
}
