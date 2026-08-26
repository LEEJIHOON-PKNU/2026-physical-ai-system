import { currentMember, profileOf } from "./auth";
import { openAlert, safeJson, statusOf, statusTimeline, sweepDue, sweepOffline } from "./care";
import { all, Alert, now, Report } from "./db";

/** 서버에서 첫 화면에 필요한 값을 한 번에 만든다. 새로고침해도 상태가 깜빡이지 않는다. */
export async function loadMe() {
  try { return await buildMe(); } catch { return null; }
}

async function buildMe() {
  const m = await currentMember();
  if (!m) return null;
  await sweepDue(m.id);
  await sweepOffline(m.id);

  const s = statusOf(m.id);
  const a = openAlert(m.id);
  const due = a ? (safeJson(a.meta).due as number | undefined) : undefined;

  return {
    profile: profileOf(m),
    status: {
      status: s.status, since: s.since, updated: s.updated, online: s.online,
      hubs: s.hubs.map((h) => ({ key: h.key.slice(0, 8) + "…", name: h.name, status: h.status, last_seen: h.last_seen, nodes: h.nodes, fw: h.fw })),
      alert: a ? { id: a.id, t: a.t, status: a.status, message: a.message, report: a.report, remain_s: due ? Math.max(0, Math.round(due - now())) : 0 } : null,
      t: now(),
    },
    alert: a,
    alerts: all<Alert>("SELECT * FROM alerts WHERE member=? ORDER BY t DESC LIMIT 30", m.id),
    reports: all<Report>("SELECT id,member,alert,t,mode,status FROM reports WHERE member=? ORDER BY t DESC LIMIT 20", m.id),
    timeline: statusTimeline(m.id, 24),
  };
}
