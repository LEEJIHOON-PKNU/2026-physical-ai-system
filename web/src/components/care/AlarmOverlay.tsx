"use client";
import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useCare } from "@/lib/careContext";
import { fmtClock } from "@/lib/care";

/**
 * 낙상이 감지되면 보고 있던 화면 위를 그대로 덮는다. 이것이 "사이트 알림"이다.
 * 남은 시간이 0이 되면 서버가 주소가 담긴 신고서를 스스로 만든다.
 */
export function AlarmOverlay() {
  const { live, me, ack, markFalse, stamp, report, silence, silenced, owner } = useCare();
  const router = useRouter();
  const path = usePathname();
  const [busy, setBusy] = useState<"" | "ack" | "report" | "false" | "stamp">("");
  const alert = live?.alert ?? null;
  // 신고서를 보고 있는 사람은 이미 알고 있다. 그 화면은 덮지 않는다.
  const open = live?.status === "fall_risk" && !!alert && alert.kind === "fall" && alert.stage !== "self"
    && !silenced && !path.startsWith("/report");

  // 탭이 뒤에 있을 때는 브라우저 알림으로도 한 번 더 두드린다.
  useEffect(() => {
    if (!open || typeof Notification === "undefined" || Notification.permission !== "granted") return;
    if (document.visibilityState === "visible") return;
    const n = new Notification("낙상 위험 감지", {
      body: alert?.message ?? "확인이 필요합니다.",
      tag: "gs-fall-page",
      icon: "/icons/icon-192.png",
    });
    return () => n.close();
  }, [open, alert?.message]);

  if (!open || !alert) return null;

  const reported = alert.status === "reported";
  const remain = alert.remain_s;

  const doAck = async () => { setBusy("ack"); try { await ack(alert.id); } finally { setBusy(""); } };
  const doFalse = async () => { setBusy("false"); try { await markFalse(alert.id); } finally { setBusy(""); } };
  const doStamp = async () => { setBusy("stamp"); try { await stamp(alert.id, "확인하러 갑니다"); } finally { setBusy(""); } };
  const doReport = async () => {
    setBusy("report");
    try {
      const r = await report({ alert: alert.id, reason: alert.message });
      router.push(`/report/${r.id}`);
      silence();
    } finally { setBusy(""); }
  };

  return (
    <div className="fixed inset-0 z-50 flex flex-col items-center justify-center gap-6 px-5 py-8 text-white gs-alarm">
      <div className="relative grid place-items-center">
        <span className="absolute h-24 w-24 rounded-full bg-white/40 gs-ring" />
        <span className="relative grid h-24 w-24 place-items-center rounded-full bg-white/20 text-5xl">!</span>
      </div>

      <div className="text-center">
        <p className="text-[15px] font-semibold uppercase tracking-[0.2em] opacity-90">긴급</p>
        <h1 className="mt-1 text-5xl font-black tracking-tight">낙상 위험</h1>
        <p className="mt-3 max-w-md text-[18px] leading-relaxed opacity-95">{alert.message}</p>
        <p className="mt-1 text-[15px] opacity-80">{fmtClock(alert.t)} 감지 · {me?.profile.member.home_name || "우리 집"}</p>
      </div>

      {reported ? (
        <div className="w-full max-w-md rounded-2xl bg-black/25 p-4 text-center">
          <p className="text-[17px] font-bold">신고서가 만들어졌습니다</p>
          <p className="mt-1 text-[15px] opacity-90">주소와 연락처가 함께 들어갔습니다. 119에 그대로 읽어 주세요.</p>
        </div>
      ) : (
        <div className="w-full max-w-md rounded-2xl bg-black/25 p-4 text-center">
          <p className="text-[15px] opacity-90">이 안에 확인을 누르지 않으면 자동으로 신고서를 만듭니다</p>
          <p className="mt-1 text-5xl font-black tabular-nums">{remain}<span className="ml-1 text-2xl font-bold">초</span></p>
        </div>
      )}

      <div className="grid w-full max-w-md gap-3">
        <a href="tel:119"
           className="grid place-items-center rounded-2xl bg-white py-5 text-2xl font-black text-red-700 shadow-lg active:scale-[0.99]">
          119 전화 걸기
        </a>
        {reported ? (
          <button onClick={() => { silence(); router.push(`/report/${alert.report}`); }}
                  className="rounded-2xl border-2 border-white/70 py-4 text-xl font-bold">
            신고서 보기
          </button>
        ) : (
          <button onClick={doReport} disabled={busy !== ""}
                  className="rounded-2xl border-2 border-white/70 py-4 text-xl font-bold disabled:opacity-60">
            {busy === "report" ? "신고서 만드는 중…" : "기다리지 않고 지금 신고"}
          </button>
        )}
        <button onClick={doAck} disabled={busy !== ""}
                className="rounded-2xl bg-black/30 py-4 text-xl font-bold disabled:opacity-60">
          {busy === "ack" ? "확인 중…" : "괜찮습니다 (신고 취소)"}
        </button>
        <div className="grid grid-cols-2 gap-3">
          {!owner && (
            <button onClick={doStamp} disabled={busy !== ""}
                    className="rounded-2xl bg-black/30 py-3.5 text-[16px] font-bold disabled:opacity-60">
              {busy === "stamp" ? "…" : "제가 확인하러 갑니다"}
            </button>
          )}
          <button onClick={doFalse} disabled={busy !== ""}
                  className={`rounded-2xl bg-black/20 py-3.5 text-[16px] font-bold disabled:opacity-60 ${owner ? "col-span-2" : ""}`}>
            {busy === "false" ? "…" : "이건 아니에요 (잘못 울림)"}
          </button>
        </div>
      </div>

      {alert.acks.length > 0 && (
        <p className="max-w-md text-center text-[15px] font-semibold">
          {alert.acks.map((k) => `${k.name} 님`).join(", ")}이 확인했습니다.
        </p>
      )}

      <p className="max-w-md text-center text-[14px] leading-relaxed opacity-80">
        카메라나 마이크는 쓰지 않습니다. 전파의 흔들림과 레이더로만 판단한 결과입니다.
      </p>
    </div>
  );
}
