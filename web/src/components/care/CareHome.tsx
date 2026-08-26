"use client";
import Link from "next/link";
import { useEffect } from "react";
import { useCare } from "@/lib/careContext";
import { since } from "@/lib/care";
import { primeAudio } from "@/lib/siren";
import { StatusCard } from "./StatusCard";
import { DayTimeline } from "./DayTimeline";
import { EmergencyButton } from "./EmergencyButton";
import { PushCard } from "./PushCard";
import { AlertList } from "./AlertList";

export function CareHome() {
  const { me, live, status } = useCare();

  // 브라우저는 사용자가 한 번 화면을 만져야 소리를 허용한다. 첫 조작 때 미리 열어 둔다.
  useEffect(() => {
    const prime = () => primeAudio();
    window.addEventListener("pointerdown", prime, { once: true });
    return () => window.removeEventListener("pointerdown", prime);
  }, []);

  if (!me) return <p className="py-10 text-center text-slate-500">불러오는 중…</p>;

  const m = me.profile.member;
  const hubs = me.profile.hubs;
  const neverSeen = hubs.every((h) => !h.last_seen);
  const noAddress = !m.addr;
  const noGuardian = me.profile.guardians.length === 0;

  return (
    <div className="space-y-4 pt-4">
      <StatusCard
        status={status}
        sinceT={live?.since ?? 0}
        updated={live?.updated ?? 0}
        online={!!live?.online}
        home={m.home_name || "우리 집"}
      />

      <EmergencyButton />

      <PushCard />

      {(neverSeen || noAddress || noGuardian) && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5">
          <h2 className="text-[18px] font-bold">아직 남은 준비</h2>
          <ul className="mt-3 space-y-2.5">
            {noAddress && <Todo href="/account" title="주소 넣기" desc="신고할 때 이 주소가 자동으로 들어갑니다." />}
            {noGuardian && <Todo href="/account" title="보호자 등록" desc="낙상이 감지되면 보호자에게도 같이 알립니다." />}
            {neverSeen && <Todo href="/account#hub" title="허브 연결하기" desc="허브에 연결 키를 넣으면 값이 올라오기 시작합니다." />}
          </ul>
        </section>
      )}

      <DayTimeline log={me.timeline} />

      <AlertList alerts={me.alerts} limit={3} />

      <section className="rounded-2xl border border-slate-200 bg-white p-5">
        <h2 className="text-[18px] font-bold">센서</h2>
        <ul className="mt-3 space-y-2.5">
          {hubs.map((h) => {
            const live = h.last_seen > 0 && Date.now() / 1000 - h.last_seen < 150;
            return (
              <li key={h.key} className="flex items-center gap-3">
                <span className={`h-2.5 w-2.5 rounded-full ${live ? "bg-emerald-500" : "bg-slate-300"}`} />
                <span className="flex-1 text-[16px] font-semibold">{h.name}</span>
                <span className="text-[14px] text-slate-500">
                  {h.last_seen ? (live ? `노드 ${h.nodes}대 · ${since(h.last_seen).replace("부터", "")}` : "끊김") : "연결 전"}
                </span>
              </li>
            );
          })}
        </ul>
        <Link href="/account#hub" className="mt-3 inline-block text-[15px] font-semibold text-emerald-700">허브 설정</Link>
      </section>

      <p className="px-1 pb-2 text-center text-[13.5px] leading-relaxed text-slate-500">
        카메라도 마이크도 쓰지 않습니다. Wi-Fi 신호의 흔들림과 레이더만으로 판단하고,
        남기는 것은 활동 중 · 부재 중 · 낙상 위험 세 가지뿐입니다.
      </p>
    </div>
  );
}

function Todo({ href, title, desc }: { href: string; title: string; desc: string }) {
  return (
    <li>
      <Link href={href} className="flex items-start gap-3 rounded-xl bg-slate-100 px-4 py-3">
        <span className="mt-1 h-2.5 w-2.5 shrink-0 rounded-full bg-amber-500" />
        <span className="flex-1">
          <span className="block text-[16px] font-bold">{title}</span>
          <span className="block text-[14.5px] text-slate-600">{desc}</span>
        </span>
        <span className="self-center text-slate-400">›</span>
      </Link>
    </li>
  );
}
