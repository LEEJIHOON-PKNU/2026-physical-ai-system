"use client";
// 시연 모드. 허브가 없어도 앱 혼자 전체 흐름을 보여 준다.
// 진짜 값과 섞이지 않도록 화면 위쪽에 배지가 계속 떠 있는다.
import { useState } from "react";
import { useCare } from "@/lib/careContext";

export function DemoBadge() {
  const { me } = useCare();
  if (!me?.profile.settings.demo) return null;
  return (
    <div className="sticky top-[57px] z-10 -mx-4 mb-3 bg-violet-600 px-4 py-1.5 text-center text-[13px] font-bold text-white">
      시연 모드입니다. 지금 보이는 값은 실제 센서가 아닙니다.
    </div>
  );
}

export function DemoPanel() {
  const { me, demo, owner } = useCare();
  const [busy, setBusy] = useState("");
  const on = !!me?.profile.settings.demo;
  if (!owner) return null;

  const run = async (action: string, extra?: Record<string, unknown>) => {
    setBusy(action);
    try { await demo(action, extra); } finally { setBusy(""); }
  };

  // 심사장에서 대본대로 흐르게 한다. 각 단계를 손으로 눌러도 되고 한 번에 돌려도 된다.
  const scenario = async () => {
    setBusy("scenario");
    try {
      await demo("state", { state: "moving" });
      await wait(1500);
      await demo("fall");
    } finally { setBusy(""); }
  };

  return (
    <section className="rounded-2xl border border-violet-200 bg-violet-50 p-5">
      <div className="flex items-baseline justify-between gap-3">
        <h2 className="text-[18px] font-bold text-violet-900">시연 모드</h2>
        <button onClick={() => run(on ? "off" : "on")} disabled={busy !== ""}
                className={`rounded-xl px-4 py-2 text-[15px] font-bold ${on ? "bg-violet-700 text-white" : "bg-white text-violet-800 ring-1 ring-violet-300"}`}>
          {on ? "끄기" : "켜기"}
        </button>
      </div>
      <p className="mt-1 text-[14.5px] leading-relaxed text-violet-800">
        허브가 없어도 앱이 전체 흐름을 그대로 보여 줍니다. 켜는 동안 화면 위에 시연 배지가 붙습니다.
      </p>

      {on && (
        <div className="mt-4 space-y-2">
          <div className="grid grid-cols-3 gap-2">
            <Btn onClick={() => run("state", { state: "moving" })} busy={busy === "state"}>활동 중</Btn>
            <Btn onClick={() => run("state", { state: "absent" })} busy={busy === "state"}>부재 중</Btn>
            <Btn onClick={() => run("inactive", { hours: 3 })} busy={busy === "inactive"}>3시간 무동작</Btn>
          </div>
          <div className="grid grid-cols-2 gap-2">
            <Btn onClick={() => run("fall")} busy={busy === "fall"} danger>낙상 발생</Btn>
            <Btn onClick={scenario} busy={busy === "scenario"} solid>시나리오 재생</Btn>
          </div>
        </div>
      )}
    </section>
  );
}

function wait(ms: number) { return new Promise((r) => setTimeout(r, ms)); }

function Btn({ children, onClick, busy, danger, solid }: {
  children: React.ReactNode; onClick: () => void; busy?: boolean; danger?: boolean; solid?: boolean;
}) {
  const skin = danger ? "bg-red-600 text-white"
    : solid ? "bg-violet-700 text-white"
    : "bg-white text-violet-900 ring-1 ring-violet-300";
  return (
    <button onClick={onClick} disabled={busy}
            className={`rounded-xl py-3 text-[15px] font-bold disabled:opacity-60 ${skin}`}>
      {busy ? "…" : children}
    </button>
  );
}
