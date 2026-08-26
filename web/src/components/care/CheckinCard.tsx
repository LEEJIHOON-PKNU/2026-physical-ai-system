"use client";
// 안부 확인. 센서와 완전히 무관하게 도는 마지막 그물이다.
import { useState } from "react";
import { useCare } from "@/lib/careContext";
import { fmtClock } from "@/lib/care";

export function CheckinCard() {
  const { live, answerCheckin, askCheckin, owner } = useCare();
  const [busy, setBusy] = useState("");
  const c = live?.checkin ?? null;

  if (c) {
    const remain = Math.max(0, Math.round(c.due - Date.now() / 1000));
    return (
      <section className="rounded-2xl border-2 border-sky-300 bg-sky-50 p-5">
        <h2 className="text-[20px] font-black text-sky-900">괜찮으신가요?</h2>
        <p className="mt-1 text-[15px] leading-relaxed text-sky-800">
          {fmtClock(c.t)}에 보낸 안부 확인입니다. {Math.ceil(remain / 60)}분 안에 답이 없으면 보호자에게 알립니다.
        </p>
        <div className="mt-4 grid grid-cols-2 gap-2">
          <button onClick={async () => { setBusy("ok"); try { await answerCheckin(c.id, "괜찮습니다"); } finally { setBusy(""); } }}
                  disabled={busy !== ""}
                  className="rounded-xl bg-sky-700 py-4 text-[18px] font-black text-white disabled:opacity-60">
            {busy === "ok" ? "…" : "네, 괜찮습니다"}
          </button>
          <button onClick={async () => { setBusy("no"); try { await answerCheckin(c.id, "도움이 필요합니다"); } finally { setBusy(""); } }}
                  disabled={busy !== ""}
                  className="rounded-xl bg-white py-4 text-[18px] font-black text-sky-900 ring-1 ring-sky-300 disabled:opacity-60">
            {busy === "no" ? "…" : "도움이 필요해요"}
          </button>
        </div>
      </section>
    );
  }

  if (owner) return null;
  return (
    <button onClick={async () => { setBusy("ask"); try { await askCheckin(); } finally { setBusy(""); } }}
            disabled={busy !== ""}
            className="w-full rounded-2xl border border-slate-200 bg-white py-4 text-[16px] font-bold text-emerald-700 disabled:opacity-60">
      {busy === "ask" ? "보내는 중…" : "지금 안부 물어보기"}
    </button>
  );
}
