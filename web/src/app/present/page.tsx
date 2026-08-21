"use client";
import { useEffect, useRef } from "react";
import gsap from "gsap";
import { STATE_LABEL } from "@/lib/hub";
import { useHub } from "@/lib/useHub";

/** Presentation mode: full-bleed animated hero for the 8-minute pitch. */
export default function Present() {
  const hub = useHub();
  const wave = useRef<SVGSVGElement>(null);
  useEffect(() => {
    if (!wave.current) return;
    const paths = wave.current.querySelectorAll("path");
    const tl = gsap.timeline({ repeat: -1 });
    paths.forEach((p, i) => tl.fromTo(p, { strokeDashoffset: 600, opacity: 0.2 }, { strokeDashoffset: 0, opacity: 1, duration: 2.4, ease: "sine.inOut" }, i * 0.25));
    return () => { tl.kill(); };
  }, []);
  useEffect(() => {
    gsap.fromTo("#state-word", { scale: 0.9, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.5, ease: "back.out(1.7)" });
  }, [hub.state?.state]);
  const s = hub.state?.state ?? "absent";
  const color = { absent: "#64748b", present_still: "#0284c7", moving: "#059669", fall_suspect: "#dc2626" }[s];
  return (
    <div className="relative -mx-4 -my-6 min-h-[calc(100vh-49px)] overflow-hidden bg-slate-950 px-8 py-10">
      <svg ref={wave} viewBox="0 0 800 300" className="pointer-events-none absolute inset-x-0 top-10 mx-auto w-full max-w-5xl opacity-60">
        {[0, 1, 2, 3, 4].map((i) => (
          <path key={i} d={`M0 ${150 + i * 12} C 200 ${60 + i * 20}, 400 ${240 - i * 20}, 800 ${150 - i * 8}`} fill="none" stroke={color} strokeWidth={2} strokeDasharray="600" />
        ))}
      </svg>
      <div className="relative mx-auto max-w-5xl">
        <p className="text-sm uppercase tracking-[0.3em] text-slate-400">Wi-Fi CSI × 24 GHz mmWave × Claude</p>
        <h1 className="mt-3 text-5xl font-extrabold leading-tight md:text-7xl">카메라 없이,<br />집이 당신을 지켜봅니다.</h1>
        <p className="mt-4 max-w-2xl text-lg text-slate-300">Wi-Fi 6 채널 상태 정보(CSI)와 mmWave 레이더를 융합해 재실·활동·낙상을 비접촉으로 감지합니다. 3개의 ESP32-C6 노드, 6개의 방향성 링크, 프라이버시는 그대로.</p>
        <div className="mt-12 grid gap-6 md:grid-cols-2">
          <div className="rounded-3xl p-8" style={{ background: color }}>
            <p className="text-sm uppercase tracking-widest text-white/80">Live</p>
            <p id="state-word" className="mt-2 text-6xl font-black text-white">{STATE_LABEL[s]}</p>
            <p className="mt-3 text-white/90">활동 {hub.state?.activity ?? "-"} · 모션 {hub.state?.motion_index?.toFixed(3) ?? "-"} · 링크 {hub.state?.n_links ?? 0}</p>
          </div>
          <ul className="space-y-3 text-lg text-slate-200">
            <li>◦ Wi-Fi 6 HE20 CSI — 부반송파 <b>242톤</b> (HT20 대비 4×)</li>
            <li>◦ 3-노드 ESP-NOW 사운딩 메시 — <b>6 링크</b> 동시 관측</li>
            <li>◦ LD2410C 레이더 게이트 에너지 융합 — 정지 재실·호흡 감지</li>
            <li>◦ YOLO26-pose 카메라 자동 라벨링 → 학습 → 카메라 제거</li>
            <li>◦ Claude 케어 에이전트 + MCP, iPhone 앱, OTA</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
