"use client";
import { useState } from "react";

export function ReportActions({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);

  const copy = async () => {
    try { await navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 2200); }
    catch { /* 클립보드가 막힌 브라우저에서는 아래 본문을 길게 눌러 복사한다 */ }
  };

  const share = async () => {
    if (navigator.share) { try { await navigator.share({ title: "GroundingSense 긴급 신고", text }); return; } catch { /* 취소 */ } }
    void copy();
  };

  return (
    <div className="grid gap-2.5">
      <a href="tel:119" className="grid place-items-center rounded-3xl bg-red-600 py-6 text-[26px] font-black text-white shadow-lg shadow-red-600/25">
        119 전화 걸기
      </a>
      <div className="flex gap-2.5">
        <button onClick={copy} className="flex-1 rounded-2xl bg-slate-800 py-3.5 text-[16px] font-bold text-white">
          {copied ? "복사했습니다" : "내용 복사"}
        </button>
        <button onClick={share} className="flex-1 rounded-2xl border border-slate-300 bg-white py-3.5 text-[16px] font-bold text-slate-700">
          보호자에게 보내기
        </button>
      </div>
    </div>
  );
}
