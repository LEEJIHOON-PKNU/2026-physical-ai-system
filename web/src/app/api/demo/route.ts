// 시연용. 허브가 없어도 앱 혼자 전체 흐름을 돌린다.
// 진짜 값과 섞이지 않도록 전용 허브 키를 쓰고, 화면에는 "시연" 배지가 뜬다.
import { NextRequest } from "next/server";
import { ingest, resolveOpenFalls } from "@/server/care";
import { now, one, run, settingsFor } from "@/server/db";
import { bad, json, readOnly, requireView } from "@/server/http";

const KEY = (member: string) => "demo_" + member;

export async function POST(req: NextRequest) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  if (v.role !== "owner") return readOnly();
  const id = v.target.id;
  const b = await req.json().catch(() => ({}));
  const action = String(b.action ?? "");

  if (action === "on") {
    if (!one("SELECT key FROM hubs WHERE key=?", KEY(id))) {
      run(`INSERT INTO hubs(key,member,name,created,last_seen,status,since,online,nodes,fw)
           VALUES(?,?,?,?,?,?,?,?,?,?)`,
          KEY(id), id, "시연 허브", now(), now(), "active", now(), 1, 4, "demo");
    }
    run("UPDATE settings SET demo=1 WHERE member=?", id);
    settingsFor(id);
    return json({ ok: true, demo: true });
  }

  if (action === "off") {
    run("DELETE FROM hubs WHERE key=?", KEY(id));
    run("UPDATE settings SET demo=0 WHERE member=?", id);
    run("UPDATE alerts SET status='resolved' WHERE member=? AND status='pending'", id);
    return json({ ok: true, demo: false });
  }

  if (!one("SELECT key FROM hubs WHERE key=?", KEY(id))) return bad("먼저 시연 모드를 켜 주세요.");

  if (action === "state") {
    const state = String(b.state ?? "moving");
    if (state === "active" || state === "moving") resolveOpenFalls(id, "시연: 다시 움직임");
    const r = await ingest({ key: KEY(id), state, nodes_online: 4, fw: "demo", still_s: 0 });
    return json(r);
  }
  if (action === "fall") {
    const r = await ingest({
      key: KEY(id), state: "fall_suspect", nodes_online: 4, fw: "demo",
      event: { kind: "fall", severity: "critical", message: String(b.message ?? "급격한 움직임 뒤 오래 멈춰 있습니다.") },
    });
    return json(r);
  }
  if (action === "inactive") {
    const hours = Number(b.hours ?? 3);
    const r = await ingest({ key: KEY(id), state: "present_still", nodes_online: 4, fw: "demo", still_s: hours * 3600 });
    return json(r);
  }
  return bad("모르는 동작입니다.");
}

export async function GET() {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  return json({ demo: !!settingsFor(v.target.id).demo });
}
