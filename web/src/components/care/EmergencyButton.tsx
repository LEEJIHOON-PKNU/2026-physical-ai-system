"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { useCare } from "@/lib/careContext";

/**
 * 긴급 신고 버튼. 잘못 눌러도 바로 나가지 않게 한 번 더 묻고,
 * 무엇이 함께 전달되는지(주소·연락처·보호자) 그 자리에서 보여 준다.
 */
export function EmergencyButton({ compact = false }: { compact?: boolean }) {
  const { me, report, live } = useCare();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  const m = me?.profile.member;
  const addr = m ? [m.addr, m.addr_detail].filter(Boolean).join(" ") : "";

  const send = async () => {
    setBusy(true); setErr("");
    try {
      const r = await report({ note: note.trim() || undefined, alert: live?.alert?.id ?? null });
      setOpen(false); setNote("");
      router.push(`/report/${r.id}`);
    } catch (e) {
      setErr(e instanceof Error ? e.message : "신고서를 만들지 못했습니다.");
    } finally { setBusy(false); }
  };

  return (
    <>
      <button onClick={() => setOpen(true)}
        className={compact
          ? "w-full rounded-2xl bg-red-600 py-3.5 text-[18px] font-bold text-white active:scale-[0.99]"
          : "w-full rounded-3xl bg-red-600 py-7 text-[26px] font-black text-white shadow-lg shadow-red-600/25 active:scale-[0.99]"}>
        긴급 신고
        {!compact && <span className="mt-1 block text-[15px] font-semibold opacity-90">주소와 연락처가 함께 전달됩니다</span>}
      </button>

      {open && (
        <div className="fixed inset-0 z-40 flex items-end justify-center bg-black/50 p-0 sm:items-center sm:p-4"
             onClick={() => !busy && setOpen(false)}>
          <div className="w-full max-w-md rounded-t-3xl bg-white p-5 pb-8 sm:rounded-3xl sm:pb-5"
               onClick={(e) => e.stopPropagation()}>
            <h2 className="text-[24px] font-black">긴급 신고를 만들까요</h2>
            <p className="mt-1 text-[15px] leading-relaxed text-slate-600">
              아래 내용으로 신고서를 만들고 보호자에게 바로 알립니다. 그다음 화면에서 119로 전화를 걸 수 있습니다.
            </p>

            <dl className="mt-4 space-y-2 rounded-2xl bg-slate-100 p-4 text-[15px]">
              <Row k="이름" v={m?.name ?? "—"} />
              <Row k="연락처" v={m?.phone ?? "—"} />
              <Row k="주소" v={addr || "등록된 주소가 없습니다"} warn={!addr} />
              <Row k="보호자" v={me?.profile.guardians.length ? `${me.profile.guardians.length}명에게 알림` : "등록 없음"} />
            </dl>

            <label className="mt-4 block text-[15px] font-semibold">
              지금 상황 (선택)
              <input value={note} onChange={(e) => setNote(e.target.value)} maxLength={80}
                     placeholder="예: 화장실에서 넘어졌습니다"
                     className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-3 text-[16px] font-normal outline-none focus:border-emerald-600" />
            </label>

            {err && <p className="mt-3 rounded-xl bg-red-50 px-3 py-2 text-[14px] text-red-700">{err}</p>}

            <div className="mt-5 grid gap-2.5">
              <button onClick={send} disabled={busy}
                      className="rounded-2xl bg-red-600 py-4 text-[19px] font-bold text-white disabled:opacity-60">
                {busy ? "만드는 중…" : "신고서 만들기"}
              </button>
              <button onClick={() => setOpen(false)} disabled={busy}
                      className="rounded-2xl bg-slate-200 py-3.5 text-[17px] font-bold text-slate-700">
                취소
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}

function Row({ k, v, warn }: { k: string; v: string; warn?: boolean }) {
  return (
    <div className="flex gap-3">
      <dt className="w-16 shrink-0 text-slate-500">{k}</dt>
      <dd className={warn ? "font-semibold text-red-600" : "font-semibold text-slate-800"}>{v}</dd>
    </div>
  );
}
