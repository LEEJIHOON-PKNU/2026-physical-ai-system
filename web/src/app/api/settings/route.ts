import { NextRequest } from "next/server";
import { profileOf } from "@/server/auth";
import { run, settingsFor } from "@/server/db";
import { bad, json, requireMember } from "@/server/http";

const NUM = ["auto_report_s", "notify_site", "notify_push", "siren"];
const STR = ["quiet_from", "quiet_to", "ntfy"];

export async function PUT(req: NextRequest) {
  const m = await requireMember();
  if (!m) return bad("로그인이 필요합니다.", 401);
  const b = await req.json().catch(() => ({}));
  settingsFor(m.id);
  const sets: string[] = [], args: unknown[] = [];
  for (const k of NUM) if (k in b) { sets.push(`${k}=?`); args.push(Number(b[k]) | 0); }
  for (const k of STR) if (typeof b[k] === "string") { sets.push(`${k}=?`); args.push(String(b[k]).trim()); }
  if (!sets.length) return bad("바뀐 설정이 없습니다.");
  run(`UPDATE settings SET ${sets.join(",")} WHERE member=?`, ...args, m.id);
  return json({ ok: true, profile: profileOf(m) });
}
