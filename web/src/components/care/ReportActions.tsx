"use client";
import { useState } from "react";

export function ReportActions({ text, address = "", health = "", guardians = [] }: {
  text: string; address?: string; health?: string; guardians?: { name: string; phone: string }[];
}) {
  const [copied, setCopied] = useState("");

  const copy = async (what: string, value: string) => {
    try { await navigator.clipboard.writeText(value); setCopied(what); setTimeout(() => setCopied(""), 2200); }
    catch { /* 클립보드가 막힌 브라우저에서는 아래 본문을 길게 눌러 복사한다 */ }
  };

  const share = async () => {
    if (navigator.share) { try { await navigator.share({ title: "GroundingSense 긴급 신고", text }); return; } catch { /* 취소 */ } }
    void copy("내용", text);
  };

  return (
    <div className="grid gap-2.5">
      <a href="tel:119" className="grid place-items-center rounded-3xl bg-red-600 py-6 text-[26px] font-black text-white shadow-lg shadow-red-600/25">
        119 전화 걸기
      </a>

      {address && (
        <div className="rounded-2xl border-2 border-slate-300 bg-white p-4">
          <p className="text-[13.5px] font-semibold text-slate-500">전화로 불러 줄 주소</p>
          <p className="mt-1 text-[20px] font-black leading-snug">{address}</p>
          <div className="mt-2.5 flex gap-2">
            <button onClick={() => copy("주소", address)}
                    className="flex-1 rounded-xl bg-slate-800 py-3 text-[15px] font-bold text-white">
              {copied === "주소" ? "복사했습니다" : "주소 복사"}
            </button>
            <a href={`https://map.kakao.com/link/search/${encodeURIComponent(address)}`} target="_blank" rel="noreferrer"
               className="flex-1 rounded-xl border border-slate-300 py-3 text-center text-[15px] font-bold text-slate-700">
              지도에서 열기
            </a>
          </div>
        </div>
      )}

      <div className="flex gap-2.5">
        <button onClick={() => copy("내용", text)} className="flex-1 rounded-2xl bg-slate-800 py-3.5 text-[16px] font-bold text-white">
          {copied === "내용" ? "복사했습니다" : "내용 복사"}
        </button>
        <button onClick={share} className="flex-1 rounded-2xl border border-slate-300 bg-white py-3.5 text-[16px] font-bold text-slate-700">
          보호자에게 보내기
        </button>
      </div>

      {(health || guardians.length > 0) && (
        <section className="rounded-2xl border border-slate-200 bg-white p-4">
          <h2 className="text-[16px] font-bold">구조대가 오기 전에</h2>
          <ul className="mt-2 space-y-1.5 text-[15px] leading-relaxed text-slate-700">
            <li>· 현관을 열어 두고 큰길에서 손을 흔들어 위치를 알려 주세요.</li>
            {health && <li>· 알려야 할 것: <span className="font-semibold">{health}</span></li>}
            <li>· 다친 분을 함부로 옮기지 마세요. 의식과 숨을 먼저 확인합니다.</li>
          </ul>
          {guardians.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-2">
              {guardians.map((g) => (
                <a key={g.phone} href={`tel:${g.phone}`}
                   className="rounded-xl bg-slate-100 px-4 py-2.5 text-[15px] font-bold text-slate-800">
                  {g.name}에게 전화
                </a>
              ))}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
