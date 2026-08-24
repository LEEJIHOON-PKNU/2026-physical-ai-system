"use client";
import { useEffect, useState } from "react";
import { api, hubBase } from "@/lib/hub";

export function HubSettings() {
  const [url, setUrl] = useState("");
  const [th, setTh] = useState<Record<string, number> | null>(null);
  useEffect(() => { setUrl(hubBase()); api<Record<string, number>>("/api/thresholds").then(setTh).catch(() => {}); }, []);
  const save = () => { window.localStorage.setItem("gs.hub", url); window.location.reload(); };
  const calibrate = async () => { const r = await api<{ ok: boolean; motion_on?: number }>("/api/calibrate?seconds=10", { method: "POST" }); alert(JSON.stringify(r)); api<Record<string, number>>("/api/thresholds").then(setTh); };
  return (
    <div className="rounded-xl border border-slate-700 bg-slate-900 p-3 text-xs">
      <h3 className="text-sm font-semibold">설정</h3>
      <div className="mt-2 flex gap-2">
        <input value={url} onChange={(e) => setUrl(e.target.value)} className="flex-1 rounded bg-slate-800 px-2 py-1 font-mono" />
        <button onClick={save} className="rounded bg-slate-700 px-2 py-1">hub 저장</button>
      </div>
      <p className="mt-1 text-slate-500">ESP 허브: <code>http://groundingsense.local</code> (역할 고정, 항상 node 1) · 랩 스테이션(노트북): <code>http://&lt;IP&gt;:8000</code></p>
      <div className="mt-2 flex items-center justify-between">
        <span className="text-slate-400">임계값 on/off: {th ? `${th.motion_on} / ${th.motion_off}` : "-"}</span>
        <button onClick={calibrate} className="rounded bg-amber-700 px-2 py-1">빈 방 캘리브레이션(10 s)</button>
      </div>
    </div>
  );
}
