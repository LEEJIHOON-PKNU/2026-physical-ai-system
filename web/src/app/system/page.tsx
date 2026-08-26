"use client";
import { EventList } from "@/components/EventList";
import { NodeCard } from "@/components/NodeCard";
import { StateHero } from "@/components/StateHero";
import { Timeline } from "@/components/Timeline";
import { Waterfall } from "@/components/Waterfall";
import { useHub } from "@/lib/useHub";
import { HubSettings } from "@/components/HubSettings";
import { ToolsShell } from "@/components/ToolsShell";

export default function SystemDashboard() {
  const hub = useHub();
  const nodes = Object.values(hub.nodes).sort((a, b) => a.node_id - b.node_id);
  return (
    <ToolsShell>
    <div className="space-y-4">
      <StateHero state={hub.state} connected={hub.connected} />
      <div className="grid gap-4 lg:grid-cols-3">
        {nodes.length === 0 && <p className="text-sm text-slate-500">노드가 아직 스트리밍하지 않습니다. 펌웨어의 HUB_IP 또는 MQTT `grounding/hub/addr`을 확인하세요.</p>}
        {nodes.map((n) => <NodeCard key={n.node_id} node={n} />)}
      </div>
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          <Waterfall />
          <Timeline minutes={60} step={60} />
          <LinkTable links={hub.links} />
        </div>
        <div className="space-y-4">
          <EventList events={hub.events} onAck={hub.refreshEvents} />
          <HubSettings />
        </div>
      </div>
    </div>
    </ToolsShell>
  );
}

function LinkTable({ links }: { links: ReturnType<typeof useHub>["links"] }) {
  const rows = Object.entries(links);
  return (
    <div className="rounded-xl border border-slate-700 bg-slate-900 p-3">
      <h3 className="text-sm font-semibold">CSI 링크 <span className="text-slate-500">{rows.length}개 방향성 링크</span></h3>
      <table className="mt-2 w-full text-xs">
        <thead className="text-slate-500"><tr><th className="text-left">link</th><th>fmt</th><th>bins</th><th>rate</th><th>rssi</th><th>frames</th></tr></thead>
        <tbody>
          {rows.map(([k, l]) => (
            <tr key={k} className="border-t border-slate-800 font-mono">
              <td className="py-1">{k}</td><td className="text-center">{l.fmt}</td><td className="text-center">{l.bins}</td>
              <td className="text-center">{l.rate_hz} Hz</td><td className="text-center">{l.rssi ?? "-"}</td><td className="text-center">{l.count.toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
