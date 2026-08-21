"use client";
import { ACTIVITY_LABEL, RoomState, SLEEP_LABEL, STATE_COLOR, STATE_LABEL } from "@/lib/hub";

export function StateHero({ state, connected }: { state: RoomState | null; connected: boolean }) {
  const s = state?.state ?? "absent";
  const motion = Math.min(1, (state?.motion_index ?? 0) / Math.max(0.01, (state?.thresholds?.on ?? 0.06) * 2));
  return (
    <section className={`rounded-2xl p-6 md:p-8 shadow-lg transition-colors ${STATE_COLOR[s]}`}>
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm uppercase tracking-widest opacity-80">Room state</p>
          <h1 className="mt-1 text-4xl md:text-6xl font-bold">{STATE_LABEL[s]}</h1>
          <p className="mt-2 text-base opacity-90">
            {state ? <>활동: <b>{ACTIVITY_LABEL[state.activity] ?? state.activity}</b> · 신뢰도 {Math.round((state.confidence ?? 0) * 100)}% · 모델 {state.model}
              {state.zone?.name ? <> · 위치 <b>{state.zone.name}</b></> : null}
              {typeof state.people === "number" && state.state !== "absent" ? <> · 인원 <b>{state.people >= 2 ? "2+" : state.people}</b></> : null}
              {state.armed ? <> · <span className="rounded bg-black/30 px-2">경계 모드</span></> : null}
              {state.intrusion ? <> · <span className="rounded bg-red-700 px-2 animate-pulse">침입 의심</span></> : null}</> : "허브 대기 중…"}
          </p>
        </div>
        <div className="text-right text-sm">
          <div className={`inline-flex items-center gap-2 rounded-full px-3 py-1 ${connected ? "bg-black/20" : "bg-black/40"}`}>
            <span className={`h-2 w-2 rounded-full ${connected ? "bg-lime-300" : "bg-red-300"}`} />
            {connected ? `hub 연결됨${state?.hub ? ` · node-${state.hub.node_id} (${state.hub.ip})` : ""}` : "hub 끊김"}
          </div>
          {state?.recording && <div className="mt-2 inline-flex items-center gap-2 rounded-full bg-black/30 px-3 py-1"><span className="h-2 w-2 animate-pulse rounded-full bg-red-400" />REC {state.session_id}</div>}
        </div>
      </div>
      <div className="mt-6 grid grid-cols-2 gap-4 md:grid-cols-4">
        <Metric label="모션 지수" value={(state?.motion_index ?? 0).toFixed(3)}>
          <div className="mt-2 h-2 w-full rounded-full bg-black/20"><div className="h-2 rounded-full bg-white/90 transition-all" style={{ width: `${motion * 100}%` }} /></div>
        </Metric>
        <Metric label="재실 점수" value={`${Math.round((state?.presence_score ?? 0) * 100)}%`} />
        <Metric label="레이더" value={["없음", "이동", "정지", "이동+정지"][state?.radar_state ?? 0] ?? "-"} sub={state?.radar_distance_cm ? `${state.radar_distance_cm} cm` : ""} />
        <Metric label="링크 / 레이더" value={`${state?.n_links ?? 0} / ${state?.n_radars ?? 0}`} sub={`노드 ${state?.nodes_online ?? 0} 온라인`} />
      </div>
      <div className="mt-3 grid grid-cols-2 gap-4 md:grid-cols-4">
        <Metric label="호흡수 (정지 시)" value={state?.vitals?.bpm ? `${state.vitals.bpm.toFixed(1)} /분` : "—"} sub={state?.vitals?.bpm ? `신뢰도 ${Math.round((state.vitals.conf ?? 0) * 100)}% · node-${state.vitals.node}` : "20초 이상 정지하면 측정"} />
        <Metric label="걸음 리듬" value={state?.cadence_hz ? `${state.cadence_hz.toFixed(1)} Hz` : "—"} sub={state?.cadence_hz ? `주기성 ${Math.round((state.periodicity ?? 0) * 100)}%` : "걸을 때 표시"} />
        <Metric label="수면" value={SLEEP_LABEL[state?.sleep?.state ?? "awake"] ?? "—"} sub={state?.sleep?.minutes ? `${state.sleep.minutes}분` : (state?.sleep?.tracking ? "추적 중 (야간 자동)" : "")} />
        <Metric label="정지 시간" value={state?.still_s ? (state.still_s >= 60 ? `${Math.floor(state.still_s / 60)}분` : `${state.still_s}초`) : "—"} sub={state?.inactivity_min ? `무활동 ${state.inactivity_min}분` : ""} />
      </div>
    </section>
  );
}

function Metric({ label, value, sub, children }: { label: string; value: string; sub?: string; children?: React.ReactNode }) {
  return (
    <div className="rounded-xl bg-black/15 p-3">
      <p className="text-xs opacity-75">{label}</p>
      <p className="text-xl font-semibold">{value}</p>
      {sub && <p className="text-xs opacity-75">{sub}</p>}
      {children}
    </div>
  );
}
