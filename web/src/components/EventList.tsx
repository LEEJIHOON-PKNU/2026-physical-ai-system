"use client";
import { api, HubEvent } from "@/lib/hub";

export function EventList({ events, onAck }: { events: HubEvent[]; onAck?: () => void }) {
  const ack = async (id: string) => { await api(`/api/events/${id}/ack?note=web`, { method: "POST" }); onAck?.(); };
  const color = { info: "text-slate-300", warning: "text-amber-300", critical: "text-red-300" };
  return (
    <div className="rounded-xl border border-slate-700 bg-slate-900 p-3">
      <h3 className="text-sm font-semibold">이벤트 / 알림</h3>
      <ul className="mt-2 max-h-72 space-y-1 overflow-auto text-sm">
        {events.length === 0 && <li className="text-xs text-slate-500">아직 이벤트가 없습니다</li>}
        {events.map((e) => (
          <li key={e.id} className={`flex items-center justify-between gap-2 rounded bg-slate-800/60 px-2 py-1 ${e.ack ? "opacity-50" : ""}`}>
            <span className={color[e.severity]}><span className="mr-2 font-mono text-xs text-slate-500">{e.iso.slice(11, 19)}</span>{e.message}</span>
            {!e.ack && e.severity !== "info" && <button onClick={() => ack(e.id)} className="rounded bg-slate-700 px-2 py-0.5 text-xs hover:bg-slate-600">확인</button>}
          </li>
        ))}
      </ul>
    </div>
  );
}
