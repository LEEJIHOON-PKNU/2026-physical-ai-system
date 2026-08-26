"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/hub";
import { useHub } from "@/lib/useHub";
import { ToolsShell } from "@/components/ToolsShell";

const LABELS = ["empty", "standing", "sitting", "walking", "lying_bed", "lying_floor", "fall", "transition"];
type Session = { session_id: string; name?: string; started_iso?: string; duration_s?: number; csi_bytes?: number; labels?: number };

export default function Collect() {
  const hub = useHub();
  const [name, setName] = useState("lab");
  const [sessions, setSessions] = useState<Session[]>([]);
  const [status, setStatus] = useState<{ recording: boolean; session_id: string | null } | null>(null);
  const refresh = async () => {
    try { setSessions(await api<Session[]>("/api/sessions")); setStatus(await api("/api/record/status")); } catch { /* */ }
  };
  useEffect(() => { void refresh(); const id = setInterval(refresh, 3000); return () => clearInterval(id); }, []);
  const start = async () => { await api("/api/record/start", { method: "POST", body: JSON.stringify({ name }) }); refresh(); };
  const stop = async () => { await api("/api/record/stop", { method: "POST" }); refresh(); };
  const label = async (l: string) => { await api("/api/labels", { method: "POST", body: JSON.stringify({ label: l, source: "web" }) }).catch((e) => alert(String(e))); };
  return (
    <ToolsShell>
    <div className="space-y-4">
      <section className="rounded-2xl border border-slate-700 bg-slate-900 p-5">
        <h1 className="text-xl font-bold">데이터 수집 세션</h1>
        <div className="rounded-xl border border-teal-700 bg-teal-950/40 p-3 text-sm">
          <b>카메라 자동 라벨 수집은 랩 스테이션의 수집 페이지에서:</b> 노트북에서 <code>hub/start_lab.sh</code> 실행 →
          폰으로 <code>https://&lt;노트북IP&gt;:8443/collect</code> (터미널의 QR). 포즈 인식·프로토콜·DB 저장·학습이 그 한 페이지에 있습니다.
          아래 버튼은 같은 세션 API를 쓰는 간단 버전입니다.{" "}
          <a className="underline" href={(typeof window !== "undefined" ? window.localStorage.getItem("gs.hub") ?? "http://127.0.0.1:8000" : "http://127.0.0.1:8000") + "/collect"} target="_blank" rel="noreferrer">수집 페이지 열기 ↗</a>
        </div>
        <p className="mt-1 text-sm text-slate-400">ESP 노드는 항상 스트리밍합니다. 세션을 열면 허브가 CSI·레이더 원본을 디스크에 기록하고, 카메라 라벨러(<code>ml/record_session.py</code>) 또는 아래 버튼이 라벨을 같은 시간축에 붙입니다.</p>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <input value={name} onChange={(e) => setName(e.target.value)} className="rounded bg-slate-800 px-3 py-2 text-sm" placeholder="세션 이름" />
          {!status?.recording ? <button onClick={start} className="rounded bg-emerald-600 px-4 py-2 text-sm font-semibold">● 녹화 시작</button>
            : <button onClick={stop} className="rounded bg-red-600 px-4 py-2 text-sm font-semibold">■ 중지 ({status.session_id})</button>}
          <span className="text-xs text-slate-500">온라인 노드 {Object.values(hub.nodes).filter((n) => n.online).length} · 링크 {Object.keys(hub.links).length}</span>
        </div>
        <div className="mt-4">
          <p className="text-xs uppercase tracking-wider text-slate-500">수동 라벨 (카메라 없이 찍을 때)</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {LABELS.map((l) => <button key={l} onClick={() => label(l)} disabled={!status?.recording} className="rounded-lg bg-slate-800 px-3 py-2 text-sm hover:bg-slate-700 disabled:opacity-40">{l}</button>)}
          </div>
          {hub.lastLabel && <p className="mt-2 text-xs text-slate-400">마지막 라벨: <b>{hub.lastLabel.label}</b> @ {new Date(hub.lastLabel.t * 1000).toLocaleTimeString()}</p>}
        </div>
        <pre className="mt-4 overflow-auto rounded bg-black/40 p-3 text-xs text-slate-300">{`# 카메라 자동 라벨링 (웹캠 0 / iPhone 연속성 카메라 1 / RTSP URL)
cd ml && .venv/bin/python record_session.py --name walk-lab --source 0 --minutes 5 --show
# 데이터셋 → 학습 → 허브가 자동 로드
.venv/bin/python -m gsense_ml.dataset ../hub/data/sessions/<id> -o data/dataset.npz
.venv/bin/python -m gsense_ml.train data/dataset.npz -o models/latest.pkl`}</pre>
      </section>
      <section className="rounded-2xl border border-slate-700 bg-slate-900 p-5">
        <h2 className="font-semibold">세션 목록</h2>
        <table className="mt-2 w-full text-sm">
          <thead className="text-left text-xs text-slate-500"><tr><th>session</th><th>시작</th><th>길이</th><th>CSI</th><th>라벨</th></tr></thead>
          <tbody>
            {sessions.map((s) => (
              <tr key={s.session_id} className="border-t border-slate-800">
                <td className="py-1 font-mono text-xs">{s.session_id}</td><td>{s.started_iso ?? ""}</td>
                <td>{s.duration_s ? `${Math.round(s.duration_s)} s` : "…"}</td>
                <td>{((s.csi_bytes ?? 0) / 1e6).toFixed(1)} MB</td><td>{s.labels ?? 0}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
    </ToolsShell>
  );
}
