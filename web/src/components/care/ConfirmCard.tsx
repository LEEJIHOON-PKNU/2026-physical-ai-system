"use client";
// 경보의 첫 칸. 사이렌을 울리기 전에 조용히 한 번 묻는다.
// 낙상이 아닌 경보(무동작 · 빈집 움직임 · 확인 필요)도 여기서 처리한다.
import { useState } from "react";
import { useCare } from "@/lib/careContext";
import { ALERT_KO, fmtClock } from "@/lib/care";

export function ConfirmCard() {
  const { live, ack, markFalse, stamp, owner } = useCare();
  const [busy, setBusy] = useState("");
  const a = live?.alert ?? null;
  if (!a || a.status !== "pending") return null;
  // 낙상이 강제 단계로 올라가면 전체 화면 경보가 대신 뜬다.
  if (a.kind === "fall" && a.stage !== "self") return null;

  const quiet = a.kind !== "fall";
  const skin = quiet ? "border-amber-300 bg-amber-50" : "border-red-300 bg-red-50";
  const remain = Math.max(0, a.remain_s);

  const run = async (what: string, fn: () => Promise<void>) => {
    setBusy(what);
    try { await fn(); } finally { setBusy(""); }
  };

  return (
    <section className={`rounded-2xl border-2 p-5 ${skin}`}>
      <div className="flex items-baseline justify-between gap-3">
        <h2 className="text-[20px] font-black">{ALERT_KO[a.kind] ?? "확인이 필요합니다"}</h2>
        <span className="text-[13px] font-semibold text-slate-500">{fmtClock(a.t)}</span>
      </div>
      <p className="mt-1 text-[15.5px] leading-relaxed text-slate-700">{a.message}</p>
      {a.kind === "fall" && (
        <p className="mt-2 text-[14.5px] font-semibold text-red-700">
          {remain}초 안에 답이 없으면 보호자에게 알리고 신고서를 만듭니다.
        </p>
      )}

      <div className="mt-4 grid grid-cols-2 gap-2">
        <button onClick={() => run("ack", () => ack(a.id))} disabled={busy !== ""}
                className="rounded-xl bg-emerald-700 py-4 text-[17px] font-black text-white disabled:opacity-60">
          {busy === "ack" ? "…" : "괜찮습니다"}
        </button>
        <button onClick={() => run("false", () => markFalse(a.id))} disabled={busy !== ""}
                className="rounded-xl bg-white py-4 text-[17px] font-black text-slate-700 ring-1 ring-slate-300 disabled:opacity-60">
          {busy === "false" ? "…" : "이건 아니에요"}
        </button>
      </div>

      {!owner && (
        <button onClick={() => run("stamp", () => stamp(a.id, "확인하러 갑니다"))} disabled={busy !== ""}
                className="mt-2 w-full rounded-xl bg-slate-800 py-3 text-[15px] font-bold text-white disabled:opacity-60">
          {busy === "stamp" ? "…" : "제가 확인하겠습니다"}
        </button>
      )}

      {a.acks.length > 0 && (
        <p className="mt-3 text-[14px] text-slate-600">
          {a.acks.map((k) => `${k.name} 님`).join(", ")}이 확인했습니다.
        </p>
      )}
    </section>
  );
}
