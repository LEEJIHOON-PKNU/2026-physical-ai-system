import { NextRequest } from "next/server";
import { profileOf } from "@/server/auth";
import { run, settingsFor } from "@/server/db";
import { bad, json, readOnly, requireView } from "@/server/http";

const NUM = ["auto_report_s", "notify_site", "notify_push", "siren", "guard_report_s",
             "ladder_s", "inactive_h", "checkin_wait_min", "sensitivity", "cross_check", "big_text"];
const STR = ["quiet_from", "quiet_to", "ntfy", "checkin_at", "morning_at"];
const GUARD_MODES = ["auto", "on", "off"];

export async function PUT(req: NextRequest) {
  const v = await requireView();
  if (!v) return bad("로그인이 필요합니다.", 401);
  if (v.role !== "owner") return readOnly();
  const m = v.target;
  const b = await req.json().catch(() => ({}));
  settingsFor(m.id);
  const sets: string[] = [], args: unknown[] = [];
  for (const k of NUM) if (k in b) { sets.push(`${k}=?`); args.push(Number(b[k]) | 0); }
  for (const k of STR) if (typeof b[k] === "string") { sets.push(`${k}=?`); args.push(String(b[k]).trim()); }
  if (GUARD_MODES.includes(b.guard_mode)) { sets.push("guard_mode=?"); args.push(b.guard_mode); }
  if (!sets.length) return bad("바뀐 설정이 없습니다.");
  run(`UPDATE settings SET ${sets.join(",")} WHERE member=?`, ...args, m.id);
  return json({ ok: true, profile: profileOf(m) });
}
