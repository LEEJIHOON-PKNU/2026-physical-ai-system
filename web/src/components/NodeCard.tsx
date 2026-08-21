"use client";
import { NodeInfo, PHY_NAME } from "@/lib/hub";

export function NodeCard({ node }: { node: NodeInfo }) {
  const r = node.radar;
  const st = node.stats;
  return (
    <div className={`rounded-xl border p-4 ${node.online ? "border-slate-700 bg-slate-900" : "border-red-900/60 bg-slate-950 opacity-70"}`}>
      <div className="flex items-center justify-between">
        <h3 className="font-semibold">{node.name} {node.role === "hub" && <span className="ml-1 rounded bg-sky-700 px-1.5 py-0.5 text-[10px] uppercase">hub</span>}</h3>
        <span className={`text-xs ${node.online ? "text-emerald-400" : "text-red-400"}`}>{node.online ? "online" : `offline ${Math.round(node.age_s)}s`}</span>
      </div>
      <div className="mt-2 grid grid-cols-3 gap-2 text-xs text-slate-300">
        <Kv k="radar" v={r ? ["none", "moving", "static", "both"][r.state] ?? "?" : "-"} />
        <Kv k="dist" v={r ? `${r.det_cm} cm` : "-"} />
        <Kv k="energy" v={r ? `${r.mov_e}/${r.stat_e}` : "-"} />
        <Kv k="phy" v={st ? PHY_NAME[st.phy_mode] ?? String(st.phy_mode) : "-"} />
        <Kv k="probe" v={st ? `${st.probe_hz} Hz` : "-"} />
        <Kv k="rssi" v={st ? `${st.wifi_rssi} dBm` : "-"} />
        <Kv k="csi rx" v={st ? st.csi_rx_total.toLocaleString() : "-"} />
        <Kv k="drop" v={st ? String(st.csi_dropped) : "-"} />
        <Kv k="bat" v={st && st.bat_mv ? `${(st.bat_mv / 1000).toFixed(2)} V` : "USB/-"} />
      </div>
      {r && <GateBars moving={r.gates_m} still={r.gates_s} />}
    </div>
  );
}

function Kv({ k, v }: { k: string; v: string }) {
  return <div className="rounded bg-slate-800/70 px-2 py-1"><span className="text-slate-500">{k} </span><span className="font-mono">{v}</span></div>;
}

export function GateBars({ moving, still }: { moving: number[]; still: number[] }) {
  return (
    <div className="mt-3">
      <p className="text-[10px] uppercase tracking-wider text-slate-500">gate energy (0.75 m each) — moving / static</p>
      <div className="mt-1 flex items-end gap-1" style={{ height: 44 }}>
        {moving.map((m, i) => (
          <div key={i} className="flex flex-1 items-end gap-[2px]" title={`gate ${i}: mov ${m} / stat ${still[i]}`}>
            <div className="w-1/2 rounded-t bg-emerald-500/80" style={{ height: `${Math.min(100, m)}%` }} />
            <div className="w-1/2 rounded-t bg-sky-500/80" style={{ height: `${Math.min(100, still[i] ?? 0)}%` }} />
          </div>
        ))}
      </div>
    </div>
  );
}
