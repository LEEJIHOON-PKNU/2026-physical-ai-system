"use client";
import { useEffect, useRef, useState } from "react";

/**
 * 주소 입력. 다음 우편번호 서비스를 띄워 도로명 주소와 우편번호를 정확히 받는다.
 * 신고서에 그대로 실리는 값이라 손으로 적어 틀리는 일을 줄이는 쪽이 낫다.
 * 스크립트가 안 뜨면 직접 입력으로 넘어간다(인터넷이 막힌 곳에서도 가입은 된다).
 */
declare global {
  interface Window { daum?: { Postcode: new (opts: Record<string, unknown>) => { open: () => void } } }
}

export type AddressValue = { zip: string; addr: string; addr_detail: string };

export function AddressField({ value, onChange }: { value: AddressValue; onChange: (v: AddressValue) => void }) {
  const [ready, setReady] = useState(false);
  const [manual, setManual] = useState(false);
  const detailRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (window.daum?.Postcode) { setReady(true); return; }
    const s = document.createElement("script");
    s.src = "https://t1.daum.net/postcode/api/mapjsapi/postcode.v2.js";
    s.async = true;
    s.onload = () => setReady(true);
    s.onerror = () => setManual(true);
    document.head.appendChild(s);
    return () => { s.onload = null; s.onerror = null; };
  }, []);

  const search = () => {
    if (!window.daum?.Postcode) { setManual(true); return; }
    new window.daum.Postcode({
      oncomplete: (data: Record<string, string>) => {
        const road = data.roadAddress || data.address || "";
        const extra = data.buildingName ? ` (${data.buildingName})` : "";
        onChange({ zip: data.zonecode || "", addr: road + extra, addr_detail: value.addr_detail });
        setTimeout(() => detailRef.current?.focus(), 80);
      },
    } as unknown as Record<string, unknown>).open();
  };

  return (
    <div className="space-y-2">
      <label className="block text-[15px] font-semibold">
        집 주소
        <span className="ml-2 text-[13.5px] font-normal text-slate-500">신고할 때 이 주소가 그대로 전달됩니다</span>
      </label>

      {!manual && (
        <div className="flex gap-2">
          <input readOnly value={value.zip} placeholder="우편번호"
                 className="w-28 rounded-xl border border-slate-300 bg-slate-50 px-3 py-3 text-[16px]" />
          <button type="button" onClick={search} disabled={!ready}
                  className="flex-1 rounded-xl bg-slate-800 px-4 py-3 text-[16px] font-bold text-white disabled:opacity-50">
            {ready ? "주소 찾기" : "주소 검색 준비 중…"}
          </button>
        </div>
      )}

      <input value={value.addr} onChange={(e) => onChange({ ...value, addr: e.target.value })}
             readOnly={!manual}
             placeholder={manual ? "예: 부산광역시 남구 용소로 45" : "주소 찾기를 눌러 주세요"}
             className={`w-full rounded-xl border border-slate-300 px-3.5 py-3 text-[16px] ${manual ? "" : "bg-slate-50"}`} />

      <input ref={detailRef} value={value.addr_detail} onChange={(e) => onChange({ ...value, addr_detail: e.target.value })}
             placeholder="상세 주소 (동 · 호수 · 층)"
             className="w-full rounded-xl border border-slate-300 px-3.5 py-3 text-[16px]" />

      {!manual ? (
        <button type="button" onClick={() => setManual(true)} className="text-[14px] text-slate-500 underline">
          주소를 직접 입력하겠습니다
        </button>
      ) : (
        <input value={value.zip} onChange={(e) => onChange({ ...value, zip: e.target.value })}
               placeholder="우편번호 (몰라도 됩니다)" inputMode="numeric"
               className="w-full rounded-xl border border-slate-300 px-3.5 py-3 text-[16px]" />
      )}
    </div>
  );
}
