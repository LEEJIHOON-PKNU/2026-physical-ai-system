import { currentMember, guardiansViewing, invitesOf, profileOf, viewOf } from "./auth";
import {
  acksOf, daySummary, deadlines, medsToday, openAlert, openCheckin, statusOf,
  statusTimeline, tick,
} from "./care";
import { all, Alert, now, Report } from "./db";
import { guardOf, tripsOf } from "./geo";

/** 서버에서 첫 화면에 필요한 값을 한 번에 만든다. 새로고침해도 상태가 깜빡이지 않는다. */
export async function loadMe() {
  try { return await buildMe(); } catch { return null; }
}

async function buildMe() {
  const m = await currentMember();
  if (!m) return null;
  const v = viewOf(m);
  const id = v.target.id;
  await tick(id);

  const s = statusOf(id);
  const a = openAlert(id);

  return {
    role: v.role,
    profile: profileOf(v.target),
    viewer: { id: m.id, name: m.name },
    viewers: guardiansViewing(id).map((g) => ({ id: g.member.id, name: g.member.name })),
    invites: v.role === "owner" ? invitesOf(id) : [],
    status: {
      status: s.status, since: s.since, updated: s.updated, online: s.online,
      hubs: s.hubs.map((h) => ({ key: h.key.slice(0, 8) + "…", name: h.name, status: h.status, last_seen: h.last_seen, nodes: h.nodes, fw: h.fw })),
      alert: a ? {
        id: a.id, t: a.t, kind: a.kind, severity: a.severity, status: a.status, stage: a.stage,
        message: a.message, report: a.report,
        remain_s: Math.max(0, Math.round(deadlines(a).reportAt - now())),
        acks: acksOf(a.id),
      } : null,
      guard: guardOf(id),
      checkin: openCheckin(id),
      t: now(),
    },
    alert: a,
    alerts: all<Alert>("SELECT * FROM alerts WHERE member=? ORDER BY t DESC LIMIT 30", id),
    reports: all<Report>("SELECT id,member,alert,t,mode,status FROM reports WHERE member=? ORDER BY t DESC LIMIT 20", id),
    timeline: statusTimeline(id, 24),
    summary: daySummary(id),
    trips: tripsOf(id, 24),
    meds: medsToday(id),
  };
}
