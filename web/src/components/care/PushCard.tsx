"use client";
import { useEffect, useState } from "react";
import { useCare } from "@/lib/careContext";
import { disablePush, enablePush, isIOS, isStandalone } from "@/lib/pushClient";
import { primeAudio } from "@/lib/siren";
import { apiJson } from "@/lib/care";

/**
 * 앱이 꺼져 있어도 오는 경보를 켜는 카드.
 * 아이폰은 사파리에서 홈 화면에 추가한 뒤에만 켤 수 있어서 그 안내를 같이 둔다.
 */
export function PushCard() {
  const { push, refreshPush } = useCare();
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [ios, setIos] = useState(false);
  const [installed, setInstalled] = useState(true);

  useEffect(() => { setIos(isIOS()); setInstalled(isStandalone()); void refreshPush(); }, [refreshPush]);

  const on = push.state === "granted" && push.subscribed;
  const needInstall = push.state === "need-install" || (ios && !installed && !on);

  const turnOn = async () => {
    setBusy(true); setErr(""); setMsg("");
    primeAudio();
    const r = await enablePush();
    if (r.ok) setMsg("켜졌습니다. 이제 앱을 닫아도 경보가 옵니다.");
    else setErr(r.message ?? "알림을 켜지 못했습니다.");
    await refreshPush();
    setBusy(false);
  };

  const turnOff = async () => {
    setBusy(true); setErr(""); setMsg("");
    await disablePush();
    await refreshPush();
    setBusy(false);
  };

  const test = async () => {
    setBusy(true); setErr(""); setMsg("");
    try {
      await apiJson("/api/push/test", { method: "POST" });
      setMsg("시험 알림을 보냈습니다. 화면을 끄고 기다려 보세요.");
    } catch (e) { setErr(e instanceof Error ? e.message : "보내지 못했습니다."); }
    finally { setBusy(false); }
  };

  if (on) {
    return (
      <section className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5">
        <div className="flex items-start gap-3">
          <BellIcon className="mt-0.5 shrink-0 text-emerald-700" />
          <div className="flex-1">
            <h2 className="text-[18px] font-bold text-emerald-900">잠금화면 경보가 켜져 있습니다</h2>
            <p className="mt-1 text-[15px] leading-relaxed text-emerald-800">
              앱을 닫아도, 화면이 꺼져 있어도 낙상이 감지되면 소리와 진동으로 알립니다.
            </p>
          </div>
        </div>
        {msg && <p className="mt-3 rounded-xl bg-white px-3 py-2 text-[14px] text-emerald-800">{msg}</p>}
        {err && <p className="mt-3 rounded-xl bg-red-50 px-3 py-2 text-[14px] text-red-700">{err}</p>}
        <div className="mt-4 flex gap-2">
          <button onClick={test} disabled={busy}
                  className="flex-1 rounded-xl bg-emerald-700 py-3 text-[16px] font-bold text-white disabled:opacity-60">
            경보 시험해 보기
          </button>
          <button onClick={turnOff} disabled={busy}
                  className="rounded-xl border border-emerald-300 px-4 py-3 text-[15px] font-semibold text-emerald-800">
            끄기
          </button>
        </div>
      </section>
    );
  }

  return (
    <section className="rounded-2xl border border-amber-300 bg-amber-50 p-5">
      <div className="flex items-start gap-3">
        <BellIcon className="mt-0.5 shrink-0 text-amber-700" />
        <div className="flex-1">
          <h2 className="text-[18px] font-bold text-amber-900">경보가 아직 꺼져 있습니다</h2>
          <p className="mt-1 text-[15px] leading-relaxed text-amber-900">
            켜 두면 앱을 닫아 두어도 낙상이 감지되는 순간 잠금화면에 경보가 뜹니다.
          </p>
        </div>
      </div>

      {needInstall ? (
        <ol className="mt-4 space-y-2 rounded-xl bg-white p-4 text-[15px] leading-relaxed text-slate-700">
          <li><b>1.</b> 사파리 아래쪽 <b>공유 버튼</b>을 누릅니다.</li>
          <li><b>2.</b> <b>홈 화면에 추가</b>를 누릅니다.</li>
          <li><b>3.</b> 홈 화면에 생긴 <b>GroundingSense</b> 아이콘으로 다시 들어옵니다.</li>
          <li><b>4.</b> 이 자리에 생기는 <b>알림 켜기</b>를 누릅니다.</li>
          <li className="pt-1 text-[14px] text-slate-500">아이폰은 홈 화면에 추가한 앱만 잠금화면 알림을 받을 수 있습니다 (iOS 16.4 이상).</li>
        </ol>
      ) : (
        <button onClick={turnOn} disabled={busy}
                className="mt-4 w-full rounded-xl bg-amber-600 py-4 text-[18px] font-bold text-white disabled:opacity-60">
          {busy ? "켜는 중…" : "알림 켜기"}
        </button>
      )}
      {msg && <p className="mt-3 rounded-xl bg-white px-3 py-2 text-[14px] text-slate-700">{msg}</p>}
      {err && <p className="mt-3 rounded-xl bg-red-50 px-3 py-2 text-[14px] text-red-700">{err}</p>}
    </section>
  );
}

function BellIcon({ className = "" }: { className?: string }) {
  return (
    <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"
         strokeLinecap="round" strokeLinejoin="round" className={className}>
      <path d="M6 9a6 6 0 1 1 12 0c0 4 1.4 5.4 2 6H4c.6-.6 2-2 2-6Z" />
      <path d="M10 19a2 2 0 0 0 4 0" />
    </svg>
  );
}
