// 긴급 신고. 회원 정보(주소·연락처·보호자·주의사항)를 붙여 신고서를 만들고 내보낸다.
//
// 119 로 자동 발신하는 기능은 넣지 않았다. 소방청 신고 접수는 승인된 기관만 API 로
// 접속할 수 있어서, 개인이 만든 서버가 대신 걸 수 없다. 대신 이렇게 한다.
//   1. 주소까지 채운 신고문을 즉시 만들어 화면과 알림에 띄운다 (읽어 주기만 하면 된다)
//   2. 보호자 기기로 같은 내용을 강제 알림으로 보낸다
//   3. GS_DISPATCH_WEBHOOK 이 설정되어 있으면 그 관제 서버로 JSON 을 넘긴다
//      (지자체 응급안전안심서비스처럼 실제 접수처가 생기면 여기만 바꾸면 된다)
//   4. 화면의 버튼은 tel:119 로 바로 전화가 걸리게 해 둔다
import { all, Guardian, Member, now, one, Report, run, settingsFor, uid } from "./db";
import { prettyPhone } from "./auth";
import { pushNtfy, pushToMember } from "./push";

export const EMERGENCY_NUMBER = "119";

export function ageOf(birth: string): number | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(birth || "");
  if (!m) return null;
  const b = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]));
  const t = new Date();
  let a = t.getFullYear() - b.getFullYear();
  if (t.getMonth() < b.getMonth() || (t.getMonth() === b.getMonth() && t.getDate() < b.getDate())) a--;
  return a >= 0 && a < 130 ? a : null;
}

export function fullAddress(m: Member): string {
  const line = [m.addr, m.addr_detail].filter(Boolean).join(" ").trim();
  return m.zip ? `${line} (우편번호 ${m.zip})` : line;
}

function stamp(t: number): string {
  const d = new Date(t * 1000);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}

export type ReportInput = { mode: "auto" | "manual"; alert?: string | null; reason?: string; note?: string };

/** 신고문 본문. 그대로 읽어도 되고 복사해서 보내도 되게 한 덩어리로 만든다. */
export function reportText(m: Member, guardians: Guardian[], input: ReportInput, t: number): string {
  const age = ageOf(m.birth);
  const who = [m.name, age !== null ? `만 ${age}세` : "", m.gender].filter(Boolean);
  const lines = [
    input.mode === "auto" ? "[GroundingSense 자동 신고]" : "[GroundingSense 긴급 신고]",
    input.mode === "auto"
      ? "낙상이 감지되었고 본인 확인이 없어 자동으로 작성된 신고 내용입니다."
      : "사용자가 긴급 신고 버튼을 눌렀습니다.",
    "",
    `발생 시각  ${stamp(t)}`,
    `대상자     ${who[0]}${who.length > 1 ? ` (${who.slice(1).join(", ")})` : ""}`,
    `연락처     ${prettyPhone(m.phone)}`,
    `주소       ${fullAddress(m) || "주소가 등록되어 있지 않습니다"}`,
    `상황       ${input.reason || (input.mode === "auto" ? "급격한 움직임 뒤 움직임이 없습니다." : "본인 또는 보호자가 도움을 요청했습니다.")}`,
  ];
  if (m.health) lines.push(`참고 사항  ${m.health}`);
  if (input.note) lines.push(`추가 메모  ${input.note}`);
  const g = guardians.filter((x) => x.phone);
  if (g.length) lines.push(`보호자     ${g.map((x) => `${x.name || "보호자"}${x.relation ? `(${x.relation})` : ""} ${prettyPhone(x.phone)}`).join(" · ")}`);
  lines.push("", "비접촉 센서(Wi-Fi 신호 변화 + 레이더)가 판단한 내용입니다. 카메라와 마이크는 쓰지 않습니다.");
  return lines.join("\n");
}

export function buildReport(memberId: string, input: ReportInput): Report {
  const m = one<Member>("SELECT * FROM members WHERE id=?", memberId);
  if (!m) throw new Error("회원을 찾을 수 없습니다.");
  const guardians = all<Guardian>("SELECT * FROM guardians WHERE member=? ORDER BY created", memberId);
  const t = now();
  const id = uid("r_");
  const body = reportText(m, guardians, input, t);
  const meta = {
    name: m.name, phone: m.phone, address: fullAddress(m), zip: m.zip,
    age: ageOf(m.birth), health: m.health, home: m.home_name,
    guardians: guardians.map((g) => ({ name: g.name, relation: g.relation, phone: g.phone })),
    reason: input.reason ?? "", note: input.note ?? "", alert: input.alert ?? null,
  };
  run("INSERT INTO reports(id,member,alert,t,mode,status,body,meta) VALUES(?,?,?,?,?,?,?,?)",
      id, memberId, input.alert ?? null, t, input.mode, "created", body, JSON.stringify(meta));
  return one<Report>("SELECT * FROM reports WHERE id=?", id)!;
}

/** 만들어진 신고서를 밖으로 내보낸다. 성공한 경로를 status 에 적어 둔다. */
export async function deliverReport(rep: Report): Promise<Report> {
  const s = settingsFor(rep.member);
  const channels: string[] = [];

  const push = await pushToMember(rep.member, {
    type: "emergency",
    title: rep.mode === "auto" ? "자동 신고서가 만들어졌습니다" : "긴급 신고가 접수되었습니다",
    body: rep.body.split("\n").slice(3, 8).join("\n"),
    url: `/report/${rep.id}`,
    siren: true,
    t: rep.t,
  }, true);
  if (push.sent) channels.push(`push:${push.sent}`);

  if (s.ntfy && await pushNtfy(s.ntfy, "긴급 신고", rep.body, true)) channels.push("ntfy");

  const hook = process.env.GS_DISPATCH_WEBHOOK;
  if (hook) {
    try {
      const r = await fetch(hook, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...(process.env.GS_DISPATCH_TOKEN ? { Authorization: `Bearer ${process.env.GS_DISPATCH_TOKEN}` } : {}) },
        body: JSON.stringify({ source: "groundingsense", report: rep.id, mode: rep.mode, t: rep.t, text: rep.body, ...JSON.parse(rep.meta || "{}") }),
      });
      if (r.ok) channels.push("webhook");
    } catch { /* 관제 서버가 없어도 신고서 자체는 남는다 */ }
  }

  const status = channels.length ? `sent:${channels.join(",")}` : "created";
  run("UPDATE reports SET status=? WHERE id=?", status, rep.id);
  return one<Report>("SELECT * FROM reports WHERE id=?", rep.id)!;
}
