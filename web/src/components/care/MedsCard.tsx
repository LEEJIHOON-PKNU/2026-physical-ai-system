"use client";
// 오늘 먹을 약. 센서와 무관하고 어르신에게 값이 큰 기능이다.
import { useState } from "react";
import { useCare } from "@/lib/careContext";

export function MedsCard() {
  const { me, takeMed } = useCare();
  const [busy, setBusy] = useState("");
  const rows = me?.meds ?? [];
  if (!rows.length) return null;

  const done = rows.filter((r) => r.taken).length;
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5">
      <div className="flex items-baseline justify-between">
        <h2 className="text-[18px] font-bold">오늘 약</h2>
        <span className="text-[14px] font-semibold text-slate-500">{done} / {rows.length}</span>
      </div>
      <ul className="mt-3 space-y-2">
        {rows.map((r) => {
          const key = `${r.med.id}|${r.slot}`;
          const late = !r.taken && r.at > 0 && Date.now() / 1000 > r.at;
          return (
            <li key={key}>
              <button
                onClick={async () => { setBusy(key); try { await takeMed(r.med.id, r.slot, !r.taken); } finally { setBusy(""); } }}
                disabled={busy === key}
                className={`flex w-full items-center gap-3 rounded-xl px-4 py-3 text-left ${r.taken ? "bg-emerald-50" : late ? "bg-amber-50" : "bg-slate-100"}`}>
                <span className={`grid h-6 w-6 shrink-0 place-items-center rounded-full text-[14px] font-black ${
                  r.taken ? "bg-emerald-600 text-white" : "bg-white text-slate-400 ring-1 ring-slate-300"}`}>
                  {r.taken ? "✓" : ""}
                </span>
                <span className="flex-1">
                  <span className={`block text-[16px] font-bold ${r.taken ? "text-emerald-800 line-through" : ""}`}>
                    {r.med.name}{r.med.dose ? ` (${r.med.dose})` : ""}
                  </span>
                  <span className="block text-[14px] text-slate-500">{r.slot}{late ? " · 아직 안 드셨습니다" : ""}</span>
                </span>
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
