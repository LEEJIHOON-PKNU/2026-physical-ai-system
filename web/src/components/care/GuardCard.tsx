"use client";
// 위치로 집 안팎을 가른다. 좌표는 저장하지 않고 거리와 안팎만 남긴다.
import { useState } from "react";
import { useCare } from "@/lib/careContext";
import { apiJson, fmtClock, prettyDist } from "@/lib/care";
import type { PhoneRole } from "@/lib/useGeofence";

const ROLE_KO: Record<PhoneRole, string> = { subject: "어르신 폰", guardian: "보호자 폰", none: "쓰지 않음" };

export function GuardCard() {
  const { live, me, geo, owner, refreshMe } = useCare();
  const [busy, setBusy] = useState("");
  const [msg, setMsg] = useState("");
  const g = live?.guard ?? me?.status.guard ?? null;
  if (!g) return null;

  const save = async () => {
    setBusy("home"); setMsg("");
    try { await geo.saveHome(); setMsg("지금 계신 자리를 집으로 저장했습니다."); await refreshMe(); }
    catch (e) { setMsg(e instanceof Error ? e.message : "저장하지 못했습니다."); }
    finally { setBusy(""); }
  };

  const setMode = async (mode: string) => {
    setBusy("mode");
    try { await apiJson("/api/settings", { method: "PUT", body: JSON.stringify({ guard_mode: mode }) }); await refreshMe(); }
    finally { setBusy(""); }
  };

  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5">
      <div className="flex items-baseline justify-between gap-3">
        <h2 className="text-[18px] font-bold">위치와 경계</h2>
        <span className={`rounded-full px-3 py-1 text-[13px] font-bold ${g.guard ? "bg-indigo-600 text-white" : "bg-slate-200 text-slate-700"}`}>
          {g.guard ? "빈집 경계 중" : "경계 꺼짐"}
        </span>
      </div>
      <p className="mt-1 text-[14.5px] leading-relaxed text-slate-600">{g.why}</p>

      <div className="mt-3 grid grid-cols-2 gap-2">
        <Cell label="어르신" state={g.subject} />
        <Cell label="보호자" state={g.guardian} />
      </div>

      <div className="mt-4">
        <p className="text-[15px] font-semibold">이 폰은 누구 것입니까</p>
        <div className="mt-2 flex gap-2">
          {(["subject", "guardian", "none"] as PhoneRole[]).map((r) => (
            <button key={r} onClick={() => { geo.setRole(r); if (r !== "none") geo.ask(); }}
                    className={`flex-1 rounded-xl py-2.5 text-[14.5px] font-bold ${geo.role === r ? "bg-emerald-700 text-white" : "bg-slate-100 text-slate-700"}`}>
              {ROLE_KO[r]}
            </button>
          ))}
        </div>
        {geo.permission === "denied" && (
          <p className="mt-2 text-[14px] text-amber-700">위치 권한이 꺼져 있습니다. 브라우저 설정에서 켜 주세요.</p>
        )}
        {geo.permission === "unsupported" && (
          <p className="mt-2 text-[14px] text-slate-500">이 브라우저는 위치를 지원하지 않습니다.</p>
        )}
        {geo.error && <p className="mt-2 text-[14px] text-red-600">{geo.error}</p>}
      </div>

      {owner && (
        <div className="mt-4 space-y-2">
          <button onClick={save} disabled={busy !== ""}
                  className="w-full rounded-xl bg-slate-100 py-3 text-[15px] font-bold text-slate-800 disabled:opacity-60">
            {busy === "home" ? "저장하는 중…" : g.home_set ? `집 위치 다시 저장 (반경 ${g.radius_m} m)` : "지금 여기를 집으로 저장"}
          </button>
          <div className="flex gap-2">
            {[["auto", "자동"], ["on", "항상 경계"], ["off", "끄기"]].map(([v, ko]) => (
              <button key={v} onClick={() => setMode(v)} disabled={busy !== ""}
                      className={`flex-1 rounded-xl py-2.5 text-[14.5px] font-bold ${g.mode === v ? "bg-indigo-600 text-white" : "bg-slate-100 text-slate-700"}`}>
                {ko}
              </button>
            ))}
          </div>
          {msg && <p className="text-[14px] text-emerald-700">{msg}</p>}
        </div>
      )}

      <p className="mt-3 text-[13px] leading-relaxed text-slate-500">
        좌표는 저장하지 않습니다. 남는 것은 집 안인지 밖인지와 대략의 거리뿐입니다.
      </p>
    </section>
  );
}

function Cell({ label, state }: { label: string; state: { zone: string; dist_m: number; fresh: boolean; age_s: number } }) {
  const ko = state.zone === "home" ? "집 안" : state.zone === "away" ? "집 밖" : "모름";
  return (
    <div className="rounded-xl bg-slate-100 px-4 py-3">
      <p className="text-[13px] text-slate-500">{label}</p>
      <p className="text-[18px] font-bold">{ko}</p>
      <p className="text-[13px] text-slate-500">
        {state.fresh ? prettyDist(state.dist_m) : "위치 없음"}
      </p>
    </div>
  );
}

export function TripList() {
  const { me } = useCare();
  const trips = me?.trips ?? [];
  if (!trips.length) return null;
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5">
      <h2 className="text-[18px] font-bold">오늘 외출</h2>
      <ul className="mt-3 space-y-1.5">
        {trips.map((t, i) => (
          <li key={i} className="text-[15px]">
            <span className="font-semibold">{fmtClock(t.left)}</span> 외출
            {t.back ? <> · <span className="font-semibold">{fmtClock(t.back)}</span> 귀가</> : <span className="text-slate-500"> · 아직 밖에 계십니다</span>}
          </li>
        ))}
      </ul>
    </section>
  );
}
